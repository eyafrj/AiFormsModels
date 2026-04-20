const mongoose = require('mongoose');
const Schema   = mongoose.Schema;

// ── Résultats agrégés d'une enquête ──────────────────────────
const ResultatEnqueteSchema = new Schema({

    enquete: {
        type: Schema.Types.ObjectId,
        ref: 'Enquete',
        required: true,
        unique: true
    },

    // Nombre de répondants
    nbRepondants:  { type: Number, default: 0 },
    nbCibles:      { type: Number, default: 0 },
    tauxReponse:   { type: Number, default: 0 }, // %

    // Scores moyens globaux (0-100)
    scoresMoyens: {
        engagement:       { type: Number, default: 0 },
        satisfaction:     { type: Number, default: 0 },
        stress:           { type: Number, default: 0 },
        fit_organisation: { type: Number, default: 0 },
        risque_depart:    { type: Number, default: 0 }
    },

    // Répartition des niveaux de risque
    repartitionRisque: {
        faible: { type: Number, default: 0 },
        moyen:  { type: Number, default: 0 },
        eleve:  { type: Number, default: 0 }
    },

    // Scores par département
    parDepartement: [{
        departement:  { type: String },
        nbRepondants: { type: Number },
        scores: {
            engagement:       { type: Number },
            satisfaction:     { type: Number },
            stress:           { type: Number },
            risque_depart:    { type: Number }
        }
    }],

    // Actions recommandées globales
    actionsRapides:       [{ type: String }],
    actionsStructurelles: [{ type: String }],
    simulationImpact:     { type: String },

    // Date du dernier calcul
    dernierCalcul: { type: Date, default: Date.now }

}, { timestamps: true });

module.exports = mongoose.model('ResultatEnquete', ResultatEnqueteSchema);
