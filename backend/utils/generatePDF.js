const PDFDocument = require('pdfkit');

function generateConfirmationPDF({ autorisation, employe, admin }) {
    return new Promise((resolve, reject) => {
        const doc    = new PDFDocument({ margin: 0, size: 'A4' });
        const chunks = [];

        doc.on('data',  c => chunks.push(c));
        doc.on('end',   ()  => resolve(Buffer.concat(chunks)));
        doc.on('error', err => reject(err));

        const W     = doc.page.width;
        const H     = doc.page.height;
        const gold  = '#AA771C';
        const dark  = '#0f172a';
        const slate = '#64748b';
        const light = '#f8fafc';
        const accordee = autorisation.statut === 'accordee';

        // ── Fond page ─────────────────────────────────────────────
        doc.rect(0, 0, W, H).fill('#ffffff');

        // ── Bande latérale gauche ─────────────────────────────────
        doc.rect(0, 0, 8, H).fill(gold);

        // ── En-tête ───────────────────────────────────────────────
        doc.rect(8, 0, W - 8, 100).fill(dark);

        // Logo / Marque
        doc.fillColor('#ffffff').fontSize(26).font('Helvetica-Bold')
           .text('Ai', 50, 28, { continued: true })
           .fillColor(gold).text('Forms');

        doc.fillColor('#94a3b8').fontSize(9).font('Helvetica')
           .text('Plateforme de Gestion RH Intelligente', 50, 58);

        // Titre document à droite
        doc.fillColor('#ffffff').fontSize(11).font('Helvetica-Bold')
           .text('DÉCISION OFFICIELLE', W - 220, 30, { width: 170, align: 'right' });
        doc.fillColor(gold).fontSize(9).font('Helvetica')
           .text("Autorisation de Demande RH", W - 220, 48, { width: 170, align: 'right' });
        doc.fillColor('#94a3b8').fontSize(8)
           .text(`Réf. : ${autorisation._id.toString().slice(-10).toUpperCase()}`, W - 220, 64, { width: 170, align: 'right' });
        doc.fillColor('#94a3b8').fontSize(8)
           .text(`Émis le : ${new Date().toLocaleDateString('fr-FR')}`, W - 220, 78, { width: 170, align: 'right' });

        // ── Bandeau décision ──────────────────────────────────────
        const decColor = accordee ? '#16a34a' : '#dc2626';
        const decBg    = accordee ? '#f0fdf4' : '#fef2f2';
        const decBord  = accordee ? '#86efac' : '#fca5a5';
        const decLabel = accordee ? '✓  DEMANDE ACCORDÉE' : '✗  DEMANDE REFUSÉE';

        doc.rect(40, 115, W - 80, 48).fillAndStroke(decBg, decBord);
        doc.fillColor(decColor).fontSize(15).font('Helvetica-Bold')
           .text(decLabel, 40, 128, { width: W - 80, align: 'center' });

        // ── Corps ─────────────────────────────────────────────────
        let y = 185;

        // Section bénéficiaire
        y = section(doc, 'BÉNÉFICIAIRE', y, W, gold, dark);

        y = row(doc, 'Nom complet',      `${employe.prenom} ${employe.nom}`, y, dark, slate);
        y = row(doc, 'Adresse email',     employe.email,                      y, dark, slate);
        y = row(doc, 'Type de contrat',   autorisation.snapshotEmployee?.type_contrat || 'N/A', y, dark, slate);
        y = row(doc, 'Ancienneté',        `${autorisation.snapshotEmployee?.anciennete_mois || 0} mois`, y, dark, slate);

        y += 16;

        // Section demande
        y = section(doc, 'OBJET DE LA DEMANDE', y, W, gold, dark);

        y = row(doc, 'Nature de la demande', formatAction(autorisation.actionDemandee), y, dark, slate);
        y = row(doc, 'Date de soumission',    new Date(autorisation.createdAt).toLocaleDateString('fr-FR'), y, dark, slate);
        y = row(doc, 'Analyse IA',            'Traitement automatisé par intelligence artificielle', y, dark, slate);
        y = row(doc, 'Résultat de l\'analyse', accordee ? 'Profil éligible — critères satisfaits' : 'Profil non éligible — critères insuffisants', y, dark, slate);

        y += 16;

        // Section décision
        y = section(doc, 'DÉCISION ET MOTIVATION', y, W, gold, dark);

        const motivation = accordee
            ? `Après analyse du dossier de ${employe.prenom} ${employe.nom}, la demande de ${formatAction(autorisation.actionDemandee)} est accordée. Le profil de l'employé répond aux critères requis par la politique RH de l'entreprise.`
            : `Après analyse du dossier de ${employe.prenom} ${employe.nom}, la demande de ${formatAction(autorisation.actionDemandee)} ne peut être accordée à ce stade. L'employé est invité à se rapprocher du service RH pour plus d'informations.`;

        doc.rect(40, y, W - 80, 1).fill('#e2e8f0');
        y += 8;
        doc.fillColor(dark).fontSize(9.5).font('Helvetica')
           .text(motivation, 50, y, { width: W - 100, lineGap: 4 });
        y += doc.heightOfString(motivation, { width: W - 100, lineGap: 4 }) + 20;

        // ── Signature ─────────────────────────────────────────────
        y = section(doc, 'SIGNATURE ÉLECTRONIQUE', y, W, gold, dark);

        // Bloc gauche — Responsable
        doc.rect(40, y, (W - 100) / 2, 90).fillAndStroke(light, '#e2e8f0');

        doc.fillColor(slate).fontSize(8).font('Helvetica')
           .text('Responsable signataire', 52, y + 10);
        doc.fillColor(dark).fontSize(11).font('Helvetica-Bold')
           .text('Responsable AiForms RH', 52, y + 24);
        doc.fillColor(slate).fontSize(8.5).font('Helvetica')
           .text('Direction des Ressources Humaines', 52, y + 40)
           .text('AiForms — Plateforme RH Intelligente', 52, y + 54)
           .text(`Validé par : ${admin.prenom} ${admin.nom}`, 52, y + 68);

        // Bloc droit — Cachet
        const bx = 40 + (W - 100) / 2 + 20;
        doc.rect(bx, y, (W - 100) / 2, 90).fillAndStroke(light, '#e2e8f0');

        doc.fillColor(slate).fontSize(8).font('Helvetica')
           .text('Cachet électronique', bx + 12, y + 10);
        doc.fillColor(dark).fontSize(10).font('Helvetica-Bold')
           .text(new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' }), bx + 12, y + 24);
        doc.fillColor(slate).fontSize(8.5).font('Helvetica')
           .text(`Heure : ${new Date().toLocaleTimeString('fr-FR')}`, bx + 12, y + 40)
           .text(`Identifiant : ${autorisation._id.toString().slice(-12).toUpperCase()}`, bx + 12, y + 54)
           .text('Document certifié — AiForms', bx + 12, y + 68);

        y += 110;

        // ── Pied de page ──────────────────────────────────────────
        doc.rect(8, H - 50, W - 8, 50).fill('#f1f5f9');
        doc.rect(8, H - 50, W - 8, 1).fill('#e2e8f0');

        doc.fillColor(slate).fontSize(7.5).font('Helvetica')
           .text(
               'Ce document est généré automatiquement et certifié électroniquement par AiForms RH. ' +
               'Il constitue une preuve officielle de décision. Toute modification invalide ce document.',
               50, H - 38, { width: W - 100, align: 'center' }
           );

        doc.end();
    });
}

function section(doc, title, y, W, gold, dark) {
    doc.fillColor(gold).fontSize(8).font('Helvetica-Bold')
       .text(title, 50, y, { characterSpacing: 1.5 });
    y += 14;
    doc.rect(40, y, W - 80, 1).fill(gold);
    y += 8;
    return y;
}

function row(doc, label, value, y, dark, slate) {
    doc.fillColor(slate).fontSize(9).font('Helvetica')
       .text(label, 50, y, { width: 170 });
    doc.fillColor(dark).fontSize(9).font('Helvetica-Bold')
       .text(value || 'N/A', 230, y, { width: 310 });
    y += 18;
    return y;
}

function formatAction(action) {
    const map = {
        demission:           'Démission',
        reclamation_salaire: 'Réclamation de Salaire',
        conge_annuel:        'Congé Annuel',
        teletravail:         'Télétravail',
        formation:           'Formation Professionnelle'
    };
    return map[action] || action;
}

module.exports = { generateConfirmationPDF };
