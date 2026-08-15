const Reponse  = require('../models/Reponse.Model');
const Enquete  = require('../models/Enquete.Model');
const Employee = require('../models/employee.Model');
const axios    = require('axios');

const FLASK_URL = process.env.FLASK_URL || 'http://localhost:5000';

// ── POST /api/reponses/soumettre ──────────────────────────────
exports.soumettre = async (req, res) => {
    try {
        const userId  = req.user._id || req.user.id;
        const { enqueteId, reponses } = req.body;

        // Vérifier que l'enquête existe et est active
        const enquete = await Enquete.findById(enqueteId);
        if (!enquete) return res.status(404).json({ message: 'Enquête non trouvée.' });
        if (enquete.statut !== 'active') return res.status(400).json({ message: 'Cette enquête n\'est plus active.' });

        // Vérifier qu'il n'a pas déjà répondu
        const dejaRepondu = await Reponse.findOne({ enquete: enqueteId, utilisateur: userId });
        if (dejaRepondu) return res.status(400).json({ message: 'Vous avez déjà répondu à cette enquête.' });

        // Récupérer le profil employé
        const employee = await Employee.findOne({ utilisateur: userId });

        // Créer la réponse
        const reponse = await Reponse.create({
            enquete:     enqueteId,
            utilisateur: enquete.anonyme ? null : userId,
            employee:    employee?._id || null,
            reponses,
            statut:      'soumise',
            dateReponse: new Date()
        });

        // Appeler Flask pour calculer les scores
        try {
            const profil_employe = employee ? {
                poste:           employee.poste,
                typeContrat:     employee.typeContrat,
                anciennete_mois: employee.dateDebutPoste ? Math.floor((Date.now() - new Date(employee.dateDebutPoste)) / (1000*60*60*24*30)) : 0,
                performance:     employee.performance || 3
            } : null;

            const reponsesAvecDimension = reponses.map((r) => {
                const question = enquete.questions.find(q => q._id.toString() === r.questionId);
                return { ...r, dimension: question?.dimension || 'engagement', texte: question?.texte || '' };
            });

            const flaskRes = await axios.post(`${FLASK_URL}/predict-scores`, {
                reponses: reponsesAvecDimension,
                profil_employe
            }, { timeout: 30000 });
            if (flaskRes.data.success) {
                reponse.scores = {
                    engagement:       flaskRes.data.scores.engagement,
                    satisfaction:     flaskRes.data.scores.satisfaction,
                    stress:           flaskRes.data.scores.stress,
                    fit_organisation: flaskRes.data.scores.fit_organisation,
                    risque_depart:    flaskRes.data.scores.risque_depart
                };
                reponse.niveauRisque          = flaskRes.data.niveauRisque;
                reponse.actionsRapides        = flaskRes.data.actionsRapides;
                reponse.actionsStructurelles  = flaskRes.data.actionsStructurelles;
                reponse.simulationImpact      = flaskRes.data.simulationImpact;
                reponse.anomalies             = flaskRes.data.anomalies || [];
                reponse.nlpParQuestion        = flaskRes.data.nlpParQuestion || [];
                await reponse.save();
            }
        } catch (flaskErr) {
            console.warn('Flask scoring inaccessible:', flaskErr.message);
        }

        return res.status(201).json({
            success: true,
            message: 'Réponse soumise avec succès. Merci pour votre participation !',
            reponseId: reponse._id
        });

    } catch (error) {
        console.error('Erreur soumettre réponse:', error);
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/reponses/all ─────────────────────────────────────
exports.getAllReponses = async (req, res) => {
    try {
        const reponses = await Reponse.find()
            .populate('utilisateur', 'nom prenom email')
            .populate('employee', 'poste departement')
            .sort({ createdAt: -1 });
        return res.status(200).json({ success: true, reponses, total: reponses.length });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/reponses/enquete/:enqueteId ──────────────────────
// Admin voit toutes les réponses d'une enquête
exports.getReponsesEnquete = async (req, res) => {
    try {
        const reponses = await Reponse.find({ enquete: req.params.enqueteId })
            .populate('utilisateur', 'nom prenom email')
            .populate('employee', 'poste departement')
            .sort({ createdAt: -1 });

        return res.status(200).json({ success: true, reponses, total: reponses.length });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/reponses/mes-reponses ────────────────────────────
exports.getMesReponses = async (req, res) => {
    try {
        const userId  = req.user._id || req.user.id;
        const reponses = await Reponse.find({ utilisateur: userId })
            .populate('enquete', 'titre statut')
            .sort({ createdAt: -1 });
        return res.status(200).json({ success: true, reponses });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── POST /api/reponses/recalculer/:reponseId ────────────────
exports.recalculerScores = async (req, res) => {
    try {
        const reponse = await Reponse.findById(req.params.reponseId);
        if (!reponse) return res.status(404).json({ message: 'Réponse non trouvée.' });

        const enquete  = await Enquete.findById(reponse.enquete);
        const employee = await Employee.findById(reponse.employee);

        const profil_employe = employee ? {
            poste:           employee.poste,
            typeContrat:     employee.typeContrat,
            anciennete_mois: employee.dateDebutPoste ? Math.floor((Date.now() - new Date(employee.dateDebutPoste)) / (1000*60*60*24*30)) : 0,
            performance:     employee.performance || 3
        } : null;

        const reponsesAvecDimension = reponse.reponses.map((r) => {
            const question = enquete?.questions.find(q => q._id.toString() === r.questionId.toString());
            return { ...r.toObject(), dimension: question?.dimension || 'engagement', texte: question?.texte || '' };
        });

        const flaskRes = await axios.post(`${FLASK_URL}/predict-scores`, {
            reponses: reponsesAvecDimension,
            profil_employe
        }, { timeout: 30000 });

        if (!flaskRes.data.success) return res.status(500).json({ message: 'Erreur Flask.' });

        reponse.scores               = flaskRes.data.scores;
        reponse.niveauRisque         = flaskRes.data.niveauRisque;
        reponse.actionsRapides       = flaskRes.data.actionsRapides;
        reponse.actionsStructurelles = flaskRes.data.actionsStructurelles;
        reponse.simulationImpact     = flaskRes.data.simulationImpact;
        reponse.anomalies            = flaskRes.data.anomalies || [];
        reponse.nlpParQuestion       = flaskRes.data.nlpParQuestion || [];
        await reponse.save();

        return res.status(200).json({ success: true, scores: reponse.scores, niveauRisque: reponse.niveauRisque, actionsRapides: reponse.actionsRapides, actionsStructurelles: reponse.actionsStructurelles, simulationImpact: reponse.simulationImpact, anomalies: reponse.anomalies, nlpParQuestion: reponse.nlpParQuestion });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/reponses/benchmark/:enqueteId ──────────────────
exports.getBenchmark = async (req, res) => {
    try {
        const reponses = await Reponse.find({ enquete: req.params.enqueteId })
            .populate('employee', 'departement service')
            .lean();

        const dimensions = ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart'];

        const avg = (arr, dim) => {
            const vals = arr.map(r => r.scores?.[dim]).filter(v => v != null);
            return vals.length ? Math.round((vals.reduce((a, b) => a + b, 0) / vals.length) * 10) / 10 : null;
        };

        // Entreprise = toutes les réponses
        const entreprise = {};
        dimensions.forEach(d => { entreprise[d] = avg(reponses, d); });

        // Par département
        const parDept = {};
        reponses.forEach(r => {
            const dept = r.employee?.departement || 'Inconnu';
            if (!parDept[dept]) parDept[dept] = [];
            parDept[dept].push(r);
        });
        const departements = {};
        Object.entries(parDept).forEach(([dept, reps]) => {
            departements[dept] = {};
            dimensions.forEach(d => { departements[dept][d] = avg(reps, d); });
        });

        // Par service (équipe)
        const parService = {};
        reponses.forEach(r => {
            const svc = r.employee?.service || 'Inconnu';
            if (!parService[svc]) parService[svc] = [];
            parService[svc].push(r);
        });
        const services = {};
        Object.entries(parService).forEach(([svc, reps]) => {
            services[svc] = {};
            dimensions.forEach(d => { services[svc][d] = avg(reps, d); });
        });

        // Évolution temporelle : regrouper par semaine
        const parSemaine = {};
        reponses.forEach(r => {
            const d = new Date(r.dateReponse || r.createdAt);
            const lundi = new Date(d);
            lundi.setDate(d.getDate() - d.getDay() + 1);
            const key = lundi.toISOString().slice(0, 10);
            if (!parSemaine[key]) parSemaine[key] = [];
            parSemaine[key].push(r);
        });
        const evolution = Object.entries(parSemaine)
            .sort(([a], [b]) => a.localeCompare(b))
            .map(([semaine, reps]) => {
                const scores = {};
                dimensions.forEach(d => { scores[d] = avg(reps, d); });
                return { semaine, nb: reps.length, scores };
            });

        return res.status(200).json({ success: true, entreprise, departements, services, evolution, dimensions });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};


exports.dejaRepondu = async (req, res) => {
    try {
        const userId = req.user._id || req.user.id;
        const existe = await Reponse.findOne({
            enquete:     req.params.enqueteId,
            utilisateur: userId
        });
        return res.status(200).json({ success: true, dejaRepondu: !!existe });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};
