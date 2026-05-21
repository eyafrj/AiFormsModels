require('dotenv').config();
const mongoose = require('mongoose');
const Employee = require('./models/employee.Model');
const User     = require('./models/user.Model');
const Enquete  = require('./models/Enquete.Model');
const Reponse  = require('./models/Reponse.Model');
const ResultatEnquete = require('./models/ResultatEnquete.Model');

// ── Profils réalistes ─────────────────────────────────────────
const PROFILS = [
  { nom: 'burn-out',      engagement: 88, satisfaction: 15, stress: 90, fit: 30, risque: 75, niveau: 'eleve' },
  { nom: 'desengagement', engagement: 18, satisfaction: 35, stress: 45, fit: 40, risque: 65, niveau: 'eleve' },
  { nom: 'risque_depart', engagement: 55, satisfaction: 20, stress: 60, fit: 35, risque: 85, niveau: 'eleve' },
  { nom: 'stress_eleve',  engagement: 60, satisfaction: 45, stress: 82, fit: 55, risque: 50, niveau: 'moyen' },
  { nom: 'moyen',         engagement: 55, satisfaction: 55, stress: 50, fit: 55, risque: 40, niveau: 'moyen' },
  { nom: 'positif',       engagement: 85, satisfaction: 80, stress: 20, fit: 85, risque: 10, niveau: 'faible' },
  { nom: 'exemplaire',    engagement: 92, satisfaction: 88, stress: 12, fit: 90, risque: 5,  niveau: 'faible' },
  { nom: 'insatisfait',   engagement: 50, satisfaction: 18, stress: 55, fit: 45, risque: 70, niveau: 'eleve' },
];

function variance(base) {
  return Math.min(100, Math.max(0, base + Math.floor(Math.random() * 16) - 8));
}

function getAnomalie(scores) {
  const anomalies = [];
  if (scores.engagement > 70 && scores.stress > 80)
    anomalies.push({ type: 'incoherence', titre: 'Signal burn-out', detail: `Engagement élevé (${scores.engagement}) malgré stress extrême (${scores.stress})` });
  if (scores.satisfaction < 20 && scores.risque_depart > 65)
    anomalies.push({ type: 'incoherence', titre: 'Insatisfaction critique', detail: `Satisfaction très basse (${scores.satisfaction}) avec risque de départ élevé (${scores.risque_depart})` });
  if (scores.engagement < 20)
    anomalies.push({ type: 'reponses_extremes', titre: 'Désengagement total', detail: `Score engagement critique : ${scores.engagement}/100` });
  return anomalies;
}

function getActions(scores) {
  if (scores.stress > 80) return {
    rapides: ['Entretien individuel urgent', 'Réduction charge de travail immédiate'],
    structurelles: ['Programme bien-être 3 mois', 'Audit de charge trimestriel']
  };
  if (scores.risque_depart > 70) return {
    rapides: ['Entretien de rétention urgent', 'Proposer plan de carrière'],
    structurelles: ['Programme fidélisation', 'Revalorisation salariale']
  };
  if (scores.engagement < 30) return {
    rapides: ['Entretien motivation', 'Redonner des responsabilités'],
    structurelles: ['Révision objectifs', 'Programme de développement']
  };
  if (scores.satisfaction < 25) return {
    rapides: ['Identifier sources insatisfaction', 'Réunion individuelle'],
    structurelles: ['Plan amélioration conditions', 'Révision rémunération']
  };
  return {
    rapides: ['Reconnaître les performances', 'Proposer évolution'],
    structurelles: ['Plan développement professionnel', 'Maintenir bonnes pratiques']
  };
}

