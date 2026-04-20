const Enquete = require('../models/Enquete.Model');
const User    = require('../models/user.Model');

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
// Enquêtes actives pour l'employé connecté
exports.getEnquetesActives = async (req, res) => {
    try {
        const now = new Date();
        const enquetes = await Enquete.find({
            statut:    'active',
            dateDebut: { $lte: now },
            dateFin:   { $gte: now }
        }).populate('creePar', 'nom prenom');
        return res.status(200).json({ success: true, enquetes });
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

        return res.status(200).json({
            success: true,
            message: 'Enquête publiée avec succès.',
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
