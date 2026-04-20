//Statut , Salaire TypeContrat Service Departement Poste
const mongoose = require('mongoose');
const Schema = mongoose.Schema;
const employeeSchema = new Schema({
    utilisateur: {type: mongoose.Schema.Types.ObjectId, ref:'User', required : true},

    salaire: { 
        type: Number,
        required: true
    },
    typeContrat: {
        type: String,
        enum :['CDI', 'CDD', 'Stage', 'Freelance'],
        required: true
    },
    service: {
        type: String,
        enum : ['Ressources Humaines', 'Informatique', 'Marketing', 'Finance', 'Production'],
        required: true
        
    },
    departement: {
        type: String,
        required: true
    },
    poste: {
        type: String,
        enum : [ 'Développeur', 'Analyste', 'Designer', 'Technicien'],
        required: true
    },
 // ── Champs ajoutés pour l'IA ──────────────────────────────
  dateDebutPoste:  { type: Date,    default: Date.now },
  performance:     { type: Number,  min: 1, max: 5, default: null },
  tauxObjectifs:   { type: Number,  min: 0, max: 100, default: null },
  heuresSup:       { type: Boolean, default: false },
 
},
 { timestamps: true });
    module.exports = mongoose.model('Employee', employeeSchema);