async function seed() {
  await mongoose.connect(process.env.MONGO_URI);
  console.log('✅ Connecté à MongoDB');

  // Récupérer tous les employés
  const employees = await Employee.find().populate('utilisateur');
  console.log(`📋 ${employees.length} employés trouvés`);

  // Récupérer ou créer une enquête
  let enquete = await Enquete.findOne({ statut: 'terminee' });
  if (!enquete) {
  // Récupérer n'importe quel user existant comme createur
    const admin = await mongoose.connection.collection('users').findOne({});
    const adminId = admin._id;
    enquete = await Enquete.create({
      titre: 'Enquête Bien-être 2025',
      description: 'Enquête annuelle sur le bien-être des employés',
      creePar: adminId,
      statut: 'terminee',
      cible: 'tous',
      dateDebut: new Date('2025-01-01'),
      dateFin: new Date('2025-12-31'),
      anonyme: false,
      questions: [
        { texte: 'Niveau engagement', type: 'echelle', dimension: 'engagement', ordre: 1, polarite: 'positive' },
        { texte: 'Niveau satisfaction', type: 'echelle', dimension: 'satisfaction', ordre: 2, polarite: 'positive' },
        { texte: 'Niveau stress', type: 'echelle', dimension: 'stress', ordre: 3, polarite: 'positive' },
        { texte: 'Fit organisation', type: 'echelle', dimension: 'fit_organisation', ordre: 4, polarite: 'positive' },
        { texte: 'Risque départ', type: 'echelle', dimension: 'risque_depart', ordre: 5, polarite: 'negative' },
      ]
    });
    console.log('✅ Enquête créée');
  }

  // Supprimer anciennes réponses de cette enquête
  await Reponse.deleteMany({ enquete: enquete._id });
  await ResultatEnquete.deleteMany({ enquete: enquete._id });

  // Créer une réponse par employé
  const reponses = [];
  for (let i = 0; i < employees.length; i++) {
    const emp = employees[i];
    if (!emp.utilisateur) continue;  // skip si utilisateur null
    const profil = PROFILS[i % PROFILS.length];
    const scores = {
      engagement:       variance(profil.engagement),
      satisfaction:     variance(profil.satisfaction),
      stress:           variance(profil.stress),
      fit_organisation: variance(profil.fit),
      risque_depart:    variance(profil.risque),
    };

    // Niveau risque
    let niveauRisque = 'faible';
    if (scores.risque_depart >= 70 || scores.stress >= 85 || scores.satisfaction <= 15) niveauRisque = 'eleve';
    else if (scores.risque_depart >= 50 || scores.stress >= 65 || scores.engagement <= 30) niveauRisque = 'moyen';

    const { rapides, structurelles } = getActions(scores);

    const reponse = await Reponse.create({
      enquete:    enquete._id,
      utilisateur: emp.utilisateur._id,
      employee:   emp._id,
      reponses:   [],
      scores,
      niveauRisque,
      actionsRapides:       rapides,
      actionsStructurelles: structurelles,
      simulationImpact:     `engagement estimé +5pts dans 3 mois`,
      statut: 'soumise',
      dateReponse: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000)
    });
    reponses.push({ reponse, emp, scores, niveauRisque });
  }
  console.log(`✅ ${reponses.length} réponses créées`);

  // Agréger par département
  const parDept = {};
  for (const { emp, scores } of reponses) {
    const dept = emp.departement;
    if (!parDept[dept]) parDept[dept] = { scores: [], nb: 0 };
    parDept[dept].scores.push(scores);
    parDept[dept].nb++;
  }

  const parDepartement = Object.entries(parDept).map(([dept, data]) => ({
    departement: dept,
    nbRepondants: data.nb,
    scores: {
      engagement:       Math.round(data.scores.reduce((s, r) => s + r.engagement, 0) / data.nb),
      satisfaction:     Math.round(data.scores.reduce((s, r) => s + r.satisfaction, 0) / data.nb),
      stress:           Math.round(data.scores.reduce((s, r) => s + r.stress, 0) / data.nb),
      risque_depart:    Math.round(data.scores.reduce((s, r) => s + r.risque_depart, 0) / data.nb),
    }
  }));

  // Scores moyens globaux
  const scoresMoyens = {
    engagement:       Math.round(reponses.reduce((s, r) => s + r.scores.engagement, 0) / reponses.length),
    satisfaction:     Math.round(reponses.reduce((s, r) => s + r.scores.satisfaction, 0) / reponses.length),
    stress:           Math.round(reponses.reduce((s, r) => s + r.scores.stress, 0) / reponses.length),
    fit_organisation: Math.round(reponses.reduce((s, r) => s + r.scores.fit_organisation, 0) / reponses.length),
    risque_depart:    Math.round(reponses.reduce((s, r) => s + r.scores.risque_depart, 0) / reponses.length),
  };

  // Répartition risque
  const repartitionRisque = {
    faible: reponses.filter(r => r.niveauRisque === 'faible').length,
    moyen:  reponses.filter(r => r.niveauRisque === 'moyen').length,
    eleve:  reponses.filter(r => r.niveauRisque === 'eleve').length,
  };

  await ResultatEnquete.create({
    enquete: enquete._id,
    nbRepondants: reponses.length,
    nbCibles: employees.length,
    tauxReponse: 100,
    scoresMoyens,
    repartitionRisque,
    parDepartement,
    actionsRapides: ['Entretien individuel urgent pour profils à risque', 'Atelier gestion du stress'],
    actionsStructurelles: ['Programme bien-être annuel', 'Révision politique RH'],
    simulationImpact: 'Amélioration engagement +8pts en 3 mois',
    dernierCalcul: new Date()
  });

  console.log('✅ ResultatEnquete créé');
  console.log('📊 Scores moyens:', scoresMoyens);
  console.log('📊 Répartition risque:', repartitionRisque);
  console.log('📊 Départements:', parDepartement.map(d => `${d.departement}(${d.nbRepondants})`).join(', '));

  await mongoose.disconnect();
  console.log('✅ Seed terminé !');
}

seed().catch(console.error);
