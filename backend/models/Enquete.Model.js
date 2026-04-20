const mongoose = require('mongoose');
const Schema   = mongoose.Schema;

// ── Schéma Question (embarqué dans Enquete) ───────────────────
const QuestionSchema = new Schema({
    texte: { type: String, required: true },

    type: {
        type: String,
        enum: ['echelle',      // 1 à 5 (Likert)
               'choix_unique', // radio
               'choix_multiple', // checkbox
               'texte_libre'], // réponse ouverte
        required: true
    },

    // Pour choix_unique et choix_multiple
    options: [{ type: String }],

    // Dimension RH mesurée par cette question
    dimension: {
        type: String,
        enum: [
            'engagement',
            'satisfaction',
            'stress',
            'fit_organisation',
            'risque_depart',
            'management',
            'conditions_travail'
        ],
        required: true
    },

    obligatoire: { type: Boolean, default: true },
    ordre:       { type: Number,  default: 0 }
});

// ── Schéma Enquete ────────────────────────────────────────────
const EnqueteSchema = new Schema({

    titre:       { type: String, required: true, trim: true },
    description: { type: String, trim: true },

    // Créée par admin/RH
    creePar: {
        type: Schema.Types.ObjectId,
        ref: 'User',
        required: true
    },

    statut: {
        type: String,
        enum: ['brouillon', 'active', 'terminee', 'archivee'],
        default: 'brouillon'
    },

    // Ciblage
    cible: {
        type: String,
        enum: ['tous', 'departement', 'service', 'individuel'],
        default: 'tous'
    },
    departementsCibles: [{ type: String }],
    servicesCibles:     [{ type: String }],
    utilisateursCibles: [{ type: Schema.Types.ObjectId, ref: 'User' }],

    // Dates
    dateDebut: { type: Date },
    dateFin:   { type: Date },

    // Questions
    questions: [QuestionSchema],

    // Anonyme ou nominatif
    anonyme: { type: Boolean, default: false }

}, { timestamps: true });

module.exports = mongoose.model('Enquete', EnqueteSchema);
