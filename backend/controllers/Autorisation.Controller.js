const axios        = require('axios');
const Employee     = require('../models/employee.Model');
const Manager      = require('../models/manager.Model');
const User         = require('../models/user.Model');
const Conge        = require('../models/Conge.Model');
const Reclamation  = require('../models/Reclamation.Model');
const Autorisation = require('../models/Autorisation.Model');

const FLASK_URL = process.env.FLASK_URL || 'http://localhost:5000';

function calcAnciennete(dateDebut) {
    const now   = new Date();
    const debut = new Date(dateDebut);
    return Math.floor((now - debut) / (1000 * 60 * 60 * 24 * 30));
}

function getNiveauPoste(poste) {
    const map = {
        'Technicien': 1, 'Designer': 2, 'Analyste': 3,
        'Développeur': 3, 'Junior': 1, 'Senior': 3, 'Directeur': 5
    };
    return map[poste] || 2;
}

async function getUserData(userId) {
    let profil = await Employee.findOne({ utilisateur: userId });
    let type   = 'Employee';

    if (!profil) {
        profil = await Manager.findOne({ utilisateur: userId });
        type   = 'Manager';
    }
    if (!profil) throw new Error('Profil employé/manager introuvable.');

    const user = await User.findById(userId).select('nom prenom');

    const anneeActuelle = new Date().getFullYear();
    const congesAnnee   = await Conge.find({
        employeeId: profil._id,
        dateDebut:  { $gte: new Date(`${anneeActuelle}-01-01`) }
    });

    const nb_absences         = congesAnnee.filter(c => c.type === 'absence').length;
    const nb_retards          = congesAnnee.filter(c => c.type === 'retard').length;
    const jours_absence       = congesAnnee.filter(c => c.type === 'absence' && !c.justifie).reduce((sum, c) => sum + (c.dureeJours || 0), 0);
    const faute_disciplinaire = congesAnnee.some(c => c.type === 'absence' && !c.justifie);

    const nb_reclamations_actives = await Reclamation.countDocuments({
        utilisateur: userId,
        statut: { $in: ['soumise', 'en_cours'] }
    });

    const anciennete_mois = calcAnciennete(profil.dateDebutPoste);

    // Calcul solde congés par année civile (réutilise anneeActuelle déjà déclarée)
    const congesPrisAnnee = await Conge.find({
        employeeId: profil._id,
        type:       'conge_paye',
        statut:     'Accepté',
        dateDebut:  { $gte: new Date(`${anneeActuelle}-01-01`) }
    });
    const joursPrisAnnee = congesPrisAnnee.reduce((sum, c) => sum + (c.dureeJours || 0), 0);
    const solde_conges   = Math.max(0, 18 - joursPrisAnnee);

    return {
        profil, type, user,
        data: {
            anciennete_mois,
            type_contrat:            profil.typeContrat || 'CDI',
            solde_conges,
            performance:             profil.performance    ?? 3,
            taux_objectifs:          profil.tauxObjectifs  ?? 90,
            heures_sup:              profil.heuresSup || false,
            nb_absences, nb_retards, jours_absence, faute_disciplinaire,
            nb_reclamations_actives,
            niveau_poste: getNiveauPoste(profil.poste || profil.niveauHierarchique)
        }
    };
}

