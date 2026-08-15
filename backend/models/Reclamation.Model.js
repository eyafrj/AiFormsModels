// models/Reclamation.js
const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const reclamationSchema = new Schema({
    // Liée à l'autorisation accordée
    autorisation: {
        type: Schema.Types.ObjectId,
        ref: 'Autorisation',
        required: true
    },
    utilisateur: {
        type: Schema.Types.ObjectId,
        ref: 'User',
        required: true
    },

    // Type identique à l'autorisation accordée
    type: {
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

    statut: {
        type: String,
        enum: ['soumise', 'en_cours', 'traitee', 'rejetee'],
        default: 'soumise'
    },

    // ── Champs spécifiques par type ────────────────────────────────

    // 💼 Démission
    demission: {
        motif:       { type: String },
        datePreavis: { type: Date },
        dateDepart:  { type: Date }
    },

    // 💰 Réclamation Salaire
    salaire: {
        moisConcerne: { type: String },   // ex: "2024-03"
        montantReclame: { type: Number },
        description:  { type: String },
        preuveFichier: { type: String }   // URL/path fichier uploadé
    },

    // 📄 Demande Document
    document: {
        typeDocument: {
            type: String,
            enum: ['attestation_travail', 'bulletin_salaire', 'contrat', 'autre']
        },
        fichierJoint: { type: String },
        description:  { type: String }
    },

    // 🏖️ Congé annuel
    conge: {
        dateDebut:    { type: Date },
        dateFin:      { type: Date },
        nombreJours:  { type: Number },
        motif:        { type: String }
    },

    // 💻 Télétravail
    teletravail: {
        dateDebut:    { type: Date },
        dateFin:      { type: Date },
        joursParSemaine: { type: Number, min: 1, max: 5 },
        justification: { type: String }
    },

    // 🎓 Formation
    formation: {
        intitule:     { type: String },
        organisme:    { type: String },
        dateDebut:    { type: Date },
        dateFin:      { type: Date },
        cout:         { type: Number },
        justification: { type: String }
    },

    // ✍️ Texte libre / Autre
    texteLibre: {
        description: { type: String },
        fichierJoint: { type: String }
    },

    // Commentaire du manager/RH
    commentaireRH: { type: String },

    // true = contestation d'un refus, false = execution d'une autorisation accordee
    estContestation: { type: Boolean, default: false },

    // Motif de contestation (rempli par l'employe)
    motifContestation: { type: String }

}, { timestamps: true });

module.exports = mongoose.model('Reclamation', reclamationSchema);