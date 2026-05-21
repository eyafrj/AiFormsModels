"""
Enrichissement du dataset RH avec les cas problématiques :
- Phrases conditionnelles
- Phrases longues complexes  
- Phrases positives ambiguës
- Expressions familières françaises
"""
import pandas as pd

NOUVELLES_PHRASES = [

    # ── ENGAGEMENT : cas problématiques ──────────────────────────────────────
    # Conditionnels
    ("Je m'investis si le projet m'intéresse, sinon je fais le minimum", "engagement", 0.35),
    ("Mon engagement dépend de la reconnaissance que je reçois", "engagement", 0.42),
    ("Je suis motivé quand les objectifs sont clairs, sinon je décroche", "engagement", 0.40),
    ("Si on me donne des responsabilités, je m'implique à fond", "engagement", 0.55),
    ("Je pourrais être plus engagé si les conditions étaient meilleures", "engagement", 0.38),
    ("Mon implication varie selon les projets et l'équipe", "engagement", 0.48),
    ("Je m'engage pleinement quand je sens que mon travail a du sens", "engagement", 0.60),
    ("Parfois très motivé, parfois moins, ça dépend des semaines", "engagement", 0.50),

    # Positifs ambigus
    ("Ça va, je fais mon travail correctement", "engagement", 0.50),
    ("Je suis à l'aise dans mon poste, pas de problème particulier", "engagement", 0.55),
    ("Ça roule, je gère bien mes missions", "engagement", 0.58),
    ("Nickel, je suis bien dans mon travail", "engagement", 0.62),
    ("Pas de souci, je fais ce qu'on me demande", "engagement", 0.48),
    ("Globalement ça se passe bien, je suis impliqué", "engagement", 0.65),
    ("Je fais mon boulot sérieusement, sans me plaindre", "engagement", 0.55),
    ("C'est correct, je m'investis dans mes tâches", "engagement", 0.58),

    # Phrases longues complexes
    ("Je suis motivé par mes tâches quotidiennes et par le fait de faire correctement mon travail, même si je cherche parfois plus de défis", "engagement", 0.65),
    ("Dans l'ensemble je suis engagé mais il m'arrive de me sentir moins motivé quand les projets manquent d'intérêt", "engagement", 0.52),
    ("J'apprécie mon travail et je m'y investis, bien que certains aspects administratifs me pèsent parfois", "engagement", 0.68),
    ("Je donne le meilleur de moi-même au quotidien même si parfois je me questionne sur l'avenir de mon poste", "engagement", 0.62),
    ("Mon engagement est réel mais je reconnais que la routine s'installe et que j'aurais besoin de nouveaux défis", "engagement", 0.55),

    # Négatifs clairs
    ("Je fais mon travail surtout parce que c'est nécessaire, sans motivation particulière", "engagement", 0.15),
    ("Je me concentre uniquement sur ce qu'on me demande, rien de plus", "engagement", 0.18),
    ("Je respecte mes obligations professionnelles sans m'investir davantage", "engagement", 0.20),
    ("Je fais le strict minimum pour garder mon poste", "engagement", 0.10),
    ("Mon travail ne m'intéresse plus vraiment", "engagement", 0.12),
    ("Je n'ai plus d'enthousiasme pour mes missions", "engagement", 0.10),
    ("Je me traîne au bureau chaque matin", "engagement", 0.08),
    ("Je compte les heures jusqu'à la fin de la journée", "engagement", 0.10),

    # Très positifs
    ("Je suis passionné par ce que je fais et je m'investis à 100%", "engagement", 0.92),
    ("Mon travail est ma passion, je dépasse souvent les attentes", "engagement", 0.90),
    ("Je suis fier de mon travail et je m'y consacre pleinement", "engagement", 0.85),
    ("Je prends des initiatives et je cherche toujours à m'améliorer", "engagement", 0.82),
    ("Je suis très impliqué, je propose des idées et je m'investis au-delà de mes missions", "engagement", 0.88),

    # ── RISQUE DEPART : cas problématiques ───────────────────────────────────
    # Conditionnels (les plus problématiques)
    ("Dans deux ans je me vois progresser soit ici soit dans un autre environnement", "risque_depart", 0.52),
    ("Je reste si les opportunités d'évolution existent, sinon j'envisagerai d'autres options", "risque_depart", 0.55),
    ("Mon attachement dépend des opportunités et de l'évolution future", "risque_depart", 0.50),
    ("Je suis satisfait mais si une meilleure offre se présente je l'étudierai sérieusement", "risque_depart", 0.55),
    ("Je ne cherche pas activement mais je reste ouvert aux opportunités intéressantes", "risque_depart", 0.48),
    ("Je pourrais partir si les conditions de travail ne s'améliorent pas", "risque_depart", 0.60),
    ("Mon avenir ici dépend de l'évolution de l'entreprise et de mes perspectives", "risque_depart", 0.52),
    ("Je suis bien ici pour l'instant mais l'avenir est incertain", "risque_depart", 0.50),
    ("Si on me propose une évolution intéressante je reste, sinon je verrai", "risque_depart", 0.55),
    ("Je ne ferme pas la porte à d'autres opportunités si elles correspondent à mes attentes", "risque_depart", 0.52),
    ("Je reste pour l'instant mais je surveille discrètement le marché", "risque_depart", 0.58),
    ("Mon intention de rester est conditionnelle à l'évolution de ma situation", "risque_depart", 0.55),

    # Phrases longues
    ("Je me vois rester dans cette entreprise si les projets restent intéressants et si mon évolution est possible", "risque_depart", 0.40),
    ("Je suis globalement satisfait de mon poste mais je n'exclus pas de changer d'entreprise dans quelques années", "risque_depart", 0.52),
    ("Pour l'instant je suis bien ici mais je garde un oeil sur le marché sans chercher activement", "risque_depart", 0.48),

    # Loyaux clairs
    ("Je me vois rester ici encore longtemps, je suis bien dans cette entreprise", "risque_depart", 0.08),
    ("Je construis ma carrière ici, je ne pense pas à partir", "risque_depart", 0.07),
    ("Je suis très attaché à cette entreprise et à mon équipe", "risque_depart", 0.08),
    ("Je refuse les offres extérieures, je suis épanoui ici", "risque_depart", 0.06),
    ("Mon avenir est ici, je ne cherche pas ailleurs", "risque_depart", 0.07),

    # Risque élevé clair
    ("Je cherche activement un autre poste depuis plusieurs semaines", "risque_depart", 0.92),
    ("J'ai déjà passé des entretiens dans d'autres entreprises", "risque_depart", 0.90),
    ("Je veux partir le plus tôt possible", "risque_depart", 0.93),
    ("Je ne me projette plus dans cette entreprise", "risque_depart", 0.85),
    ("J'ai mis mon CV à jour et je postule activement", "risque_depart", 0.92),

    # ── SATISFACTION : cas problématiques ────────────────────────────────────
    # Conditionnels et nuancés
    ("Je suis satisfait dans l'ensemble mais il y a des points à améliorer", "satisfaction", 0.55),
    ("Globalement content mais certains aspects me dérangent", "satisfaction", 0.52),
    ("Ma satisfaction est correcte même si le salaire pourrait être meilleur", "satisfaction", 0.50),
    ("Je suis bien dans mon poste mais les perspectives d'évolution manquent", "satisfaction", 0.52),
    ("Satisfait de l'ambiance mais pas des conditions salariales", "satisfaction", 0.48),
    ("Mon travail me plaît mais l'organisation laisse à désirer", "satisfaction", 0.50),
    ("Je suis content de mon équipe mais pas de ma hiérarchie", "satisfaction", 0.48),
    ("Globalement ça va, quelques frustrations mais rien de grave", "satisfaction", 0.55),

    # Positifs ambigus
    ("Ça va, je suis correct dans mon poste", "satisfaction", 0.52),
    ("Pas de gros problèmes, je suis à peu près satisfait", "satisfaction", 0.55),
    ("C'est bien sans être exceptionnel", "satisfaction", 0.55),
    ("Je ne me plains pas, les conditions sont acceptables", "satisfaction", 0.55),
    ("Ça pourrait être mieux mais ça pourrait être pire", "satisfaction", 0.48),

    # Phrases longues
    ("Je suis globalement satisfait de mon poste même si certains aspects administratifs et organisationnels pourraient être améliorés", "satisfaction", 0.58),
    ("Mon niveau de satisfaction est bon dans l'ensemble bien que je ressente parfois un manque de reconnaissance", "satisfaction", 0.52),
    ("Je suis épanoui dans mon travail même si la charge est parfois lourde et le salaire insuffisant", "satisfaction", 0.55),

    # Très insatisfait
    ("Je suis très insatisfait de mes conditions de travail et de ma rémunération", "satisfaction", 0.08),
    ("Je regrette d'avoir rejoint cette entreprise", "satisfaction", 0.08),
    ("Je suis frustré et déçu par mon poste", "satisfaction", 0.10),
    ("Les conditions sont mauvaises et le management est défaillant", "satisfaction", 0.08),
    ("Je ne recommanderais pas cette entreprise à quelqu'un", "satisfaction", 0.10),

    # Très satisfait
    ("Je suis très heureux dans mon poste, tout me convient", "satisfaction", 0.90),
    ("Je suis épanoui et je recommande cette entreprise", "satisfaction", 0.88),
    ("Excellentes conditions, super ambiance, je suis ravi", "satisfaction", 0.92),
    ("Je suis pleinement satisfait de tous les aspects de mon travail", "satisfaction", 0.88),

    # ── FIT ORGANISATION : cas problématiques ────────────────────────────────
    # Conditionnels et nuancés
    ("Je partage certaines valeurs de l'entreprise mais pas toutes", "fit_organisation", 0.50),
    ("Je me reconnais partiellement dans la culture d'entreprise", "fit_organisation", 0.48),
    ("L'alignement est partiel, certaines choses me correspondent bien", "fit_organisation", 0.52),
    ("Je m'identifie à certains aspects de l'organisation mais pas à d'autres", "fit_organisation", 0.50),
    ("La culture me convient globalement même si certaines pratiques me dérangent", "fit_organisation", 0.55),
    ("Je me sens bien ici mais pas totalement à ma place", "fit_organisation", 0.48),
    ("Les valeurs correspondent à peu près à ce que je recherche", "fit_organisation", 0.52),
    ("Je m'intègre bien dans l'équipe même si la culture globale est différente de mes valeurs", "fit_organisation", 0.50),

    # Positifs ambigus
    ("Ça va, je m'entends bien avec mes collègues", "fit_organisation", 0.60),
    ("Je suis bien intégré dans l'équipe", "fit_organisation", 0.72),
    ("L'ambiance est bonne, je me sens à ma place", "fit_organisation", 0.75),
    ("Je m'adapte bien à la culture de l'entreprise", "fit_organisation", 0.68),

    # Phrases longues
    ("Je me reconnais globalement dans les valeurs de l'entreprise même si certaines décisions stratégiques me questionnent", "fit_organisation", 0.55),
    ("Mon alignement avec l'organisation est bon dans l'ensemble bien que je ne partage pas toutes les pratiques managériales", "fit_organisation", 0.52),

    # Mauvais fit clair
    ("Je ne me reconnais pas du tout dans la culture de cette entreprise", "fit_organisation", 0.08),
    ("Les valeurs de l'entreprise sont opposées aux miennes", "fit_organisation", 0.07),
    ("Je me sens étranger dans cette organisation", "fit_organisation", 0.08),
    ("Je ne comprends pas les décisions prises et je ne les partage pas", "fit_organisation", 0.10),
    ("Cette culture d'entreprise ne me correspond pas du tout", "fit_organisation", 0.08),

    # Excellent fit
    ("Je me reconnais parfaitement dans les valeurs et la culture de l'entreprise", "fit_organisation", 0.92),
    ("Je suis parfaitement aligné avec la mission et les valeurs de l'organisation", "fit_organisation", 0.90),
    ("Je me sens chez moi dans cette entreprise, les valeurs sont les miennes", "fit_organisation", 0.90),
    ("Je suis fier de représenter cette organisation et je crois en sa mission", "fit_organisation", 0.88),

    # ── STRESS : cas supplémentaires ─────────────────────────────────────────
    # Conditionnels
    ("Mon stress dépend des périodes, parfois élevé parfois gérable", "stress", 0.50),
    ("Je gère bien en général mais certaines semaines sont très chargées", "stress", 0.45),
    ("Le stress est présent mais je sais le gérer la plupart du temps", "stress", 0.48),
    ("Parfois débordé mais globalement je m'en sors", "stress", 0.52),

    # Positifs ambigus
    ("Ça va, je gère mon stress correctement", "stress", 0.20),
    ("Pas de stress particulier, tout se passe bien", "stress", 0.10),
    ("Je suis serein, aucune pression excessive", "stress", 0.08),
    ("Tranquille, je déconnecte facilement", "stress", 0.10),
    ("Nickel côté stress, je suis bien", "stress", 0.08),

    # Phrases longues
    ("Je suis parfois stressé par les délais mais globalement je gère bien ma charge de travail", "stress", 0.45),
    ("Mon niveau de stress est modéré, je ressens de la pression certains jours mais rien d'insurmontable", "stress", 0.50),
    ("Je gère bien le stress au quotidien même si certaines périodes de rush sont difficiles", "stress", 0.42),
]

def main():
    df_original = pd.read_csv('dataset_camembert_rh.csv')
    print(f"Dataset original : {len(df_original)} phrases")
    print(df_original['dimension'].value_counts())

    df_new = pd.DataFrame(NOUVELLES_PHRASES, columns=['phrase', 'dimension', 'score'])
    print(f"\nNouvelles phrases : {len(df_new)}")
    print(df_new['dimension'].value_counts())

    df_final = pd.concat([df_original, df_new], ignore_index=True)
    df_final = df_final.drop_duplicates(subset=['phrase'])
    df_final.to_csv('dataset_camembert_rh.csv', index=False)

    print(f"\nDataset enrichi : {len(df_final)} phrases")
    print(df_final['dimension'].value_counts())
    print("\n✅ Dataset sauvegardé !")

if __name__ == '__main__':
    main()
