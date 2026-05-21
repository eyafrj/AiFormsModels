import csv
import random

random.seed(42)

templates = {
    'engagement': {
        'high': [
            "Je suis très impliqué dans mon travail",
            "Je me sens valorisé et reconnu",
            "Je suis passionné par mes missions",
            "Je donne le meilleur de moi-même",
            "Je suis fier de travailler ici",
            "Mon travail a du sens pour moi",
            "Je suis enthousiaste chaque matin",
            "Je contribue activement à l'équipe",
            "Je suis pleinement investi dans mon rôle",
            "Je me sens utile et motivé",
        ],
        'low': [
            "Je n'ai aucune motivation au travail",
            "Mon travail est ennuyeux et sans intérêt",
            "Je fais le minimum syndical",
            "Je me sens déconnecté de mes missions",
            "Je n'ai plus envie de faire des efforts",
            "Je pense souvent à faire autre chose",
            "Je me sens ignoré par mon équipe",
            "Je ne vois pas l'intérêt de mon poste",
            "Je suis complètement démotivé",
            "Je ne m'investis plus dans mon travail",
        ],
        'medium': [
            "Je suis assez engagé dans mon travail",
            "Je me sens moyennement motivé",
            "Mon engagement varie selon les jours",
            "Je suis impliqué mais parfois démotivé",
            "Malgré tout je reste motivé",
        ]
    },
    'satisfaction': {
        'high': [
            "Je suis très satisfait de mon poste",
            "Les conditions de travail sont excellentes",
            "L'ambiance dans l'équipe est agréable",
            "Mon poste correspond à mes attentes",
            "Je me sens bien dans cette entreprise",
            "Je recommanderais cette entreprise",
            "Mon environnement de travail est confortable",
            "Je suis content de mon équilibre vie pro perso",
            "Les avantages proposés sont très bons",
            "Je suis épanoui dans mon travail",
        ],
        'low': [
            "Mon salaire ne correspond pas à mes efforts",
            "Je suis mécontent de la façon dont je suis traité",
            "Je suis frustré par le manque de reconnaissance",
            "Je regrette d'avoir rejoint cette entreprise",
            "Je suis insatisfait de mes conditions de travail",
            "Le management est injuste et partial",
            "Je suis déçu par les promesses non tenues",
            "Les outils mis à disposition sont insuffisants",
            "Je ne me sens pas valorisé à ma juste valeur",
            "Je suis très mécontent de mon évolution",
        ],
        'medium': [
            "Je suis satisfait dans l'ensemble",
            "C'est correct comme poste sans plus",
            "Je suis satisfait mais il y a des points à améliorer",
            "L'ambiance est bonne mais le salaire insuffisant",
            "Je suis globalement content mais pas totalement",
        ]
    },
    'stress': {
        'high': [
            "Je suis débordé et épuisé par la charge de travail",
            "Je n'arrive plus à déconnecter le soir",
            "Je me sens sous pression constante",
            "Je suis au bord du burn-out",
            "Je fais des heures supplémentaires tous les jours",
            "Je rentre chez moi épuisé chaque soir",
            "Les délais sont impossibles à respecter",
            "Je suis épuisé mentalement et physiquement",
            "Je n'ai pas le temps de souffler",
            "Je me sens constamment sous pression",
        ],
        'low': [
            "Je gère bien mon stress au quotidien",
            "Mon niveau de stress est tout à fait gérable",
            "Je me sens serein et détendu au travail",
            "Je prends du recul facilement",
            "Ma charge de travail est raisonnable",
            "Je me sens équilibré et reposé",
            "Le rythme de travail est supportable",
            "J'arrive à équilibrer travail et vie personnelle",
            "Je gère facilement les situations difficiles",
            "Je me sens bien et détendu",
        ],
        'medium': [
            "Je suis un peu fatigué mais ça va",
            "Je suis stressé mais j'aime mon travail",
            "Je suis épuisé mais je tiens le coup",
            "Le stress est présent mais gérable",
            "Parfois stressé mais globalement bien",
        ]
    },
    'fit_organisation': {
        'high': [
            "Les valeurs de l'entreprise correspondent aux miennes",
            "Je me sens parfaitement intégré dans l'équipe",
            "Je suis aligné avec les objectifs de l'organisation",
            "Je me sens à ma place dans cette entreprise",
            "Je crois en la mission de l'entreprise",
            "Je suis fier de représenter cette organisation",
            "Mes valeurs correspondent à celles de l'entreprise",
            "Je suis convaincu par la stratégie de l'entreprise",
            "L'entreprise correspond à ce que je recherche",
            "Je me sens en harmonie avec mon environnement",
        ],
        'low': [
            "Je ne me reconnais pas dans la culture d'entreprise",
            "Je ne partage pas la vision de l'entreprise",
            "La culture d'entreprise ne me convient pas",
            "Je me sens étranger dans cette organisation",
            "Je ne comprends pas les décisions prises",
            "Je ne partage pas les priorités de l'entreprise",
            "Je me sens mal à l'aise dans cette culture",
            "La direction de l'entreprise ne m'inspire pas",
            "Je ne me projette pas dans cette organisation",
            "Je ne vois pas où cette entreprise va",
        ],
        'medium': [
            "Je me reconnais globalement dans l'entreprise",
            "Les valeurs correspondent à peu près",
            "Je me sens bien mais pas totalement à ma place",
            "Je partage certaines valeurs mais pas toutes",
            "Je m'identifie partiellement à l'entreprise",
        ]
    },
    'risque_depart': {
        'high': [
            "Je pense souvent à quitter cette entreprise",
            "J'ai été contacté par d'autres employeurs",
            "Je mets à jour mon CV régulièrement",
            "Je pense à démissionner dans les prochains mois",
            "Je cherche activement un autre poste",
            "Je n'ai aucune raison de rester ici",
            "Je pense que je vais bientôt partir",
            "Je n'ai plus de raison de rester",
            "Je serais prêt à partir pour une meilleure offre",
            "Je ne me projette plus dans ce poste",
        ],
        'low': [
            "Je me vois rester ici encore longtemps",
            "Je ne cherche pas d'autre emploi",
            "Je suis fidèle à cette entreprise",
            "Je ne me vois pas partir de sitôt",
            "Je suis loyal envers mon employeur",
            "Je suis attaché à cette entreprise",
            "Je refuse les offres d'autres entreprises",
            "Je construis mon avenir dans cette entreprise",
            "Je veux évoluer dans cette entreprise",
            "Je suis engagé sur le long terme",
        ],
        'medium': [
            "Je ne sais pas si je vais rester ou partir",
            "Je pense parfois à partir mais je reste",
            "Je cherche un peu mais sans conviction",
            "Je serais ouvert à une bonne opportunité",
            "Je suis partagé entre rester et partir",
        ]
    },
    'management': {
        'high': [
            "Mon manager m'écoute et me soutient",
            "Je reçois un feedback régulier et constructif",
            "Mon responsable reconnaît mes efforts",
            "Mon manager est juste et équitable",
            "Je me sens soutenu par ma hiérarchie",
            "Mon responsable m'aide à progresser",
            "Mon manager communique clairement les objectifs",
            "Je suis bien encadré et guidé",
            "Mon responsable valorise le travail d'équipe",
            "Mon manager est un vrai leader inspirant",
        ],
        'low': [
            "Mon manager ne tient jamais compte de mon avis",
            "Mon manager est absent et peu disponible",
            "Je ne reçois jamais de retour sur mon travail",
            "Mon responsable fait du favoritisme",
            "Mon manager crée une ambiance toxique",
            "Je ne fais pas confiance à mon manager",
            "Mon responsable change d'avis constamment",
            "Mon manager ne respecte pas ses engagements",
            "Je subis une pression injuste de mon manager",
            "Mon responsable ne sait pas gérer son équipe",
        ],
        'medium': [
            "Mon manager est correct mais pas exceptionnel",
            "Mon manager est bien mais peut mieux faire",
            "Mon responsable est parfois bien parfois non",
            "Le management est acceptable",
            "Mon manager fait son travail sans plus",
        ]
    }
}

