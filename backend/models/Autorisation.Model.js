// models/Autorisation.js
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const autorisationSchema = new Schema({
    // Qui fait la demande
    utilisateur: {
        type: Schema.Types.ObjectId,
        ref: 'User',
        required: true
    },
    typeUtilisateur: {
        type: String,
        enum: ['Employee', 'Manager'],
        required: true
    },

    // Type d'action demandée
    actionDemandee: {
        type: String,
        enum: [
            'conge_annuel',
            'demission',
            'reclamation_salaire',
            'teletravail',
            'formation',
            'document',
            'autre'
        ],
        required: true
    },

    // Résultat de l'IA
    scoreIA: {
        type: Number,
        min: 0,
        max: 100
    },
    recommandationIA: {
        type: String,
        enum: ['Accorder', 'Refuser']
    },
    probabilite: {
        refusee: { type: Number },
        accordee: { type: Number }
    },
    recommandations: [{ type: String }],

    // Décision finale
    statut: {
        type: String,
        enum: ['en_attente', 'accordee', 'refusee'],
        default: 'en_attente'
    },

    // Snapshot des données employé au moment de la demande
    snapshotEmployee: {
        anciennete_mois:         { type: Number },
        type_contrat:            { type: String },
        nb_absences:             { type: Number },
        nb_retards:              { type: Number },
        solde_conges:            { type: Number },
        performance:             { type: Number },
        taux_objectifs:          { type: Number },
        heures_sup:              { type: Boolean },
        faute_disciplinaire:     { type: Boolean, default: false },
        nb_reclamations_actives: { type: Number, default: 0 }
    },

    // Formulaire réclamation (rempli après autorisation accordée)
    reclamation: {
        type: Schema.Types.ObjectId,
        ref: 'Reclamation',
        default: null,
        unique: true,
        sparse: true
    },

    // Bloqué par l'admin (réinitialisation nécessaire pour refaire)
    bloquee: {
        type: Boolean,
        default: false
    },

    archivee: {
        type: Boolean,
        default: false
    },

    vue: {
        type: Boolean,
        default: false
    },

    confirmee: {
        type: Boolean,
        default: false
    },

    confirmeePar: {
        type: Schema.Types.ObjectId,
        ref: 'User',
        default: null
    }

}, { timestamps: true });

module.exports = mongoose.model('Autorisation', autorisationSchema);