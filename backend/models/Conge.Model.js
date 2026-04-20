const mongoose = require('mongoose');

// ── Modèle Congé / Absence / Retard ───────────────────────────
// NE TOUCHE PAS aux modèles existants
// Référence Employee (pas User directement)

const CongeSchema = new mongoose.Schema({

  employeeId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'Employee',
    required: true
  },

  type: {
    type: String,
    enum: ['absence', 'retard', 'conge_paye', 'maladie', 'conge_sans_solde', 'conge_maternite'],
    required: true
  },

  dateDebut:   { type: Date, required: true },
  dateFin:     { type: Date, required: true },

  // Calculé automatiquement avant save
  dureeJours:  { type: Number, default: 0 },
  dureeHeures: { type: Number, default: 0 },

  motif:       { type: String, trim: true },
  justifie:    { type: Boolean, default: false },
  document:    { type: String },   // URL pièce jointe

  statut: {
    type: String,
    enum: ['En attente', 'Accepté', 'Refusé'],
    default: 'En attente'
  },

  commentaireRH:  { type: String },
  validePar: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User'
  },
  dateValidation: { type: Date }

}, { timestamps: true });

// Calcul automatique durée
CongeSchema.pre('save', async function() {
  if (this.dateDebut && this.dateFin) {
    const diff       = this.dateFin - this.dateDebut;
    this.dureeJours  = Math.ceil(diff / (1000 * 60 * 60 * 24));
    this.dureeHeures = Math.ceil(diff / (1000 * 60 * 60));
  }
});

module.exports = mongoose.models.Conge || mongoose.model('Conge', CongeSchema);