content = open('backend/controllers/Enquete.Controller.js', 'rb').read().decode('utf-8')

addition = '''
// GET /api/enquetes/stats
exports.getStats = async (req, res) => {
    try {
        const [nbFormulaires, nbReponses, nbActives, nbTerminees] = await Promise.all([
            Enquete.countDocuments(),
            Reponse.countDocuments(),
            Enquete.countDocuments({ statut: 'active' }),
            Enquete.countDocuments({ statut: 'terminee' })
        ]);

        const agg = await Reponse.aggregate([{ $group: {
            _id: null,
            engagement:    { $avg: '$scores.engagement' },
            satisfaction:  { $avg: '$scores.satisfaction' },
            stress:        { $avg: '$scores.stress' },
            risque_depart: { $avg: '$scores.risque_depart' },
            fit:           { $avg: '$scores.fit_organisation' }
        }}]);
        const sc = agg[0] || {};

        const [nbEleve, nbMoyen, nbFaible] = await Promise.all([
            Reponse.countDocuments({ niveauRisque: 'eleve' }),
            Reponse.countDocuments({ niveauRisque: 'moyen' }),
            Reponse.countDocuments({ niveauRisque: 'faible' })
        ]);

        const campagnesRecentes = await Enquete.find().sort({ createdAt: -1 }).limit(5).populate('creePar', 'nom prenom');
        const campagnesAvecStats = await Promise.all(campagnesRecentes.map(async (e) => {
            const nb = await Reponse.countDocuments({ enquete: e._id });
            return { ...e.toObject(), nbReponses: nb };
        }));

        const il_y_a_30j = new Date(Date.now() - 30 * 24 * 3600 * 1000);
        const timeline = await Reponse.aggregate([
            { $match: { createdAt: { $gte: il_y_a_30j } } },
            { $group: { _id: { $dateToString: { format: '%Y-%m-%d', date: '$createdAt' } }, count: { $sum: 1 } } },
            { $sort: { _id: 1 } }
        ]);

        return res.status(200).json({
            success: true,
            kpis: { nbFormulaires, nbReponses, nbActives, nbTerminees },
            scores: {
                engagement:    Math.round((sc.engagement    || 0) * 10) / 10,
                satisfaction:  Math.round((sc.satisfaction  || 0) * 10) / 10,
                stress:        Math.round((sc.stress        || 0) * 10) / 10,
                risque_depart: Math.round((sc.risque_depart || 0) * 10) / 10,
                fit:           Math.round((sc.fit           || 0) * 10) / 10
            },
            risques: { eleve: nbEleve, moyen: nbMoyen, faible: nbFaible },
            campagnesRecentes: campagnesAvecStats,
            timeline
        });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// GET /api/enquetes/export-excel
exports.exporterExcel = async (req, res) => {
    try {
        const enqueteId = req.query.enqueteId;
        const filtre    = enqueteId ? { enquete: enqueteId } : {};
        const reponses  = await Reponse.find(filtre)
            .populate('utilisateur', 'nom prenom email')
            .populate('employee', 'poste departement typeContrat')
            .populate('enquete', 'titre')
            .sort({ createdAt: -1 });

        const wb = new ExcelJS.Workbook();
        const ws = wb.addWorksheet('Reponses RH');
        ws.columns = [
            { header: 'Nom',           key: 'nom',           width: 20 },
            { header: 'Prenom',        key: 'prenom',        width: 20 },
            { header: 'Email',         key: 'email',         width: 30 },
            { header: 'Enquete',       key: 'enquete',       width: 30 },
            { header: 'Poste',         key: 'poste',         width: 20 },
            { header: 'Departement',   key: 'departement',   width: 20 },
            { header: 'Engagement',    key: 'engagement',    width: 15 },
            { header: 'Satisfaction',  key: 'satisfaction',  width: 15 },
            { header: 'Stress',        key: 'stress',        width: 15 },
            { header: 'Risque depart', key: 'risque_depart', width: 15 },
            { header: 'Fit org.',      key: 'fit',           width: 15 },
            { header: 'Niveau risque', key: 'niveauRisque',  width: 15 },
            { header: 'Date',          key: 'date',          width: 20 },
        ];
        ws.getRow(1).eachCell(cell => {
            cell.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE0AA3E' } };
            cell.font = { bold: true, color: { argb: 'FF0F172A' } };
            cell.alignment = { horizontal: 'center' };
        });
        reponses.forEach(r => ws.addRow({
            nom:           r.utilisateur?.nom          || 'Anonyme',
            prenom:        r.utilisateur?.prenom       || '',
            email:         r.utilisateur?.email        || '',
            enquete:       r.enquete?.titre            || '',
            poste:         r.employee?.poste           || '',
            departement:   r.employee?.departement     || '',
            engagement:    r.scores?.engagement        ?? '',
            satisfaction:  r.scores?.satisfaction      ?? '',
            stress:        r.scores?.stress            ?? '',
            risque_depart: r.scores?.risque_depart     ?? '',
            fit:           r.scores?.fit_organisation  ?? '',
            niveauRisque:  r.niveauRisque              || '',
            date:          r.dateReponse ? new Date(r.dateReponse).toLocaleDateString('fr-FR') : ''
        }));
        res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
        res.setHeader('Content-Disposition', 'attachment; filename=reponses_rh.xlsx');
        await wb.xlsx.write(res);
        res.end();
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};
'''

open('backend/controllers/Enquete.Controller.js', 'w', encoding='utf-8').write(content + addition)
print('Done')
