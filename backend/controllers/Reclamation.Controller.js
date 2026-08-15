// controllers/reclamation.controller.js
const Reclamation  = require('../models/Reclamation.Model');
const Autorisation = require('../models/Autorisation.Model');
const Employee     = require('../models/employee.Model');
const Conge        = require('../models/Conge.Model');
const User         = require('../models/user.Model');
const { sendMail } = require('../utils/sendEmail');

// ── POST /api/reclamation/soumettre ──────────────────────────────────────────
exports.soumettre = async (req, res) => {
    try {
        const userId = req.user._id || req.user.id;
        const { autorisationId, type, ...formData } = req.body;

        // 1. Verifier que l'autorisation existe et appartient a l'utilisateur
        const auto = await Autorisation.findOne({
            _id: autorisationId,
            utilisateur: userId
        });

        if (!auto) {
            return res.status(403).json({
                message: "Autorisation non trouvée ou accès non autorisé."
            });
        }

        // Determiner si c'est une contestation (refus) ou une execution (accordee)
        const estContestation = auto.statut === 'refusee';

        // 2. Vérifier qu'une réclamation n'a pas déjà été soumise pour cette autorisation
        if (auto.reclamation) {
            return res.status(400).json({
                message: "Une réclamation a déjà été soumise pour cette autorisation."
            });
        }

        // 3. Construire l'objet réclamation selon le type
        const reclamationData = {
            autorisation: autorisationId,
            utilisateur: userId,
            type,
            estContestation
        };

        switch (type) {
            case 'demission':
                reclamationData.demission = {
                    motif:       formData.motif,
                    datePreavis: formData.datePreavis,
                    dateDepart:  formData.dateDepart
                };
                break;
            case 'reclamation_salaire':
                reclamationData.salaire = {
                    moisConcerne:   formData.moisConcerne,
                    montantReclame: formData.montantReclame,
                    description:    formData.description,
                    preuveFichier:  formData.preuveFichier
                };
                break;
            case 'conge_annuel':
                reclamationData.conge = {
                    dateDebut:   formData.dateDebut,
                    dateFin:     formData.dateFin,
                    nombreJours: formData.nombreJours,
                    motif:       formData.motif
                };
                break;
            case 'teletravail':
                reclamationData.teletravail = {
                    dateDebut:       formData.dateDebut,
                    dateFin:         formData.dateFin,
                    joursParSemaine: formData.joursParSemaine,
                    justification:   formData.justification
                };
                break;
            case 'formation':
                reclamationData.formation = {
                    intitule:      formData.intitule,
                    organisme:     formData.organisme,
                    dateDebut:     formData.dateDebut,
                    dateFin:       formData.dateFin,
                    cout:          formData.cout,
                    justification: formData.justification
                };
                break;
            case 'document':
                reclamationData.document = {
                    typeDocument: formData.typeDocument,
                    fichierJoint: formData.fichierJoint,
                    description:  formData.description
                };
                break;
            default:
                reclamationData.texteLibre = {
                    description:  formData.description,
                    fichierJoint: formData.fichierJoint
                };
        }

        // 4. Créer la réclamation
        const reclamation = await Reclamation.create(reclamationData);

        // 5. Si conge_annuel → vérifier solde et créer un Conge pour décrémenter
        if (type === 'conge_annuel' && formData.dateDebut && formData.dateFin) {
            const employe = await Employee.findOne({ utilisateur: userId });
            if (employe) {
                // Vérifier solde disponible
                const annee = new Date().getFullYear();
                const congesPris = await Conge.find({
                    employeeId: employe._id,
                    type:       'conge_paye',
                    statut:     'Accepté',
                    dateDebut:  { $gte: new Date(`${annee}-01-01`) }
                });
                const joursPris = congesPris.reduce((sum, c) => sum + (c.dureeJours || 0), 0);
                const solde     = Math.max(0, 18 - joursPris);
                const joursDemandesRaw = formData.nombreJours ||
                    Math.ceil((new Date(formData.dateFin) - new Date(formData.dateDebut)) / (1000 * 60 * 60 * 24)) + 1;

                if (joursDemandesRaw > solde) {
                    return res.status(400).json({
                        success: false,
                        message: `Solde insuffisant. Vous avez ${solde} jour(s) disponible(s) mais vous demandez ${joursDemandesRaw} jour(s).`
                    });
                }

                // Créer le conge pour décrémenter le solde
                await Conge.create({
                    employeeId: employe._id,
                    type:       'conge_paye',
                    statut:     'Accepté',
                    dateDebut:  formData.dateDebut,
                    dateFin:    formData.dateFin,
                    dureeJours: joursDemandesRaw,
                    motif:      formData.motif || 'Congé annuel via autorisation IA',
                    justifie:   true
                });
            }
        }

        // 6. Lier à l'autorisation
        auto.reclamation = reclamation._id;
        await auto.save();

        return res.status(201).json({
            success: true,
            message: estContestation
                ? "Contestation soumise avec succès. Le RH examinera votre dossier."
                : "Réclamation soumise avec succès.",
            reclamation,
            estContestation
        });

    } catch (error) {
        console.error('Erreur soumettre réclamation:', error);
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/reclamations/mes-reclamations ───────────────────────────────────
exports.getMesReclamations = async (req, res) => {
    try {
        const userId = req.user._id || req.user.id;
        const reclamations = await Reclamation.find({ utilisateur: userId })
            .sort({ createdAt: -1 })
            .populate('autorisation');
        return res.status(200).json({ success: true, reclamations });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/reclamations/toutes ─────────────────────────────────────────────
exports.getToutes = async (req, res) => {
    try {
        const reclamations = await Reclamation.find()
            .sort({ createdAt: -1 })
            .populate('utilisateur', 'nom prenom email')
            .populate('autorisation');
        return res.status(200).json({ success: true, reclamations });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/reclamations/traiter/:id ────────────────────────────────────────
exports.traiter = async (req, res) => {
    try {
        const { statut, commentaireRH } = req.body;
        const reclamation = await Reclamation.findByIdAndUpdate(
            req.params.id,
            { statut, commentaireRH },
            { new: true }
        ).populate('utilisateur', 'nom prenom email');

        if (!reclamation) return res.status(404).json({ message: 'Réclamation introuvable.' });

        // Notifier l'employé par email
        const email = reclamation.utilisateur?.email;
        if (email) {
            const statutLabel = statut === 'traitee' ? 'traitée ✅' : statut === 'rejetee' ? 'rejetée ❌' : statut;
            sendMail(
                email,
                `Votre réclamation a été ${statutLabel}`,
                `<p>Bonjour ${reclamation.utilisateur.prenom},</p>
                 <p>Votre réclamation de type <strong>${reclamation.type}</strong> a été <strong>${statutLabel}</strong>.</p>
                 ${commentaireRH ? `<p>Commentaire RH : ${commentaireRH}</p>` : ''}
                 <p>Cordialement, l'équipe RH</p>`,
                true
            );
        }

        return res.status(200).json({ success: true, reclamation });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};