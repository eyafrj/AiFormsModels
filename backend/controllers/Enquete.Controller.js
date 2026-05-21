const Enquete  = require('../models/Enquete.Model');
const User     = require('../models/user.Model');
const Employee = require('../models/employee.Model');
const { sendMail } = require('../utils/sendEmail');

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
        const userId = req.user._id || req.user.id;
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
        const enquetes = await Enquete.find()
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
