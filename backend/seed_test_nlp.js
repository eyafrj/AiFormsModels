/**
 * seed_test_nlp.js
 * Enquêtes pour tester la performance NLP (CamemBERT) sur textes libres et choix
 * Usage : node seed_test_nlp.js
 */

require('dotenv').config();
const mongoose = require('mongoose');
const Enquete  = require('./models/Enquete.Model');
const User     = require('./models/user.Model');

const MONGO_URI = process.env.MONGO_URI || 'mongodb://localhost:27017/eyaPfe';

const ENQUETES_NLP = [

  // ─────────────────────────────────────────────────────────────
  // TEST NLP 1 : TEXTES LIBRES ENGAGEMENT
  // Tester si CamemBERT distingue texte très positif / neutre / très négatif
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[NLP] Test 1 - Textes Libres Engagement',
    description: `GUIDE DE TEST :
SCORE ATTENDU BAS (~10-20)   → répondre : "Je n'ai plus aucune motivation, je viens travailler uniquement pour le salaire, je me sens inutile et ignoré par mon équipe"
SCORE ATTENDU MOYEN (~45-55) → répondre : "Mon travail est correct, certains jours sont meilleurs que d'autres, je fais ce qu'on me demande"
SCORE ATTENDU HAUT (~80-90)  → répondre : "Je suis passionné par mon travail, je me sens valorisé et j'adore collaborer avec mon équipe chaque jour"`,
    cible: 'tous',
    anonyme: false,
    questions: [
      {
        texte: 'Décrivez en quelques phrases comment vous vous sentez dans votre travail au quotidien',
        type: 'texte_libre', dimension: 'engagement', obligatoire: true, ordre: 0
      },
      {
        texte: 'Qu\'est-ce qui vous donne envie de venir travailler le matin ?',
        type: 'texte_libre', dimension: 'engagement', obligatoire: true, ordre: 1
      },
      {
        texte: 'Comment décririez-vous votre niveau d\'implication dans vos missions ?',
        type: 'texte_libre', dimension: 'engagement', obligatoire: true, ordre: 2
      },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // TEST NLP 2 : TEXTES LIBRES STRESS
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[NLP] Test 2 - Textes Libres Stress',
    description: `GUIDE DE TEST :
SCORE STRESS BAS (~5-15) affiché   → répondre : "Je gère très bien mon stress, je suis serein et j'arrive à déconnecter facilement après le travail"
SCORE STRESS MOYEN (~45-55) affiché → répondre : "Parfois les délais me stressent un peu mais en général je m'en sors bien"
SCORE STRESS HAUT (~80-90) affiché  → répondre : "Je suis complètement épuisé, je n'arrive plus à dormir à cause du travail, je me sens au bord du burn-out"`,
    cible: 'tous',
    anonyme: false,
    questions: [
      {
        texte: 'Décrivez votre niveau de stress au travail et comment vous le gérez',
        type: 'texte_libre', dimension: 'stress', obligatoire: true, ordre: 0
      },
      {
        texte: 'Comment vous sentez-vous physiquement et mentalement en ce moment ?',
        type: 'texte_libre', dimension: 'stress', obligatoire: true, ordre: 1
      },
      {
        texte: 'Arrivez-vous à déconnecter du travail après vos heures ? Expliquez',
        type: 'texte_libre', dimension: 'stress', obligatoire: true, ordre: 2
      },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // TEST NLP 3 : TEXTES LIBRES RISQUE DÉPART
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[NLP] Test 3 - Textes Libres Risque Départ',
    description: `GUIDE DE TEST :
RISQUE BAS (~5-15) affiché   → répondre : "Je me vois rester ici encore de nombreuses années, j'ai des projets à long terme dans cette entreprise"
RISQUE MOYEN (~45-55) affiché → répondre : "Je suis bien ici pour l'instant mais je reste ouvert aux opportunités si quelque chose d'intéressant se présente"
RISQUE HAUT (~80-90) affiché  → répondre : "Je cherche activement un autre poste, je ne me vois plus ici dans 6 mois, cette entreprise ne correspond plus à mes attentes"`,
    cible: 'tous',
    anonyme: false,
    questions: [
      {
        texte: 'Où vous voyez-vous professionnellement dans 2 ans ?',
        type: 'texte_libre', dimension: 'risque_depart', obligatoire: true, ordre: 0
      },
      {
        texte: 'Qu\'est-ce qui vous ferait quitter ou rester dans cette entreprise ?',
        type: 'texte_libre', dimension: 'risque_depart', obligatoire: true, ordre: 1
      },
      {
        texte: 'Comment décririez-vous votre attachement à cette entreprise ?',
        type: 'texte_libre', dimension: 'risque_depart', obligatoire: true, ordre: 2
      },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // TEST NLP 4 : CHOIX MULTIPLES - ENGAGEMENT
  // Tester si CamemBERT score correctement les phrases construites depuis les choix
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[NLP] Test 4 - Choix Multiples Engagement',
    description: `GUIDE DE TEST :
SCORE BAS   → choisir : "Manque de reconnaissance" + "Pas de perspectives" + "Tâches répétitives"
SCORE MOYEN → choisir : "Manque de reconnaissance"
SCORE HAUT  → choisir : "Bonne ambiance" + "Projets stimulants"`,
    cible: 'tous',
    anonyme: false,
    questions: [
      {
        texte: 'Quels aspects positifs vous engagent dans votre travail ?',
        type: 'choix_multiple', dimension: 'engagement', obligatoire: true, ordre: 0,
        options: ['Bonne ambiance', 'Projets stimulants', 'Autonomie', 'Reconnaissance', 'Évolution possible']
      },
      {
        texte: 'Quels aspects négatifs réduisent votre engagement ?',
        type: 'choix_multiple', dimension: 'engagement', obligatoire: true, ordre: 1,
        options: ['Manque de reconnaissance', 'Pas de perspectives', 'Tâches répétitives', 'Mauvaise ambiance', 'Surcharge']
      },
      {
        texte: 'Quel mot décrit le mieux votre état d\'esprit au travail ?',
        type: 'choix_unique', dimension: 'engagement', obligatoire: true, ordre: 2,
        options: ['Passionné', 'Motivé', 'Neutre', 'Démotivé', 'Épuisé']
      },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // TEST NLP 5 : CHOIX MULTIPLES - STRESS
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[NLP] Test 5 - Choix Multiples Stress',
    description: `GUIDE DE TEST :
STRESS BAS affiché  → choisir : "Aucun symptôme" / "Je gère bien" / "Serein"
STRESS MOYEN affiché → choisir : "Fatigue légère" / "Délais serrés"
STRESS HAUT affiché  → choisir : "Insomnies" + "Maux de tête" + "Anxiété" / "Charge excessive"`,
    cible: 'tous',
    anonyme: false,
    questions: [
      {
        texte: 'Quels symptômes de stress ressentez-vous ?',
        type: 'choix_multiple', dimension: 'stress', obligatoire: true, ordre: 0,
        options: ['Aucun symptôme', 'Fatigue légère', 'Insomnies', 'Maux de tête', 'Anxiété', 'Irritabilité']
      },
      {
        texte: 'Quelle est la principale source de stress dans votre travail ?',
        type: 'choix_unique', dimension: 'stress', obligatoire: true, ordre: 1,
        options: ['Aucune - je suis serein', 'Délais serrés', 'Charge excessive', 'Relations difficiles', 'Manque de clarté']
      },
      {
        texte: 'Comment qualifieriez-vous votre charge de travail actuelle ?',
        type: 'choix_unique', dimension: 'stress', obligatoire: true, ordre: 2,
        options: ['Très gérable', 'Gérable', 'Parfois lourde', 'Souvent excessive', 'Ingérable']
      },
    ]
  },

  // ─────────────────────────────────────────────────────────────
  // TEST NLP 6 : MIXTE TEXTE + CHOIX (même dimension)
  // Tester la cohérence entre texte libre et choix sur la même dimension
  // ─────────────────────────────────────────────────────────────
  {
    titre: '[NLP] Test 6 - Mixte Texte + Choix (Cohérence)',
    description: `GUIDE DE TEST - répondre de manière COHÉRENTE :
PROFIL POSITIF  → texte positif + choix positifs → attendu engagement~80+
PROFIL NÉGATIF  → texte négatif + choix négatifs → attendu engagement~15-
PROFIL INCOHÉRENT → texte positif + choix négatifs → observer le score moyen`,
    cible: 'tous',
    anonyme: false,
    questions: [
      {
        texte: 'Décrivez votre engagement en quelques mots',
        type: 'texte_libre', dimension: 'engagement', obligatoire: true, ordre: 0
      },
      {
        texte: 'Quel mot décrit le mieux votre motivation ?',
        type: 'choix_unique', dimension: 'engagement', obligatoire: true, ordre: 1,
        options: ['Passionné', 'Motivé', 'Neutre', 'Démotivé', 'Épuisé']
      },
      {
        texte: 'Quels facteurs influencent votre engagement ?',
        type: 'choix_multiple', dimension: 'engagement', obligatoire: true, ordre: 2,
        options: ['Projets stimulants', 'Bonne équipe', 'Reconnaissance', 'Manque de sens', 'Pas de perspectives']
      },
      {
        texte: 'Expliquez pourquoi vous avez choisi ces facteurs',
        type: 'texte_libre', dimension: 'engagement', obligatoire: true, ordre: 3
      },
    ]
  },

];

async function seed() {
  await mongoose.connect(MONGO_URI);
  console.log('MongoDB connecté');

  const admin = await User.findOne({ isActive: true });
  if (!admin) { console.error('Aucun utilisateur actif trouvé.'); process.exit(1); }
  console.log(`Utilisateur : ${admin.email}`);

  const deleted = await Enquete.deleteMany({ titre: /^\[NLP\]/ });
  console.log(`${deleted.deletedCount} anciennes enquêtes NLP supprimées`);

  const dateDebut = new Date();
  const dateFin   = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000);

  for (const e of ENQUETES_NLP) {
    const enquete = await Enquete.create({
      ...e, creePar: admin._id, statut: 'active', dateDebut, dateFin,
    });
    console.log(`✅ ${enquete.titre} (${enquete.questions.length} questions)`);
  }

  console.log('\n=== RÉSUMÉ ===');
  console.log('Test 1 : Textes libres Engagement  → 3 textes libres');
  console.log('Test 2 : Textes libres Stress       → 3 textes libres');
  console.log('Test 3 : Textes libres Risque départ → 3 textes libres');
  console.log('Test 4 : Choix multiples Engagement → choix_multiple + choix_unique');
  console.log('Test 5 : Choix multiples Stress     → choix_multiple + choix_unique');
  console.log('Test 6 : Mixte Texte + Choix        → cohérence texte vs choix');
  console.log('\nRéponses attendues dans la description de chaque enquête.');

  await mongoose.disconnect();
}

seed().catch(e => { console.error(e); process.exit(1); });
