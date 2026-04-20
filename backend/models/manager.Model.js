const mongoose = require('mongoose');
const Schema = mongoose.Schema;

const managerSchema = new Schema({
    utilisateur: {
        type: mongoose.Schema.Types.ObjectId,
        ref: 'User',
        required: true
    },
    // Infos spécifiques au Manager
    departement: {
        type: String,
        required: true
    },
    niveauHierarchique: {
        type: String,
        enum: ['Junior', 'Senior', 'Directeur'],
        required: true
    },
    budgetGere: {
        type: Number,
        default: 0
    },
    equipe: [{
        type: mongoose.Schema.Types.ObjectId,
        ref: 'Employee'  // Liste des employés sous sa responsabilité
    }],
    objectifs: {
        type: String
    },
    dateDebutMandat: {
        type: Date,
        default: Date.now
    },
 // ── Champs ajoutés pour l'IA ──────────────────────────────
  dateDebutPoste:  { type: Date,    default: Date.now },
  performance:     { type: Number,  min: 1, max: 5, default: null },
  tauxObjectifs:   { type: Number,  min: 0, max: 100, default: null },
  heuresSup:       { type: Boolean, default: false },

}, { timestamps: true });

module.exports = mongoose.model('Manager', managerSchema);