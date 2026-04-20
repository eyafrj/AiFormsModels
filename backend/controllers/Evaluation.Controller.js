const Employee = require('../models/employee.Model');
const Manager  = require('../models/manager.Model');
const User     = require('../models/user.Model');

// ── PUT /api/evaluation/employe/:userId ───────────────────────
// Manager évalue un employé de son équipe
exports.evaluerEmploye = async (req, res) => {
    try {
        const { performance, tauxObjectifs } = req.body;

        if (performance < 1 || performance > 5)
            return res.status(400).json({ message: 'Performance doit être entre 1 et 5.' });

        if (tauxObjectifs < 0 || tauxObjectifs > 100)
            return res.status(400).json({ message: 'Taux objectifs doit être entre 0 et 100.' });

        const employee = await Employee.findOneAndUpdate(
            { utilisateur: req.params.userId },
            { performance, tauxObjectifs },
            { returnDocument: 'after' }
        );

        if (!employee)
            return res.status(404).json({ message: 'Employé non trouvé.' });

        return res.status(200).json({
            success: true,
            message: 'Évaluation enregistrée avec succès.',
            data: { performance: employee.performance, tauxObjectifs: employee.tauxObjectifs }
        });

    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/evaluation/manager/:userId ───────────────────────
// Admin/SuperAdmin évalue un manager
exports.evaluerManager = async (req, res) => {
    try {
        const { performance, tauxObjectifs } = req.body;

        if (performance < 1 || performance > 5)
            return res.status(400).json({ message: 'Performance doit être entre 1 et 5.' });

        if (tauxObjectifs < 0 || tauxObjectifs > 100)
            return res.status(400).json({ message: 'Taux objectifs doit être entre 0 et 100.' });

        const manager = await Manager.findOneAndUpdate(
            { utilisateur: req.params.userId },
            { performance, tauxObjectifs },
            { returnDocument: 'after' }
        );

        if (!manager)
            return res.status(404).json({ message: 'Manager non trouvé.' });

        return res.status(200).json({
            success: true,
            message: 'Évaluation manager enregistrée avec succès.',
            data: { performance: manager.performance, tauxObjectifs: manager.tauxObjectifs }
        });

    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/evaluation/mes-employes ─────────────────────────
// Manager voit la liste de ses employés avec leurs évaluations
exports.getMesEmployes = async (req, res) => {
    try {
        const employees = await Employee.find()
            .populate('utilisateur', 'nom prenom email imageProfile');

        return res.status(200).json({ success: true, data: employees });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/evaluation/managers ─────────────────────────────
// Admin voit la liste des managers avec leurs évaluations
exports.getManagers = async (req, res) => {
    try {
        const managers = await Manager.find()
            .populate('utilisateur', 'nom prenom email imageProfile');

        return res.status(200).json({ success: true, data: managers });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};
