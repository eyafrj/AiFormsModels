const mongoose = require('mongoose');
const Schema   = mongoose.Schema;

// ── Réponse à une question ────────────────────────────────────
const ReponseQuestionSchema = new Schema({
    questionId: {
        type: Schema.Types.ObjectId,
        required: true
    },
    dimension:  { type: String },  // copié depuis la question
    type:       { type: String },  // copié depuis la question

    // Valeur selon le type
    valeurEchelle:   { type: Number, min: 1, max: 5 }, // pour echelle
    valeurTexte:     { type: String },                  // pour texte_libre
    valeurChoix:     [{ type: String }]                 // pour choix_unique/multiple 
});

// ── Schéma Reponse (une soumission complète) ──────────────────
const ReponseSchema = new Schema({

    enquete: {
        type: Schema.Types.ObjectId,
        ref: 'Enquete',
        required: true
    },

    // Null si enquête anonyme
    utilisateur: {
        type: Schema.Types.ObjectId,
        ref: 'User',
        default: null
    },

    employee: {
        type: Schema.Types.ObjectId,
        ref: 'Employee',
        default: null
    },

    // Réponses aux questions
    reponses: [ReponseQuestionSchema],

    // ── Scores calculés par le modèle ML ─────────────────────
    scores: {
        engagement:       { type: Number, min: 0, max: 100, default: null },
        satisfaction:     { type: Number, min: 0, max: 100, default: null },
        stress:           { type: Number, min: 0, max: 100, default: null },
        fit_organisation: { type: Number, min: 0, max: 100, default: null },
        risque_depart:    { type: Number, min: 0, max: 100, default: null }
    },

    // Niveau de risque global
    niveauRisque: {
        type: String,
        enum: ['faible', 'moyen', 'eleve'],
        default: null
    },

    // Actions recommandées générées par l'IA
    actionsRapides:       [{ type: String }],
    actionsStructurelles: [{ type: String }],
    simulationImpact:     { type: String },

    // Anomalies détectées par les modèles ML
    anomalies: [{
        type:   { type: String },
        titre:  { type: String },
        detail: { type: String }
    }],

    // Analyse NLP par question texte libre
    nlpParQuestion: [{
        questionId:    { type: String },
        questionTexte: { type: String },
        dimension:     { type: String },
        nbAnalyses:    { type: Number },
        scoreMoyen:    { type: Number },
        sentiments:    { positif: Number, neutre: Number, negatif: Number },
        themes:        [{ type: String }],
        details: [{
            texte:     { type: String },
            sentiment: { type: String },
            themes:    [{ type: String }]
        }]
    }],

    // Statut de la soumission
    statut: {
        type: String,
        enum: ['en_cours', 'soumise'],
        default: 'soumise'
    },

    dateReponse: { type: Date, default: Date.now }

}, { timestamps: true });

// Un employé ne peut répondre qu'une fois par enquête
ReponseSchema.index({ enquete: 1, utilisateur: 1 }, { unique: true, sparse: true });

module.exports = mongoose.model('Reponse', ReponseSchema);
