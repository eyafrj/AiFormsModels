/**
 * seed_enquetes_test.js
 * Crée 6 enquêtes de test couvrant tous les cas RH et tous les types de questions
 * Usage : node seed_enquetes_test.js
 */

require('dotenv').config();
const mongoose = require('mongoose');
const Enquete  = require('./models/Enquete.Model');
const User     = require('./models/user.Model');

const MONGO_URI = process.env.MONGO_URI || 'mongodb://localhost:27017/eyaPfe';

const ENQUETES = [
  // ─────────────────────────────────────────────────────────────
  // CAS 1 : PROFIL EXEMPLAIRE (engagement élevé + stress faible)
  // Types : echelle + oui_non + texte_libre
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[TEST] Cas 1 - Profil Exemplaire',
    description: 'Attendu : engagement ~90, stress ~10, niveau FAIBLE. Répondre positivement.',
    cible: 'tous',
    anonyme: false,
    questions: [
      { texte: 'Je me sens très engagé dans mon travail (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'engagement', obligatoire: true, ordre: 0 },
      { texte: 'Je suis fier de travailler dans cette entreprise (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'engagement', obligatoire: true, ordre: 1 },
      { texte: 'Mon niveau de stress est gérable (1=très stressé, 5=pas stressé)', type: 'echelle', dimension: 'stress', obligatoire: true, ordre: 2 },
      { texte: 'Je réussis à déconnecter après le travail (1=jamais, 5=toujours)', type: 'echelle', dimension: 'stress', obligatoire: true, ordre: 3 },
      { texte: 'Recommanderiez-vous cette entreprise à un ami ?', type: 'oui_non', dimension: 'engagement', obligatoire: true, polarite: 'positive', ordre: 4 },
      { texte: 'Avez-vous des symptômes de burn-out ?', type: 'oui_non', dimension: 'stress', obligatoire: true, polarite: 'negative', ordre: 5 },
      { texte: 'Décrivez ce qui vous motive au quotidien', type: 'texte_libre', dimension: 'engagement', obligatoire: false, ordre: 6 },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // CAS 2 : DÉSENGAGEMENT CRITIQUE
  // Types : echelle + oui_non + choix_multiple + texte_libre
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[TEST] Cas 2 - Désengagement Critique',
    description: 'Attendu : engagement ~10-20, niveau ELEVE. Répondre négativement.',
    cible: 'tous',
    anonyme: false,
    questions: [
      { texte: 'Je me sens engagé dans mon travail (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'engagement', obligatoire: true, ordre: 0 },
      { texte: 'Je suis motivé par mes missions (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'engagement', obligatoire: true, ordre: 1 },
      { texte: 'Je me sens valorisé par mon manager (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'engagement', obligatoire: true, ordre: 2 },
      { texte: 'Êtes-vous satisfait de votre poste actuel ?', type: 'oui_non', dimension: 'engagement', obligatoire: true, polarite: 'positive', ordre: 3 },
      { texte: 'Quels aspects vous démotivent ?', type: 'choix_multiple', dimension: 'engagement', obligatoire: false, ordre: 4, options: ['Manque de reconnaissance', 'Tâches répétitives', 'Mauvaise ambiance', 'Pas de perspectives', 'Surcharge'] },
      { texte: 'Exprimez librement votre ressenti sur votre travail', type: 'texte_libre', dimension: 'engagement', obligatoire: false, ordre: 5 },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // CAS 3 : STRESS ÉLEVÉ / BURN-OUT
  // Types : echelle + oui_non + choix_unique + texte_libre
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[TEST] Cas 3 - Stress Élevé / Burn-out',
    description: 'Attendu : stress ~80-90, niveau ELEVE. Répondre négativement sur stress.',
    cible: 'tous',
    anonyme: false,
    questions: [
      { texte: 'Mon niveau de stress au travail est gérable (1=très stressé, 5=pas stressé)', type: 'echelle', dimension: 'stress', obligatoire: true, ordre: 0 },
      { texte: 'Je réussis à déconnecter après mes heures (1=jamais, 5=toujours)', type: 'echelle', dimension: 'stress', obligatoire: true, ordre: 1 },
      { texte: 'Ma charge de travail est raisonnable (1=ingérable, 5=gérable)', type: 'echelle', dimension: 'stress', obligatoire: true, ordre: 2 },
      { texte: 'Avez-vous des difficultés à vous concentrer à cause du stress ?', type: 'oui_non', dimension: 'stress', obligatoire: true, polarite: 'negative', ordre: 3 },
      { texte: 'Avez-vous déjà pensé à prendre un arrêt maladie ?', type: 'oui_non', dimension: 'stress', obligatoire: true, polarite: 'negative', ordre: 4 },
      { texte: 'Quelle est la principale source de votre stress ?', type: 'choix_unique', dimension: 'stress', obligatoire: false, ordre: 5, options: ['Charge de travail', 'Relations avec le manager', 'Délais serrés', 'Manque de ressources', 'Conflits d\'équipe'] },
      { texte: 'Décrivez votre niveau de stress en quelques mots', type: 'texte_libre', dimension: 'stress', obligatoire: false, ordre: 6 },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // CAS 4 : RISQUE DE DÉPART CRITIQUE
  // Types : echelle + oui_non + choix_unique + texte_libre
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[TEST] Cas 4 - Risque Départ Critique',
    description: 'Attendu : risque_depart ~80-90, niveau ELEVE. Répondre comme quelqu\'un qui veut partir.',
    cible: 'tous',
    anonyme: false,
    questions: [
      { texte: 'J\'envisage de rester dans cette entreprise (1=je veux partir, 5=je reste)', type: 'echelle', dimension: 'risque_depart', obligatoire: true, ordre: 0 },
      { texte: 'Je me vois évoluer ici dans 2 ans (1=non, 5=oui absolument)', type: 'echelle', dimension: 'risque_depart', obligatoire: true, ordre: 1 },
      { texte: 'Je recommanderais cette entreprise comme employeur', type: 'oui_non', dimension: 'risque_depart', obligatoire: true, polarite: 'positive', ordre: 2 },
      { texte: 'Avez-vous déjà postulé ailleurs ces 3 derniers mois ?', type: 'oui_non', dimension: 'risque_depart', obligatoire: true, polarite: 'negative', ordre: 3 },
      { texte: 'Raison principale de départ éventuel ?', type: 'choix_unique', dimension: 'risque_depart', obligatoire: false, ordre: 4, options: ['Salaire insuffisant', 'Manque d\'évolution', 'Management', 'Ambiance', 'Projet personnel'] },
      { texte: 'Qu\'est-ce qui vous ferait rester ?', type: 'texte_libre', dimension: 'risque_depart', obligatoire: false, ordre: 5 },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // CAS 5 : ENQUÊTE COMPLÈTE 5 DIMENSIONS
  // Types : tous les types (echelle + oui_non + choix_unique + choix_multiple + texte_libre)
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[TEST] Cas 5 - Enquête Complète 5 Dimensions',
    description: 'Couvre toutes les dimensions et tous les types. Tester avec profil mixte.',
    cible: 'tous',
    anonyme: false,
    questions: [
      // Engagement
      { texte: 'Je me sens engagé dans mon travail (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'engagement', obligatoire: true, ordre: 0 },
      { texte: 'Êtes-vous fier de travailler ici ?', type: 'oui_non', dimension: 'engagement', obligatoire: true, polarite: 'positive', ordre: 1 },
      // Satisfaction
      { texte: 'Je suis satisfait de mes conditions de travail (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'satisfaction', obligatoire: true, ordre: 2 },
      { texte: 'Quels aspects amélioreriez-vous ?', type: 'choix_multiple', dimension: 'satisfaction', obligatoire: false, ordre: 3, options: ['Rémunération', 'Horaires', 'Ambiance', 'Outils', 'Management'] },
      // Stress
      { texte: 'Mon niveau de stress est gérable (1=très stressé, 5=pas stressé)', type: 'echelle', dimension: 'stress', obligatoire: true, ordre: 4 },
      { texte: 'Avez-vous des symptômes physiques liés au stress ?', type: 'oui_non', dimension: 'stress', obligatoire: true, polarite: 'negative', ordre: 5 },
      // Fit organisation
      { texte: 'Je me sens aligné avec les valeurs de l\'entreprise (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'fit_organisation', obligatoire: true, ordre: 6 },
      { texte: 'Partagez-vous la vision de l\'entreprise ?', type: 'oui_non', dimension: 'fit_organisation', obligatoire: true, polarite: 'positive', ordre: 7 },
      // Risque départ
      { texte: 'J\'envisage de rester dans l\'entreprise (1=je veux partir, 5=je reste)', type: 'echelle', dimension: 'risque_depart', obligatoire: true, ordre: 8 },
      { texte: 'Principale raison de départ éventuel ?', type: 'choix_unique', dimension: 'risque_depart', obligatoire: false, ordre: 9, options: ['Salaire', 'Évolution', 'Management', 'Ambiance', 'Aucune - je reste'] },
      // Texte libre global
      { texte: 'Commentaires libres sur votre expérience', type: 'texte_libre', dimension: 'engagement', obligatoire: false, ordre: 10 },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // CAS 6 : SATISFACTION + FIT ORGANISATION
  // Types : echelle + choix_multiple + texte_libre
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[TEST] Cas 6 - Satisfaction & Fit Organisation',
    description: 'Attendu : satisfaction et fit_organisation mesurés. Tester les deux sens.',
    cible: 'tous',
    anonyme: false,
    questions: [
      { texte: 'Je suis satisfait de ma rémunération (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'satisfaction', obligatoire: true, ordre: 0 },
      { texte: 'Je suis satisfait de l\'ambiance de travail (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'satisfaction', obligatoire: true, ordre: 1 },
      { texte: 'Êtes-vous satisfait de votre équilibre vie pro/perso ?', type: 'oui_non', dimension: 'satisfaction', obligatoire: true, polarite: 'positive', ordre: 2 },
      { texte: 'Je me reconnais dans les valeurs de l\'entreprise (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'fit_organisation', obligatoire: true, ordre: 3 },
      { texte: 'Je comprends et adhère à la stratégie de l\'entreprise (1=pas du tout, 5=totalement)', type: 'echelle', dimension: 'fit_organisation', obligatoire: true, ordre: 4 },
      { texte: 'Quels aspects de la culture d\'entreprise appréciez-vous ?', type: 'choix_multiple', dimension: 'fit_organisation', obligatoire: false, ordre: 5, options: ['Innovation', 'Collaboration', 'Transparence', 'Flexibilité', 'Diversité'] },
      { texte: 'Décrivez votre rapport aux valeurs de l\'entreprise', type: 'texte_libre', dimension: 'fit_organisation', obligatoire: false, ordre: 6 },
    ]
  },
];

async function seed() {
  await mongoose.connect(MONGO_URI);
  console.log('MongoDB connecté');

  // Trouver n'importe quel utilisateur actif
  const admin = await User.findOne({ isActive: true });
  if (!admin) {
    console.error('Aucun admin trouvé. Créez un admin d\'abord.');
    process.exit(1);
  }
  console.log(`Admin trouvé : ${admin.email}`);

  // Supprimer les anciennes enquêtes de test
  const deleted = await Enquete.deleteMany({ titre: /^\[TEST\]/ });
  console.log(`${deleted.deletedCount} anciennes enquêtes de test supprimées`);

  // Créer les nouvelles
  const dateDebut = new Date();
  const dateFin   = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000); // +30 jours

  for (const e of ENQUETES) {
    const enquete = await Enquete.create({
      ...e,
      creePar:  admin._id,
      statut:   'active',
      dateDebut,
      dateFin,
    });
    console.log(`✅ Créée : ${enquete.titre} (${enquete.questions.length} questions)`);
  }

  console.log('\n=== RÉSUMÉ ===');
  console.log(`${ENQUETES.length} enquêtes de test créées et publiées`);
  console.log('\nCas couverts :');
  console.log('  Cas 1 : Profil Exemplaire        → répondre positivement');
  console.log('  Cas 2 : Désengagement Critique    → répondre négativement');
  console.log('  Cas 3 : Stress Élevé / Burn-out   → répondre négativement sur stress');
  console.log('  Cas 4 : Risque Départ Critique    → répondre comme quelqu\'un qui veut partir');
  console.log('  Cas 5 : Enquête Complète 5D       → tester profil mixte');
  console.log('  Cas 6 : Satisfaction & Fit        → tester les deux sens');
  console.log('\nTypes couverts : echelle, oui_non (positive+negative), choix_unique, choix_multiple, texte_libre');

  await mongoose.disconnect();
}

seed().catch(e => { console.error(e); process.exit(1); });
