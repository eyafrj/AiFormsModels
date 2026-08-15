const mongoose = require('mongoose');
const Schema   = mongoose.Schema;

// ── Schéma Question (embarqué dans Enquete) ───────────────────
const QuestionSchema = new Schema({
    texte: { type: String, required: true },

    type: {
        type: String,
        enum: ['echelle',
               'choix_unique',
               'choix_multiple',
               'texte_libre',
               'oui_non'],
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
            'conditions_travail',
            'autre'
        ],
        required: true
    },

    obligatoire: { type: Boolean, default: true },
    ordre:       { type: Number,  default: 0 },
    polarite:    { type: String, enum: ['positive', 'negative'], default: 'positive' },
    interpretation: { type: String, enum: ['positif_si_haut', 'positif_si_bas', 'neutre_sans_contexte'], default: 'positif_si_haut' }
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
