"""
generate_large_dataset.py
Utilise Groq pour générer ~3000 phrases RH variées et réalistes
puis ré-entraîne CamemBERT sur ce dataset enrichi
"""
import os, re, csv, time
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
_groq = Groq(api_key=os.environ.get("GROQ_API_KEY"))

DIMS = {
    'risque_depart':    '0=tres loyal ne veut pas partir, 100=veut absolument quitter',
    'stress':           '0=pas du tout stresse, 100=burn-out epuise',
    'engagement':       '0=completement demotive, 100=tres engage passionne',
    'satisfaction':     '0=tres insatisfait, 100=tres satisfait epanoui',
    'fit_organisation': '0=ne se reconnait pas dans l entreprise, 100=parfaitement aligne',
}

def generer_phrases(dimension, niveau, score_min, score_max, n=20):
    prompt = (
        f"Génère {n} phrases différentes qu'un employé pourrait écrire dans une enquête RH.\n"
        f"Dimension : {dimension} ({DIMS[dimension]})\n"
        f"Niveau : {niveau} (score entre {score_min} et {score_max}/100)\n"
        f"Règles :\n"
        f"- Phrases variées : courtes, longues, formelles, informelles\n"
        f"- Vocabulaire naturel d'employé, pas de jargon\n"
        f"- Chaque phrase sur une ligne séparée\n"
        f"- Pas de numérotation, pas de guillemets\n"
        f"- Uniquement les phrases, rien d'autre"
    )
    try:
        r = _groq.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{'role': 'user', 'content': prompt}]
        )
        texte = r.choices[0].message.content
        phrases = [l.strip() for l in texte.split('\n') if l.strip() and len(l.strip()) > 5]
        return phrases[:n]
    except Exception as e:
        print(f"Erreur : {e}")
        return []

niveaux = [
    ('bas',   5,  25),
    ('moyen', 40, 60),
    ('haut',  75, 95),
]

import random
random.seed(42)

rows = []
for dim in DIMS:
    for niveau, smin, smax in niveaux:
        print(f"Génération {dim} - {niveau}...")
        phrases = generer_phrases(dim, niveau, smin, smax, n=40)
        for p in phrases:
            score = random.randint(smin, smax)
            rows.append([p, dim, score])
        time.sleep(1)  # éviter rate limit

random.shuffle(rows)

with open('dataset_camembert_rh.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['phrase', 'dimension', 'score'])
    writer.writerows(rows)

print(f"\nDataset généré : {len(rows)} phrases")
for dim in DIMS:
    n = sum(1 for r in rows if r[1] == dim)
    print(f"  {dim:20s} → {n} phrases")
