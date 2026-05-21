"""
enrich_dataset.py
Ajoute des phrases moyennes (score 35-65) variées au dataset CamemBERT
pour améliorer la distinction bas/moyen/haut
"""
import pandas as pd

NOUVELLES_PHRASES = [
    # ── REPONSES COURTES INFORMELLES STRESS (type enquete) ────────
    # Bas stress (5-20)
    ("Très faible, gratifiant", "stress", 8),
    ("Excellent, bien dormi", "stress", 7),
    ("Oui, déconnecte bien", "stress", 8),
    ("Très bien, serein", "stress", 6),
    ("Faible, je gère", "stress", 12),
    ("Bien, pas de pression", "stress", 10),
    ("Reposé, équilibré", "stress", 8),
    ("Calme, aucun problème", "stress", 9),
    ("Très peu stressé", "stress", 10),
    ("Détendu, ça va bien", "stress", 7),
    ("Pas du tout stressé", "stress", 6),
    ("Serein, bien dans ma tête", "stress", 8),
    ("Légère fatigue, rien de grave", "stress", 15),
    ("Peu stressé, je m'en sors", "stress", 14),
    ("Bien dormi, reposé", "stress", 7),
    # Moyen stress (40-60)
    ("Modéré, gérable", "stress", 50),
    ("Fatigué, insomnie parfois", "stress", 55),
    ("Partiellement, emails le soir", "stress", 58),
    ("Moyen, certains jours difficiles", "stress", 52),
    ("Correct, parfois tendu", "stress", 48),
    ("Variable, selon les semaines", "stress", 50),
    ("Acceptable, je tiens", "stress", 45),
    ("Parfois stressé, pas toujours", "stress", 47),
    ("Charge correcte, quelques pics", "stress", 53),
    ("Pression présente mais supportable", "stress", 55),
    ("Fatigue normale, ça va", "stress", 48),
    ("Quelques tensions mais gérable", "stress", 52),
    # Haut stress (75-95)
    ("Très élevé, épuisé", "stress", 90),
    ("Burn-out proche", "stress", 92),
    ("Débordé, plus le temps", "stress", 88),
    ("Insupportable, à bout", "stress", 93),
    ("Épuisé, ne dors plus", "stress", 91),
    ("Trop de pression, je craque", "stress", 89),
    ("Surchargé, impossible", "stress", 87),
    ("Critique, besoin d'aide", "stress", 92),
    ("Très stressé, épuisé", "stress", 88),
    ("Non, jamais déconnecté", "stress", 85),
    ("Toujours sous pression", "stress", 87),
    ("Charge ingérable", "stress", 90),

    # ── REPONSES COURTES INFORMELLES ENGAGEMENT (type enquete) ────
    ("Très motivé, passionné", "engagement", 88),
    ("Peu motivé, ennui", "engagement", 15),
    ("Moyen, je fais mon travail", "engagement", 50),
    ("Excellent, j'adore", "engagement", 92),
    ("Démotivé, sans intérêt", "engagement", 10),
    ("Correct, sans plus", "engagement", 48),
    ("Très engagé", "engagement", 85),
    ("Pas du tout motivé", "engagement", 8),
    ("Variable, selon les jours", "engagement", 50),
    ("Passionné, investi", "engagement", 90),
    ("Faible, je m'ennuie", "engagement", 12),
    ("Bien, impliqué", "engagement", 75),

    # ── REPONSES COURTES INFORMELLES SATISFACTION (type enquete) ──
    ("Très satisfait", "satisfaction", 88),
    ("Insatisfait, déçu", "satisfaction", 12),
    ("Correct, acceptable", "satisfaction", 50),
    ("Excellent, épanoui", "satisfaction", 92),
    ("Mauvais, frustrant", "satisfaction", 10),
    ("Bien, quelques réserves", "satisfaction", 65),
    ("Moyen, peut mieux faire", "satisfaction", 48),
    ("Très bien, content", "satisfaction", 85),
    ("Décevant, mal payé", "satisfaction", 15),
    ("Satisfaisant globalement", "satisfaction", 70),

    # ── REPONSES COURTES INFORMELLES RISQUE DEPART (type enquete) ─
    ("Oui, je cherche", "risque_depart", 88),
    ("Non, je reste", "risque_depart", 8),
    ("Peut-être, ouvert", "risque_depart", 52),
    ("Activement en recherche", "risque_depart", 90),
    ("Loyal, pas question", "risque_depart", 6),
    ("Incertain, à voir", "risque_depart", 50),
    ("Prêt à partir", "risque_depart", 85),
    ("Attaché, je reste", "risque_depart", 10),
    ("Ouvert aux offres", "risque_depart", 55),
    ("CV à jour, je cherche", "risque_depart", 88),

    # ── REPONSES COURTES INFORMELLES FIT ORGANISATION (type enquete)
    ("Très aligné, je me reconnais", "fit_organisation", 88),
    ("Pas du tout, culture étrangère", "fit_organisation", 8),
    ("Partiellement, quelques valeurs", "fit_organisation", 50),
    ("Parfait, je me sens chez moi", "fit_organisation", 92),
    ("Mal à l'aise, pas ma place", "fit_organisation", 10),
    ("Correct, globalement ok", "fit_organisation", 60),
    ("Bien intégré", "fit_organisation", 80),
    ("Étranger, pas ma culture", "fit_organisation", 12),
    ("Moyen, quelques divergences", "fit_organisation", 48),
    ("Très bien, valeurs communes", "fit_organisation", 85),

    # ── STRESS MOYEN (score 40-60) ────────────────────────────────
    ("Mon stress est modéré, je gère globalement bien", "stress", 50),
    ("Je ressens un stress modéré mais acceptable", "stress", 48),
    ("Le stress est présent, ni trop ni trop peu", "stress", 52),
    ("Je suis assez stressé par moments mais ça reste gérable", "stress", 55),
    ("Mon niveau de stress est moyen, parfois difficile", "stress", 45),
    ("Je gère mon stress, c'est parfois difficile mais ça va", "stress", 50),
    ("Je suis stressé de temps en temps mais pas excessivement", "stress", 47),
    ("Ma charge est parfois lourde mais je m'en sors", "stress", 53),
    ("Le stress est présent au quotidien mais gérable", "stress", 55),
    ("Je ressens de la pression mais je la gère correctement", "stress", 48),
    ("Mon stress varie selon les périodes, en moyenne c'est correct", "stress", 50),
    ("Je suis parfois débordé mais globalement je tiens", "stress", 58),
    ("La pression est réelle mais pas insurmontable", "stress", 52),
    ("Je me sens stressé certains jours mais pas tous", "stress", 45),
    ("Mon niveau de stress est acceptable, pas idéal", "stress", 50),

    # ── STRESS BAS (score 5-20) ────────────────────────────────────
    ("Je suis totalement serein, aucun stress au travail", "stress", 5),
    ("Je me sens détendu et reposé, pas de pression excessive", "stress", 8),
    ("Je gère parfaitement mon stress, je suis épanoui", "stress", 7),
    ("Aucun stress, je suis bien dans mon travail", "stress", 6),
    ("Je déconnecte facilement, je suis serein et équilibré", "stress", 10),
    ("Ma charge est très raisonnable, je ne suis pas stressé", "stress", 12),
    ("Je suis calme et serein au travail, pas de pression", "stress", 8),
    ("Mon stress est quasi inexistant, je me sens bien", "stress", 9),

    # ── STRESS ÉLEVÉ (score 80-98) ─────────────────────────────────
    ("Je suis très stressé et épuisé, je n'en peux plus", "stress", 92),
    ("Je suis au bord du burn-out, complètement débordé", "stress", 95),
    ("Je suis épuisé mentalement, le stress est insupportable", "stress", 90),
    ("Je n'arrive plus à gérer la pression, je suis à bout", "stress", 88),
    ("Mon stress est critique, je suis épuisé chaque jour", "stress", 93),
    ("Je suis constamment sous pression, je suis épuisé", "stress", 87),
    ("Je n'arrive plus à déconnecter, je suis épuisé et stressé", "stress", 91),
    ("La charge est ingérable, je suis complètement débordé", "stress", 89),

    # ── ENGAGEMENT MOYEN (score 40-60) ────────────────────────────
    ("Mon engagement est correct, ni très motivé ni démotivé", "engagement", 50),
    ("Je suis assez engagé mais pas passionné", "engagement", 52),
    ("Mon implication est moyenne, je fais mon travail", "engagement", 48),
    ("Je suis modérément motivé, certains jours mieux que d'autres", "engagement", 45),
    ("Mon engagement varie, parfois motivé parfois non", "engagement", 50),
    ("Je fais correctement mon travail sans plus", "engagement", 47),
    ("Je suis impliqué mais pas totalement investi", "engagement", 55),
    ("Ma motivation est correcte mais pas exceptionnelle", "engagement", 50),
    ("Je travaille bien mais sans passion particulière", "engagement", 48),
    ("Mon niveau d'engagement est moyen, acceptable", "engagement", 52),
    ("Je suis parfois motivé parfois moins, c'est variable", "engagement", 45),
    ("Je contribue correctement sans aller au-delà", "engagement", 50),
    ("Mon enthousiasme est modéré, je fais ce qu'on me demande", "engagement", 47),
    ("Je suis engagé à un niveau raisonnable", "engagement", 53),
    ("Ma motivation est présente mais pas débordante", "engagement", 50),

    # ── RISQUE DÉPART MOYEN (score 40-60) ─────────────────────────
    ("Je suis bien ici mais ouvert aux opportunités", "risque_depart", 50),
    ("Je ne cherche pas activement mais je reste ouvert", "risque_depart", 48),
    ("Je suis partagé entre rester et explorer d'autres options", "risque_depart", 52),
    ("Je pourrais partir si une bonne offre se présentait", "risque_depart", 55),
    ("Mon attachement est modéré, ni très loyal ni prêt à partir", "risque_depart", 50),
    ("Je reste pour l'instant mais sans certitude à long terme", "risque_depart", 47),
    ("Je ne cherche pas mais je ne ferme pas la porte", "risque_depart", 53),
    ("Mon intention de rester est modérée", "risque_depart", 50),
    ("Je suis satisfait pour l'instant mais l'avenir est incertain", "risque_depart", 48),
    ("Je pourrais envisager de partir dans quelques années", "risque_depart", 55),

    # ── SATISFACTION MOYENNE (score 40-60) ────────────────────────
    ("Ma satisfaction est correcte, ni très bien ni très mal", "satisfaction", 50),
    ("Je suis globalement satisfait avec quelques réserves", "satisfaction", 55),
    ("Ma satisfaction est moyenne, certains aspects sont bons", "satisfaction", 48),
    ("Je suis assez satisfait mais il y a des points à améliorer", "satisfaction", 52),
    ("Mon niveau de satisfaction est acceptable", "satisfaction", 50),
    ("Je suis modérément satisfait de mes conditions", "satisfaction", 47),
    ("La satisfaction est présente mais pas totale", "satisfaction", 53),
    ("Je suis content dans l'ensemble malgré quelques points négatifs", "satisfaction", 55),

    # ── FIT ORGANISATION MOYEN (score 40-60) ──────────────────────
    ("Je me reconnais partiellement dans les valeurs de l'entreprise", "fit_organisation", 50),
    ("Mon alignement avec l'entreprise est modéré", "fit_organisation", 48),
    ("Je partage certaines valeurs mais pas toutes", "fit_organisation", 52),
    ("Mon fit avec l'organisation est correct sans être parfait", "fit_organisation", 50),
    ("Je m'identifie moyennement à la culture d'entreprise", "fit_organisation", 47),
    ("L'alignement est partiel, certaines choses me correspondent", "fit_organisation", 53),
    ("Je me reconnais globalement mais pas totalement", "fit_organisation", 50),
    ("Mon adhésion aux valeurs est modérée", "fit_organisation", 48),
]

df_original = pd.read_csv('dataset_camembert_rh.csv')
print(f"Dataset original : {len(df_original)} phrases")

df_new = pd.DataFrame(NOUVELLES_PHRASES, columns=['phrase', 'dimension', 'score'])
df_enrichi = pd.concat([df_original, df_new], ignore_index=True)
df_enrichi = df_enrichi.drop_duplicates(subset=['phrase'])

df_enrichi.to_csv('dataset_camembert_rh.csv', index=False)
print(f"Dataset enrichi : {len(df_enrichi)} phrases (+{len(df_enrichi)-len(df_original)})")
print("\nDistribution scores stress après enrichissement:")
stress = df_enrichi[df_enrichi['dimension']=='stress']
print(f"  Bas (0-30)   : {len(stress[stress['score']<=30])}")
print(f"  Moyen (31-69): {len(stress[(stress['score']>30) & (stress['score']<70)])}")
print(f"  Haut (70-100): {len(stress[stress['score']>=70])}")