score_ranges = {
    'high':   (75, 95),
    'low':    (5, 25),
    'medium': (40, 65)
}

modifiers_high = [
    "vraiment", "très", "extrêmement", "totalement",
    "absolument", "complètement", "profondément"
]
modifiers_low = [
    "pas du tout", "vraiment pas", "absolument pas",
    "jamais", "plus du tout"
]
prefixes = [
    "Honnêtement", "Franchement", "En toute sincérité",
    "Je dois dire que", "Je pense que", "Je trouve que",
    "Personnellement", "Pour moi"
]

data = []

for dimension, categories in templates.items():
    for level, phrases in categories.items():
        score_min, score_max = score_ranges[level]

        # Phrases originales
        for phrase in phrases:
            score = random.randint(score_min, score_max)
            data.append([phrase, dimension, score])

        # Phrases avec modificateurs
        for phrase in phrases:
            if level == 'high':
                mod = random.choice(modifiers_high)
                words = phrase.split()
                if len(words) > 3:
                    insert_pos = random.randint(2, min(4, len(words)-1))
                    words.insert(insert_pos, mod)
                    new_phrase = ' '.join(words)
                    score = random.randint(score_min + 5, min(score_max + 5, 100))
                    data.append([new_phrase, dimension, score])

            elif level == 'low':
                score = random.randint(score_min, score_max)
                data.append([phrase + " du tout", dimension, max(5, score - 5)])

        # Phrases avec préfixes
        for phrase in phrases[:5]:
            prefix = random.choice(prefixes)
            new_phrase = prefix + ", " + phrase.lower()
            score = random.randint(score_min, score_max)
            data.append([new_phrase, dimension, score])

        # Phrases combinées (niveau medium)
        if level == 'medium':
            for phrase in phrases:
                score = random.randint(score_min, score_max)
                data.append([phrase, dimension, score])

# Mélanger les données
random.shuffle(data)

# Compléter jusqu'à 1000 lignes par duplication avec variations
while len(data) < 1000:
    row = random.choice(data)
    phrase, dimension, score = row
    # Ajouter une légère variation
    variations = [
        phrase + ".",
        phrase + " vraiment.",
        "En fait, " + phrase.lower(),
        phrase + " c'est mon ressenti.",
        "Je pense que " + phrase.lower(),
        "Honnêtement " + phrase.lower(),
        phrase + " depuis quelque temps.",
        "Je dois dire que " + phrase.lower(),
        phrase + " en ce moment.",
        "Franchement " + phrase.lower(),
    ]
    new_phrase = random.choice(variations)
    new_score = max(5, min(95, score + random.randint(-5, 5)))
    data.append([new_phrase, dimension, new_score])

# Limiter à 1000 lignes
data = data[:1000]

# Sauvegarder
with open('dataset_camembert_rh.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['phrase', 'dimension', 'score'])
    writer.writerows(data)

print(f"✅ Dataset généré : {len(data)} phrases")

# Stats par dimension
from collections import Counter
dims = Counter([row[1] for row in data])
for dim, count in sorted(dims.items()):
    print(f"  {dim:20s} → {count} phrases")
