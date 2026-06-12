"""
PDF Generator — rapports RH automatiques
pip install reportlab
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from pymongo import MongoClient
from dotenv import load_dotenv
from datetime import datetime
# En haut du fichier, ajouter :
import os
from datetime import datetime
import tempfile

load_dotenv()
_client = MongoClient(os.environ["MONGO_URI"])
_db     = _client[os.environ.get("MONGO_DB", "aiForms")]


# ── UTILITAIRES ───────────────────────────────────────────────
def _get_nom(employee_id) -> str:
    try:
        emp  = _db.employees.find_one({'_id': employee_id})
        if not emp: return "Inconnu"
        user = _db.users.find_one({'_id': emp.get('utilisateur')})
        if not user: return "Inconnu"
        return f"{user.get('prenom','')} {user.get('nom','')}".strip() or "Inconnu"
    except:
        return "Inconnu"

def _valide(nom): return nom != "Inconnu"

def _now_label(): return datetime.now().strftime("%d/%m/%Y à %H:%M")
def _now_file():  return datetime.now().strftime("%Y%m%d_%H%M%S")

def _couleur_score(score: float):
    """Retourne une couleur selon le score."""
    if score >= 65: return colors.HexColor("#22c55e")   # vert
    if score >= 40: return colors.HexColor("#f59e0b")   # orange
    return colors.HexColor("#ef4444")                    # rouge

def _couleur_risque(niveau: str):
    if niveau == 'eleve':  return colors.HexColor("#ef4444")
    if niveau == 'moyen':  return colors.HexColor("#f59e0b")
    return colors.HexColor("#22c55e")


# ── DONNÉES MONGODB ───────────────────────────────────────────
def _collecter_donnees(filtre: dict = None) -> dict:
    """Collecte toutes les données nécessaires pour le rapport."""
    nb_total  = _db.employees.count_documents({})
    nb_eleve  = _db.reponses.count_documents({'niveauRisque': 'eleve'})
    nb_moyen  = _db.reponses.count_documents({'niveauRisque': 'moyen'})
    nb_faible = _db.reponses.count_documents({'niveauRisque': 'faible'})

    # Scores moyens calculés live
    pipeline = [{'$group': {
        '_id':  None,
        'eng':  {'$avg': '$scores.engagement'},
        'str':  {'$avg': '$scores.stress'},
        'sat':  {'$avg': '$scores.satisfaction'},
        'rsk':  {'$avg': '$scores.risque_depart'},
    }}]
    agg    = list(_db.reponses.aggregate(pipeline))
    scores = agg[0] if agg else {}

    # Employés à risque élevé
    query = filtre or {'niveauRisque': 'eleve'}
    docs_risque = list(_db.reponses.find(
        query,
        {'scores': 1, 'employee': 1, 'niveauRisque': 1,
         'actionsRapides': 1, 'anomalies': 1}
    ).limit(20))

    employes_risque = []
    for r in docs_risque:
        nom = _get_nom(r.get('employee'))
        if not _valide(nom): continue
        employes_risque.append({
            'nom':          nom,
            'engagement':   r['scores'].get('engagement', 0),
            'stress':       r['scores'].get('stress', 0),
            'satisfaction': r['scores'].get('satisfaction', 0),
            'risque':       r['scores'].get('risque_depart', 0),
            'niveau':       r.get('niveauRisque', 'faible'),
            'actions':      r.get('actionsRapides', []),
        })

    return {
        'nb_total':       nb_total,
        'nb_eleve':       nb_eleve,
        'nb_moyen':       nb_moyen,
        'nb_faible':      nb_faible,
        'eng_moy':        round(scores.get('eng', 0), 1),
        'str_moy':        round(scores.get('str', 0), 1),
        'sat_moy':        round(scores.get('sat', 0), 1),
        'rsk_moy':        round(scores.get('rsk', 0), 1),
        'employes_risque': employes_risque,
        'date':           _now_label(),
    }


# ── STYLES PDF ────────────────────────────────────────────────
def _styles():
    base = getSampleStyleSheet()
    return {
        'titre':      ParagraphStyle('titre',
                        fontSize=22, fontName='Helvetica-Bold',
                        textColor=colors.HexColor("#1e293b"),
                        alignment=TA_CENTER, spaceAfter=4),
        'sous_titre': ParagraphStyle('sous_titre',
                        fontSize=11, fontName='Helvetica',
                        textColor=colors.HexColor("#64748b"),
                        alignment=TA_CENTER, spaceAfter=20),
        'section':    ParagraphStyle('section',
                        fontSize=13, fontName='Helvetica-Bold',
                        textColor=colors.HexColor("#1e293b"),
                        spaceBefore=16, spaceAfter=8),
        'normal':     ParagraphStyle('normal',
                        fontSize=10, fontName='Helvetica',
                        textColor=colors.HexColor("#374151"),
                        spaceAfter=4),
        'alerte':     ParagraphStyle('alerte',
                        fontSize=10, fontName='Helvetica-Bold',
                        textColor=colors.HexColor("#ef4444"),
                        spaceAfter=4),
        'pied':       ParagraphStyle('pied',
                        fontSize=8, fontName='Helvetica',
                        textColor=colors.HexColor("#94a3b8"),
                        alignment=TA_CENTER),
    }


# ── CONSTRUCTION PDF ──────────────────────────────────────────
def generer_pdf_rh(type_rapport: str = "global", filtre: dict = None) -> str:
    """
    Génère un PDF et retourne son chemin temporaire.
    type_rapport : 'global' | 'risque' | 'stress' | 'performance'
    """
    data   = _collecter_donnees(filtre)
    styles = _styles()
    path   = tempfile.mktemp(suffix=".pdf")

    doc = SimpleDocTemplate(
        path,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm,  bottomMargin=2*cm,
    )

    elements = []

    # ── EN-TÊTE ───────────────────────────────────────────────
    elements.append(Paragraph("🤖 AiForms", styles['titre']))
    titres = {
        'global':      "Rapport RH Global",
        'risque':      "Rapport — Employés à Risque",
        'stress':      "Rapport — Analyse du Stress",
        'performance': "Rapport — Performance Individuelle",
    }
    elements.append(Paragraph(titres.get(type_rapport, "Rapport RH"), styles['titre']))
    elements.append(Paragraph(f"Généré le {data['date']}", styles['sous_titre']))
    elements.append(HRFlowable(width="100%", thickness=1,
                               color=colors.HexColor("#e2e8f0")))
    elements.append(Spacer(1, 0.4*cm))

    # ── KPI GLOBAUX ───────────────────────────────────────────
    elements.append(Paragraph("📊 Vue d'ensemble", styles['section']))

    kpi_data = [
        ["Indicateur", "Valeur", "Statut"],
        ["👥 Effectif total",
         str(data['nb_total']),
         "—"],
        ["💡 Engagement moyen",
         f"{data['eng_moy']}/100",
         "✅ Bon" if data['eng_moy'] >= 65 else "⚠️ Moyen" if data['eng_moy'] >= 40 else "❌ Faible"],
        ["😰 Stress moyen",
         f"{data['str_moy']}/100",
         "✅ OK" if data['str_moy'] <= 40 else "⚠️ Élevé" if data['str_moy'] <= 65 else "❌ Critique"],
        ["😊 Satisfaction moyenne",
         f"{data['sat_moy']}/100",
         "✅ Bon" if data['sat_moy'] >= 65 else "⚠️ Moyen" if data['sat_moy'] >= 40 else "❌ Faible"],
        ["🚨 Risque départ moyen",
         f"{data['rsk_moy']}/100",
         "✅ OK" if data['rsk_moy'] <= 35 else "⚠️ Moyen" if data['rsk_moy'] <= 60 else "❌ Élevé"],
    ]

    kpi_table = Table(kpi_data, colWidths=[7*cm, 4*cm, 5*cm])
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND',  (0,0), (-1,0), colors.HexColor("#1e293b")),
        ('TEXTCOLOR',   (0,0), (-1,0), colors.white),
        ('FONTNAME',    (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',    (0,0), (-1,0), 11),
        ('ALIGN',       (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME',    (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE',    (0,1), (-1,-1), 10),
        ('ROWBACKGROUNDS', (0,1), (-1,-1),
         [colors.HexColor("#f8fafc"), colors.white]),
        ('GRID',        (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING',  (0,0), (-1,-1), 8),
        ('BOTTOMPADDING',(0,0), (-1,-1), 8),
    ]))
    elements.append(kpi_table)
    elements.append(Spacer(1, 0.5*cm))

    # ── RÉPARTITION RISQUES ───────────────────────────────────
    elements.append(Paragraph("⚠️ Répartition des niveaux de risque", styles['section']))

    risque_data = [
        ["Niveau",    "Nombre", "Pourcentage"],
        ["🔴 Élevé",  str(data['nb_eleve']),
         f"{round(data['nb_eleve']/max(data['nb_total'],1)*100,1)}%"],
        ["🟡 Moyen",  str(data['nb_moyen']),
         f"{round(data['nb_moyen']/max(data['nb_total'],1)*100,1)}%"],
        ["🟢 Faible", str(data['nb_faible']),
         f"{round(data['nb_faible']/max(data['nb_total'],1)*100,1)}%"],
    ]

    risque_table = Table(risque_data, colWidths=[6*cm, 4*cm, 6*cm])
    risque_table.setStyle(TableStyle([
        ('BACKGROUND',  (0,0), (-1,0), colors.HexColor("#475569")),
        ('TEXTCOLOR',   (0,0), (-1,0), colors.white),
        ('FONTNAME',    (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN',       (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME',    (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE',    (0,0), (-1,-1), 10),
        ('ROWBACKGROUNDS', (0,1), (-1,-1),
         [colors.HexColor("#fff1f2"),
          colors.HexColor("#fffbeb"),
          colors.HexColor("#f0fdf4")]),
        ('GRID',        (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING',  (0,0), (-1,-1), 8),
        ('BOTTOMPADDING',(0,0), (-1,-1), 8),
    ]))
    elements.append(risque_table)
    elements.append(Spacer(1, 0.5*cm))

    # ── EMPLOYÉS À RISQUE ─────────────────────────────────────
    if data['employes_risque']:
        elements.append(Paragraph(
            "🚨 Employés nécessitant une attention particulière",
            styles['section']
        ))

        emp_header = ["Employé", "Engagement", "Stress", "Satisfaction", "Risque", "Niveau"]
        emp_rows   = [emp_header]

        for e in data['employes_risque']:
            emp_rows.append([
                e['nom'],
                f"{e['engagement']}/100",
                f"{e['stress']}/100",
                f"{e['satisfaction']}/100",
                f"{e['risque']}/100",
                e['niveau'].upper(),
            ])

        emp_table = Table(emp_rows,
                          colWidths=[4.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm])
        emp_table.setStyle(TableStyle([
            ('BACKGROUND',  (0,0), (-1,0), colors.HexColor("#dc2626")),
            ('TEXTCOLOR',   (0,0), (-1,0), colors.white),
            ('FONTNAME',    (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE',    (0,0), (-1,-1), 9),
            ('ALIGN',       (0,0), (-1,-1), 'CENTER'),
            ('ALIGN',       (0,1), (0,-1), 'LEFT'),
            ('FONTNAME',    (0,1), (-1,-1), 'Helvetica'),
            ('ROWBACKGROUNDS', (0,1), (-1,-1),
             [colors.HexColor("#fef2f2"), colors.white]),
            ('GRID',        (0,0), (-1,-1), 0.5, colors.HexColor("#fecaca")),
            ('TOPPADDING',  (0,0), (-1,-1), 7),
            ('BOTTOMPADDING',(0,0), (-1,-1), 7),
        ]))
        elements.append(emp_table)
        elements.append(Spacer(1, 0.5*cm))

        # Recommandations
        elements.append(Paragraph("💡 Actions recommandées", styles['section']))
        for e in data['employes_risque'][:5]:
            if e['actions']:
                elements.append(Paragraph(
                    f"<b>{e['nom']}</b> : {' • '.join(e['actions'])}",
                    styles['normal']
                ))

    # ── PIED DE PAGE ──────────────────────────────────────────
    elements.append(Spacer(1, 1*cm))
    elements.append(HRFlowable(width="100%", thickness=0.5,
                               color=colors.HexColor("#e2e8f0")))
    elements.append(Spacer(1, 0.2*cm))
    elements.append(Paragraph(
        f"Rapport généré automatiquement par AiForms Chatbot RH — {data['date']}",
        styles['pied']
    ))
    elements.append(Paragraph(
        "Confidentiel — Usage interne uniquement",
        styles['pied']
    ))

    doc.build(elements)
    print(f"[PDF] généré : {path}")
    return path