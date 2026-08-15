const Enquete  = require('../models/Enquete.Model');
const Reponse  = require('../models/Reponse.Model');
const User     = require('../models/user.Model');
const Employee = require('../models/employee.Model');
const { sendMail } = require('../utils/sendEmail');
const ExcelJS  = require('exceljs');

// GET /api/enquetes/stats
exports.getStats = async (req, res) => {
    try {
        const [nbFormulaires, nbReponses, nbActives, nbTerminees] = await Promise.all([
            Enquete.countDocuments(),
            Reponse.countDocuments(),
            Enquete.countDocuments({ statut: 'active' }),
            Enquete.countDocuments({ statut: 'terminee' })
        ]);

        // Scores moyens globaux
        const pipeline = [{ $group: {
            _id: null,
            engagement:    { $avg: '$scores.engagement' },
            satisfaction:  { $avg: '$scores.satisfaction' },
            stress:        { $avg: '$scores.stress' },
            risque_depart: { $avg: '$scores.risque_depart' },
            fit:           { $avg: '$scores.fit_organisation' }
        }}];
        const agg = await Reponse.aggregate(pipeline);
        const scores = agg[0] || {};

        // Répartition risques
        const [nbEleve, nbMoyen, nbFaible] = await Promise.all([
            Reponse.countDocuments({ niveauRisque: 'eleve' }),
            Reponse.countDocuments({ niveauRisque: 'moyen' }),
            Reponse.countDocuments({ niveauRisque: 'faible' })
        ]);

        // Campagnes récentes
        const campagnesRecentes = await Enquete.find()
            .sort({ createdAt: -1 }).limit(5)
            .populate('creePar', 'nom prenom');

        // Ajouter nb réponses à chaque campagne
        const campagnesAvecStats = await Promise.all(
            campagnesRecentes.map(async (e) => {
                const nb = await Reponse.countDocuments({ enquete: e._id });
                return { ...e.toObject(), nbReponses: nb };
            })
        );

        // Timeline — réponses par jour (30 derniers jours)
        const il_y_a_30j = new Date(Date.now() - 30 * 24 * 3600 * 1000);
        const timeline = await Reponse.aggregate([
            { $match: { createdAt: { $gte: il_y_a_30j } } },
            { $group: {
                _id: { $dateToString: { format: '%Y-%m-%d', date: '$createdAt' } },
                count: { $sum: 1 }
            }},
            { $sort: { _id: 1 } }
        ]);

        return res.status(200).json({
            success: true,
            kpis: { nbFormulaires, nbReponses, nbActives, nbTerminees },
            scores: {
                engagement:   Math.round((scores.engagement   || 0) * 10) / 10,
                satisfaction: Math.round((scores.satisfaction || 0) * 10) / 10,
                stress:       Math.round((scores.stress       || 0) * 10) / 10,
                risque_depart:Math.round((scores.risque_depart|| 0) * 10) / 10,
                fit:          Math.round((scores.fit          || 0) * 10) / 10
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
        const filtre = enqueteId ? { enquete: enqueteId } : {};
        const reponses = await Reponse.find(filtre)
            .populate('utilisateur', 'nom prenom email')
            .populate('employee', 'poste departement typeContrat')
            .populate('enquete', 'titre')
            .sort({ createdAt: -1 });

        const wb = new ExcelJS.Workbook();
        const ws = wb.addWorksheet('Réponses RH');

        ws.columns = [
            { header: 'Nom',          key: 'nom',          width: 20 },
            { header: 'Prénom',       key: 'prenom',       width: 20 },
            { header: 'Email',        key: 'email',        width: 30 },
            { header: 'Enquête',      key: 'enquete',      width: 30 },
            { header: 'Poste',        key: 'poste',        width: 20 },
            { header: 'Département',  key: 'departement',  width: 20 },
            { header: 'Engagement',   key: 'engagement',   width: 15 },
            { header: 'Satisfaction', key: 'satisfaction', width: 15 },
            { header: 'Stress',       key: 'stress',       width: 15 },
            { header: 'Risque départ',key: 'risque_depart',width: 15 },
            { header: 'Fit org.',     key: 'fit',          width: 15 },
            { header: 'Niveau risque',key: 'niveauRisque', width: 15 },
            { header: 'Date',         key: 'date',         width: 20 },
        ];

        // Style en-tête
        ws.getRow(1).eachCell(cell => {
            cell.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE0AA3E' } };
            cell.font = { bold: true, color: { argb: 'FF0F172A' } };
            cell.alignment = { horizontal: 'center' };
        });

        reponses.forEach(r => {
            ws.addRow({
                nom:          r.utilisateur?.nom          || 'Anonyme',
                prenom:       r.utilisateur?.prenom       || '',
                email:        r.utilisateur?.email        || '',
                enquete:      r.enquete?.titre            || '',
                poste:        r.employee?.poste           || '',
                departement:  r.employee?.departement     || '',
                engagement:   r.scores?.engagement        ?? '',
                satisfaction: r.scores?.satisfaction      ?? '',
                stress:       r.scores?.stress            ?? '',
                risque_depart:r.scores?.risque_depart     ?? '',
                fit:          r.scores?.fit_organisation  ?? '',
                niveauRisque: r.niveauRisque              || '',
                date:         r.dateReponse ? new Date(r.dateReponse).toLocaleDateString('fr-FR') : ''
            });
        });

        res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
        res.setHeader('Content-Disposition', 'attachment; filename=reponses_rh.xlsx');
        await wb.xlsx.write(res);
        res.end();
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// GET /api/enquetes/meta/departements
exports.getDepartementsServices = async (req, res) => {
    try {
        const departements = await Employee.distinct('departement');
        const services     = await Employee.distinct('service');
        return res.status(200).json({ success: true, departements, services });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// GET /api/enquetes/meta/postes
exports.getPostes = async (req, res) => {
    try {
        const postes = await Employee.distinct('poste');
        return res.status(200).json({ success: true, postes });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── POST /api/enquetes/creer ──────────────────────────────────
exports.creerEnquete = async (req, res) => {
    try {
        const userId = req.user.userId || req.user.id;
        const { titre, description, cible, departementsCibles, servicesCibles, dateDebut, dateFin, anonyme, questions } = req.body;

        const enquete = await Enquete.create({
            titre, description, cible,
            departementsCibles: departementsCibles || [],
            servicesCibles:     servicesCibles     || [],
            dateDebut, dateFin, anonyme,
            questions: questions || [],
            creePar: userId,
            statut: 'brouillon'
        });

        return res.status(201).json({ success: true, enquete });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/enquetes ─────────────────────────────────────────
exports.getToutesEnquetes = async (req, res) => {
    try {
        const role   = req.user.role?.toLowerCase();
        const userId = req.user.userId || req.user.id;
        const filtre = (role === 'manager') ? { creePar: userId } : {};
        const enquetes = await Enquete.find(filtre)
            .populate('creePar', 'nom prenom email')
            .sort({ createdAt: -1 });
        return res.status(200).json({ success: true, enquetes });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/enquetes/actives ─────────────────────────────────
// Enquêtes actives filtrées selon le profil de l'employé connecté
exports.getEnquetesActives = async (req, res) => {
    try {
        const now      = new Date();
        const userId   = req.user._id || req.user.id;
        const employee = await Employee.findOne({ utilisateur: userId });

        const enquetes = await Enquete.find({
            statut:    'active',
            dateDebut: { $lte: now },
            dateFin:   { $gte: now }
        }).populate('creePar', 'nom prenom');

        const enquetesFiltrees = enquetes.filter(e => {
            if (e.cible === 'tous') return true;
            if (!employee) return false;
            if (e.cible === 'departement')
                return e.departementsCibles.includes(employee.departement);
            if (e.cible === 'service')
                return e.servicesCibles.includes(employee.service);
            if (e.cible === 'individuel')
                return e.utilisateursCibles.some(id => id.toString() === userId.toString());
            return false;
        });

        return res.status(200).json({ success: true, enquetes: enquetesFiltrees });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/enquetes/:id ─────────────────────────────────────
exports.getEnqueteById = async (req, res) => {
    try {
        const enquete = await Enquete.findById(req.params.id)
            .populate('creePar', 'nom prenom email');
        if (!enquete) return res.status(404).json({ message: 'Enquête non trouvée.' });
        return res.status(200).json({ success: true, enquete });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/enquetes/:id ─────────────────────────────────────
exports.modifierEnquete = async (req, res) => {
    try {
        const enquete = await Enquete.findByIdAndUpdate(
            req.params.id,
            req.body,
            { new: true }
        );
        if (!enquete) return res.status(404).json({ message: 'Enquête non trouvée.' });
        return res.status(200).json({ success: true, enquete });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/enquetes/:id/publier ─────────────────────────────
exports.publierEnquete = async (req, res) => {
    try {
        const enquete = await Enquete.findByIdAndUpdate(
            req.params.id,
            { statut: 'active' },
            { new: true }
        ).populate('creePar', 'nom prenom');

        if (!enquete) return res.status(404).json({ message: 'Enquête non trouvée.' });

        // Trouver les employés cibles
        let employeesCibles = [];
        if (enquete.cible === 'tous') {
            employeesCibles = await Employee.find().populate('utilisateur', 'email nom prenom');
        } else if (enquete.cible === 'departement') {
            employeesCibles = await Employee.find({ departement: { $in: enquete.departementsCibles } })
                .populate('utilisateur', 'email nom prenom');
        } else if (enquete.cible === 'service') {
            employeesCibles = await Employee.find({ service: { $in: enquete.servicesCibles } })
                .populate('utilisateur', 'email nom prenom');
        } else if (enquete.cible === 'individuel') {
            employeesCibles = await Employee.find({ utilisateur: { $in: enquete.utilisateursCibles } })
                .populate('utilisateur', 'email nom prenom');
        }

        // Envoyer email a chaque employe cible
        for (const emp of employeesCibles) {
            if (!emp.utilisateur?.email) continue;
            const html = `<div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:20px">
                <h2 style="color:#E0AA3E">&#128202; Nouvelle enquête RH disponible</h2>
                <p>Bonjour <strong>${emp.utilisateur.prenom} ${emp.utilisateur.nom}</strong>,</p>
                <p>Une nouvelle enquête RH vous a été assignée :</p>
                <div style="background:#f8f9fa;border-left:4px solid #E0AA3E;padding:16px;border-radius:8px;margin:16px 0">
                    <h3 style="margin:0 0 8px;color:#0f172a">${enquete.titre}</h3>
                    <p style="margin:0;color:#64748b">${enquete.description || ''}</p>
                    <p style="margin:8px 0 0;color:#64748b;font-size:0.85rem">Disponible jusqu'au ${new Date(enquete.dateFin).toLocaleDateString('fr-FR')}</p>
                </div>
                <a href="http://localhost:4200/#/employee/enquetes" style="display:inline-block;background:#E0AA3E;color:white;padding:12px 24px;border-radius:8px;text-decoration:none;font-weight:bold">Répondre à l'enquête</a>
                <p style="color:#94a3b8;font-size:0.8rem;margin-top:20px">AiForms RH Platform</p>
            </div>`;
            sendMail(emp.utilisateur.email, `Nouvelle enquête : ${enquete.titre}`, html, true);
        }

        return res.status(200).json({
            success: true,
            message: `Enquête publiée et emails envoyés à ${employeesCibles.length} employé(s).`,
            enquete
        });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/enquetes/:id/terminer ────────────────────────────
exports.terminerEnquete = async (req, res) => {
    try {
        const enquete = await Enquete.findByIdAndUpdate(
            req.params.id,
            { statut: 'terminee' },
            { new: true }
        );
        if (!enquete) return res.status(404).json({ message: 'Enquête non trouvée.' });
        return res.status(200).json({ success: true, message: 'Enquête terminée.', enquete });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── DELETE /api/enquetes/:id ──────────────────────────────────
exports.supprimerEnquete = async (req, res) => {
    try {
        const enquete = await Enquete.findById(req.params.id);
        if (!enquete) return res.status(404).json({ message: 'Enquête non trouvée.' });
        if (enquete.statut === 'active') return res.status(400).json({ message: 'Impossible de supprimer une enquête active.' });
        await Enquete.findByIdAndDelete(req.params.id);
        return res.status(200).json({ success: true, message: 'Enquête supprimée.' });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