// ── POST /api/autorisation/demander ──────────────────────────────────────────
exports.demanderAutorisation = async (req, res) => {
    try {
        const userId = req.user._id || req.user.id;
        const { actionDemandee } = req.body;

        if (!actionDemandee)
            return res.status(400).json({ message: 'actionDemandee est requis.' });

        // L'admin ne peut pas faire de demande d'autorisation
        if (req.user.role === 'admin') {
            return res.status(403).json({ message: "Les administrateurs ne peuvent pas soumettre de demande d'autorisation." });
        }

        // Vérifier que le profil existe avant de continuer
        const profilCheck = await Employee.findOne({ utilisateur: userId }) || await Manager.findOne({ utilisateur: userId });
        if (!profilCheck) {
            return res.status(404).json({ message: "Votre profil employé/manager n'est pas encore configuré. Contactez l'administrateur." });
        }

        const demandeExistante = await Autorisation.findOne({
            utilisateur: userId,
            actionDemandee,
            bloquee: { $ne: true }
        });

        if (demandeExistante) {
            return res.status(409).json({
                success: false,
                bloquee: true,
                statut: demandeExistante.statut,
                autorisationId: demandeExistante._id,
                message: `Vous avez déjà soumis une demande "${actionDemandee}" (${demandeExistante.statut}). Contactez l'admin pour en soumettre une nouvelle.`
            });
        }

        const { profil, type, user, data } = await getUserData(userId);

        // Vérification solde si conge_annuel
        if (actionDemandee === 'conge_annuel' && data.solde_conges === 0) {
            return res.status(400).json({
                success: false,
                message: `Solde de congés insuffisant. Vous n'avez plus de jours disponibles pour cette année (0/18 jours).`
            });
        }
        const payload = { 
            ...data, 
            action: actionDemandee, 
            jours_demandes:  req.body.joursDemandesConge || 0,
            joursDemandesConge: req.body.joursDemandesConge || 0,
            date_debut:      req.body.dateDebut  || null,
            date_fin:        req.body.dateFin    || null,
            motif:           req.body.motif      || ''
        };

        let mlResult;
        try {
            const response = await axios.post(`${FLASK_URL}/predict`, payload, { timeout: 10000 });
            mlResult = response.data;
            if (!mlResult || typeof mlResult.autorisation === 'undefined')
                throw new Error('Réponse ML invalide');
        } catch (flaskErr) {
            return res.status(503).json({
                success: false,
                message: 'Le serveur IA (Flask) est inaccessible. Veuillez lancer : python flask_api.py'
            });
        }

        const autorisationDoc = await Autorisation.create({
            utilisateur:      userId,
            typeUtilisateur:  type,
            actionDemandee,
            scoreIA:          mlResult.scoreIA,
            recommandationIA: mlResult.recommandationIA,
            probabilite:      mlResult.probabilite,
            recommandations:  mlResult.recommandations || [],
            statut:           mlResult.autorisation === 1 ? 'accordee' : 'refusee',
            snapshotEmployee: data
        });

        const probAccordee = mlResult.probabilite?.accordee ?? mlResult.scoreIA ?? 0;

        return res.status(200).json({
            success:           true,
            autorisationId:    autorisationDoc._id,
            autorisation:      mlResult.autorisation === 1,
            scoreIA:           mlResult.scoreIA,
            decision:          mlResult.autorisation === 1 ? 'Accordée' : 'Refusée',
            message:           'Demande analysée par intelligence artificielle.',
            probabilite:       probAccordee,
            probabiliteDetail: mlResult.probabilite,
            recommandations:   mlResult.recommandations?.length ? mlResult.recommandations : ['Analyse effectuée avec succès.'],
            employeeData: {
                nom:              user?.nom    || '',
                prenom:           user?.prenom || '',
                anciennete:       data.anciennete_mois,
                typeContrat:      data.type_contrat,
                soldeConges:      data.solde_conges,
                performance:      profil.performance    ?? null,
                tauxObjectifs:    profil.tauxObjectifs  ?? null,
                nb_absences:      data.nb_absences,
                nb_retards:       data.nb_retards,
                faute:            data.faute_disciplinaire
            }
        });

    } catch (error) {
        console.error('Erreur demanderAutorisation:', error);
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/autorisation/solde-conges ────────────────────────────────────
exports.getSoldeConges = async (req, res) => {
    try {
        const userId = req.user._id || req.user.id;
        const profil = await Employee.findOne({ utilisateur: userId }) || await Manager.findOne({ utilisateur: userId });
        if (!profil) return res.status(404).json({ solde: 18 });

        const annee = new Date().getFullYear();
        const congesPris = await Conge.find({
            employeeId: profil._id,
            type:       'conge_paye',
            statut:     'Accepté',
            dateDebut:  { $gte: new Date(`${annee}-01-01`) }
        });
        const joursPris = congesPris.reduce((sum, c) => sum + (c.dureeJours || 0), 0);
        return res.status(200).json({ solde: Math.max(0, 18 - joursPris) });
    } catch (error) {
        return res.status(500).json({ solde: 18 });
    }
};

// ── GET /api/autorisation/mes-demandes ───────────────────────────────────────
exports.getMesDemandes = async (req, res) => {
    try {
        const userId  = req.user._id || req.user.id;
        const demandes = await Autorisation.find({ utilisateur: userId })
            .sort({ createdAt: -1 })
            .populate('reclamation')
            .limit(20);
        return res.status(200).json({ success: true, demandes });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/autorisation/:id ─────────────────────────────────────────────────
exports.getAutorisationById = async (req, res) => {
    try {
        const auto = await Autorisation.findById(req.params.id).populate('reclamation');
        if (!auto) return res.status(404).json({ message: 'Autorisation non trouvée.' });
        return res.status(200).json({ success: true, autorisation: auto });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── GET /api/autorisation/admin/toutes ───────────────────────────────────────
exports.getToutesDemandesAdmin = async (req, res) => {
    try {
        const demandes = await Autorisation.find()
            .populate('utilisateur', 'nom prenom email')
            .populate('reclamation')
            .sort({ createdAt: -1 });
        return res.status(200).json({ success: true, demandes });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/autorisation/admin/debloquer/:id ─────────────────────────────────
exports.debloquerAutorisation = async (req, res) => {
    try {
        const auto = await Autorisation.findByIdAndUpdate(
            req.params.id,
            { bloquee: true },
            { returnDocument: 'after' }
        );
        if (!auto) return res.status(404).json({ message: 'Autorisation non trouvée.' });
        return res.status(200).json({
            success: true,
            message: `Autorisation débloquée. L'utilisateur peut refaire une demande de "${auto.actionDemandee}".`
        });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/autorisation/admin/archiver/:id ──────────────────────────────────
exports.archiverAutorisation = async (req, res) => {
    try {
        const auto = await Autorisation.findById(req.params.id);
        if (!auto) return res.status(404).json({ message: 'Autorisation non trouvée.' });
        auto.archivee = !auto.archivee;
        await auto.save();
        return res.status(200).json({
            success:  true,
            archivee: auto.archivee,
            message:  auto.archivee ? 'Demande archivée.' : 'Demande désarchivée.'
        });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/autorisation/admin/marquer-vue/:id ───────────────────────────────
exports.marquerVue = async (req, res) => {
    try {
        const auto = await Autorisation.findByIdAndUpdate(
            req.params.id,
            { vue: true },
            { returnDocument: 'after' }
        );
        if (!auto) return res.status(404).json({ message: 'Autorisation non trouvée.' });
        return res.status(200).json({ success: true, message: 'Marquée comme lue.' });
    } catch (error) {
        return res.status(500).json({ message: error.message });
    }
};

// ── PUT /api/autorisation/admin/confirmer/:id ─────────────────────────────────
exports.confirmerAutorisation = async (req, res) => {
    try {
        const adminId = req.user._id || req.user.id;

        const auto = await Autorisation.findById(req.params.id)
            .populate('utilisateur', 'nom prenom email');

        if (!auto) return res.status(404).json({ message: 'Autorisation non trouvée.' });
        if (auto.confirmee) return res.status(400).json({ message: 'Déjà confirmée.' });

        // Récupérer l'admin connecté
        const admin = await User.findById(adminId).populate('role', 'nom').select('nom prenom email role');

        // Générer le PDF
        const { generateConfirmationPDF } = require('../utils/generatePDF');
        const pdfBuffer = await generateConfirmationPDF({
            autorisation: auto,
            employe: auto.utilisateur,
            admin: {
                nom:    admin.nom,
                prenom: admin.prenom,
                email:  admin.email,
                role:   admin.role?.nom || 'Administrateur'
            }
        });

        // Envoyer par email
        const { sendMail } = require('../utils/sendEmail');
        const nodemailer = require('nodemailer');

        const transporter = nodemailer.createTransport({
            host: 'smtp.gmail.com',
            port: 465,
            secure: true,
            auth: { user: process.env.EMAIL_USER, pass: process.env.EMAIL_PASS },
        });

        const actionLabel = {
            demission: 'Démission', reclamation_salaire: 'Réclamation de Salaire',
            conge_annuel: 'Congé Annuel', teletravail: 'Télétravail', formation: 'Formation Professionnelle'
        }[auto.actionDemandee] || auto.actionDemandee;

        const statut = auto.statut === 'accordee' ? 'Accordée' : 'Refusée';
        const decColor = auto.statut === 'accordee' ? '#16a34a' : '#dc2626';
        const decBg    = auto.statut === 'accordee' ? '#f0fdf4' : '#fef2f2';
        const decBord  = auto.statut === 'accordee' ? '#86efac' : '#fca5a5';
        const decIcon  = auto.statut === 'accordee' ? '✅' : '❌';

        await transporter.sendMail({
            from: `"AiForms RH" <${process.env.EMAIL_USER}>`,
            to:   auto.utilisateur.email,
            subject: `Décision sur votre demande de ${actionLabel} — AiForms RH`,
            html: `
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Inter,Arial,sans-serif">
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr><td align="center" style="padding:40px 20px">
      <table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08)">

        <!-- En-tête -->
        <tr><td style="background:#0f172a;padding:32px 40px">
          <table width="100%"><tr>
            <td><span style="color:white;font-size:22px;font-weight:900">Ai</span><span style="color:#E0AA3E;font-size:22px;font-weight:900">Forms</span><br>
            <span style="color:#94a3b8;font-size:11px">Plateforme RH Intelligente</span></td>
            <td align="right"><span style="color:#94a3b8;font-size:11px">Décision Officielle</span></td>
          </tr></table>
        </td></tr>

        <!-- Corps -->
        <tr><td style="padding:36px 40px">
          <p style="color:#64748b;font-size:14px;margin:0 0 6px">Bonjour,</p>
          <h2 style="color:#0f172a;font-size:20px;margin:0 0 24px;font-weight:800">${auto.utilisateur.prenom} ${auto.utilisateur.nom}</h2>

          <p style="color:#475569;font-size:14px;line-height:1.7;margin:0 0 24px">
            Nous vous informons que votre demande de <strong>${actionLabel}</strong> a été examinée par notre service des Ressources Humaines.
          </p>

          <!-- Décision -->
          <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:28px">
            <tr><td style="background:${decBg};border:1.5px solid ${decBord};border-radius:12px;padding:20px;text-align:center">
              <span style="font-size:28px">${decIcon}</span><br>
              <span style="color:${decColor};font-size:16px;font-weight:800;display:block;margin-top:8px">Décision : ${statut}</span>
              <span style="color:#64748b;font-size:12px;display:block;margin-top:4px">Demande de ${actionLabel}</span>
            </td></tr>
          </table>

          <p style="color:#475569;font-size:13.5px;line-height:1.7;margin:0 0 28px">
            ${auto.statut === 'accordee'
              ? `Votre demande a été <strong style="color:#16a34a">accordée</strong>. Vous trouverez en pièce jointe le document officiel signé électroniquement par notre service RH.`
              : `Votre demande n'a pas pu être <strong style="color:#dc2626">accordée</strong> à ce stade. Nous vous invitons à contacter le service RH pour plus d'informations.`
            }
          </p>

          <!-- Infos document -->
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;border-radius:10px;padding:16px;margin-bottom:28px">
            <tr><td style="padding:8px 16px">
              <p style="margin:0;color:#64748b;font-size:12px">Date de décision : <strong style="color:#0f172a">${new Date().toLocaleDateString('fr-FR', { day: '2-digit', month: 'long', year: 'numeric' })}</strong></p>
              <p style="margin:8px 0 0;color:#64748b;font-size:12px">Service : <strong style="color:#0f172a">Direction des Ressources Humaines — AiForms</strong></p>
            </td></tr>
          </table>

          <p style="color:#94a3b8;font-size:12px;line-height:1.6;margin:0">
            Le document officiel certifié est joint à cet email. Veuillez le conserver pour vos archives.
          </p>
        </td></tr>

        <!-- Pied de page -->
        <tr><td style="background:#f8fafc;padding:20px 40px;border-top:1px solid #e2e8f0">
          <p style="color:#94a3b8;font-size:11px;text-align:center;margin:0">
            Ce message est envoyé automatiquement par AiForms RH &mdash; Ne pas répondre directement à cet email.
          </p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body>
</html>
            `,
            attachments: [{
                filename: `confirmation_${auto.actionDemandee}_${Date.now()}.pdf`,
                content:  pdfBuffer,
                contentType: 'application/pdf'
            }]
        });

        // Marquer comme confirmée
        auto.confirmee    = true;
        auto.confirmeePar = adminId;
        auto.vue          = true;
        await auto.save();

        // Si conge_annuel accordé → créer un congé dans la collection conges
        if (auto.actionDemandee === 'conge_annuel' && auto.statut === 'accordee') {
            const empProfil = await Employee.findOne({ utilisateur: auto.utilisateur }) ||
                              await Manager.findOne({ utilisateur: auto.utilisateur });
            if (empProfil) {
                // Anti-doublon strict par autorisationId
                const existe = await Conge.findOne({ autorisationId: auto._id });
                if (!existe) {
                    const snap     = auto.snapshotEmployee || {};
                    const jours    = snap.jours_demandes || snap.joursDemandesConge || 1;
                    const dateDebut = snap.date_debut ? new Date(snap.date_debut) : new Date();
                    const dateFin   = snap.date_fin   ? new Date(snap.date_fin)
                        : new Date(dateDebut.getTime() + (jours - 1) * 86400000);
                    await Conge.create({
                        employeeId:     empProfil._id,
                        autorisationId: auto._id,
                        type:           'conge_paye',
                        statut:         'Accept\u00e9',
                        dureeJours:     jours,
                        dateDebut,
                        dateFin,
                        motif:          snap.motif || 'Autorisation IA',
                        justifie:       true,
                        createdAt:      new Date(),
                        updatedAt:      new Date(),
                    });
                }
            }
        }

        return res.status(200).json({
            success: true,
            message: `Confirmation envoyée par email à ${auto.utilisateur.email}.`
        });

    } catch (error) {
        console.error('Erreur confirmerAutorisation:', error);
        return res.status(500).json({ message: error.message });
    }
};
