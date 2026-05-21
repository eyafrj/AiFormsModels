"""
rebuild_dataset.py
Recrée un dataset CamemBERT RH de qualité avec phrases variées et réalistes
Focus : risque_depart et stress avec vocabulaire naturel d'enquête
"""
import pandas as pd
import random
random.seed(42)

PHRASES = [
    # ══════════════════════════════════════════════════════════════
    # RISQUE_DEPART — BAS (loyal, score 5-25)
    # ══════════════════════════════════════════════════════════════
    ("Je me vois évoluer ici, obtenir une promotion", "risque_depart", 10),
    ("Je resterais pour l'ambiance et les opportunités d'évolution", "risque_depart", 10),
    ("Très attaché, je me sens bien ici", "risque_depart", 8),
    ("Je me vois évoluer au sein de cette entreprise, idéalement avec plus de responsabilités", "risque_depart", 8),
    ("Je resterais pour l'ambiance, la confiance de mon manager et les perspectives d'évolution", "risque_depart", 10),
    ("Très attaché, je me sens bien intégré, j'ai de bonnes relations avec mes collègues et je crois au projet", "risque_depart", 8),
    ("Je partirais uniquement si je n'ai plus aucune opportunité de progresser", "risque_depart", 12),
    ("Je crois au projet de l'entreprise et je veux y contribuer sur le long terme", "risque_depart", 9),
    ("Je suis très attaché à cette entreprise", "risque_depart", 8),
    ("Je me sens bien ici, je ne pense pas à partir", "risque_depart", 9),
    ("Je veux construire ma carrière ici sur le long terme", "risque_depart", 7),
    ("Je suis loyal, cette entreprise m'a beaucoup apporté", "risque_depart", 8),
    ("Je ne cherche pas du tout à partir, je suis épanoui ici", "risque_depart", 6),
    ("Je me projette ici pour les 5 prochaines années", "risque_depart", 8),
    ("L'ambiance et les collègues me font rester", "risque_depart", 10),
    ("Je suis attaché à l'équipe et aux projets en cours", "risque_depart", 9),
    ("Je veux évoluer en interne, pas chercher ailleurs", "risque_depart", 8),
    ("Je refuse les offres extérieures, je suis bien ici", "risque_depart", 7),
    ("Mon avenir est ici, je ne cherche pas ailleurs", "risque_depart", 8),
    ("Je suis fidèle à cette entreprise, elle me correspond", "risque_depart", 9),
    ("Je ne pense pas à quitter, je suis satisfait", "risque_depart", 10),
    ("Je reste, les conditions sont bonnes et l'équipe est super", "risque_depart", 8),
    ("Je me vois rester encore longtemps ici", "risque_depart", 9),
    ("Non, je ne cherche pas d'autre emploi", "risque_depart", 8),
    ("Je suis engagé sur le long terme dans cette entreprise", "risque_depart", 7),
    ("Très attaché, l'entreprise correspond à mes valeurs", "risque_depart", 8),
    ("Je reste pour les opportunités d'évolution interne", "risque_depart", 10),
    ("Je construis mon avenir ici, pas question de partir", "risque_depart", 7),
    ("Attaché, je me sens valorisé et reconnu", "risque_depart", 9),
    ("Je suis loyal, je ne mets pas mon CV à jour", "risque_depart", 8),

    # ══════════════════════════════════════════════════════════════
    # RISQUE_DEPART — MOYEN (hésitant, score 40-60)
    # ══════════════════════════════════════════════════════════════
    ("Je ne sais pas encore, tout dépend des opportunités qui se présenteront, ici ou ailleurs", "risque_depart", 52),
    ("Je resterais si ma situation évolue, mais je commence à regarder ce qui se fait ailleurs", "risque_depart", 55),
    ("Modéré, j'apprécie certains aspects mais je ne me sens pas totalement épanoui ni vraiment ancré ici", "risque_depart", 52),
    ("Je ne sais pas encore, peut-être rester ou explorer", "risque_depart", 50),
    ("Un meilleur salaire me ferait partir, sinon je reste", "risque_depart", 52),
    ("Modérément attaché, ça dépend des opportunités", "risque_depart", 50),
    ("Je suis partagé, je reste pour l'instant mais l'avenir est incertain", "risque_depart", 48),
    ("Je pourrais partir si une très bonne offre se présentait", "risque_depart", 55),
    ("Je ne cherche pas activement mais je reste ouvert", "risque_depart", 48),
    ("Mon attachement est modéré, ni très loyal ni prêt à partir", "risque_depart", 50),
    ("Je suis bien ici mais ouvert aux opportunités extérieures", "risque_depart", 52),
    ("Je pense parfois à partir mais rien de concret", "risque_depart", 45),
    ("Je reste pour l'instant, mais je surveille le marché", "risque_depart", 55),
    ("Incertain, à voir selon l'évolution de l'entreprise", "risque_depart", 50),
    ("Je pourrais envisager de partir dans quelques années", "risque_depart", 53),
    ("Je ne ferme pas la porte à d'autres opportunités", "risque_depart", 52),
    ("Mon intention de rester est modérée, ça dépend", "risque_depart", 48),
    ("Je suis satisfait pour l'instant mais sans certitude à long terme", "risque_depart", 50),

    # ══════════════════════════════════════════════════════════════
    # RISQUE_DEPART — ÉLEVÉ (veut partir, score 75-95)
    # ══════════════════════════════════════════════════════════════
    ("Honnêtement, probablement dans une autre entreprise qui correspond mieux à mes ambitions", "risque_depart", 85),
    ("Je pense sérieusement à partir, le manque de reconnaissance et les promesses non tenues sont difficiles", "risque_depart", 88),
    ("Faible, je fais mon travail mais je ne me sens plus du tout impliqué ni valorisé dans cette entreprise", "risque_depart", 82),
    ("Je cherche activement un autre poste", "risque_depart", 90),
    ("Je pense souvent à quitter cette entreprise", "risque_depart", 85),
    ("J'ai mis mon CV à jour et je postule ailleurs", "risque_depart", 92),
    ("Je pense à démissionner dans les prochains mois", "risque_depart", 88),
    ("Je n'ai plus de raison de rester ici", "risque_depart", 87),
    ("Je suis prêt à partir pour une meilleure offre", "risque_depart", 82),
    ("J'ai été contacté par d'autres employeurs et je suis intéressé", "risque_depart", 88),
    ("Je ne me projette plus dans ce poste ni cette entreprise", "risque_depart", 85),
    ("Je veux partir, l'entreprise ne me correspond plus", "risque_depart", 90),
    ("Je cherche ailleurs, je suis démotivé ici", "risque_depart", 87),
    ("Je pars dès que je trouve mieux", "risque_depart", 92),
    ("Je n'ai aucune raison de rester, je cherche activement", "risque_depart", 90),
    ("Je veux quitter cette entreprise le plus tôt possible", "risque_depart", 93),
    ("Je postule à d'autres offres régulièrement", "risque_depart", 88),
    ("Je suis en train de négocier une offre ailleurs", "risque_depart", 92),

    # ══════════════════════════════════════════════════════════════
    # STRESS — BAS (serein, score 5-25)
    # ══════════════════════════════════════════════════════════════
    ("Très faible, gratifiant", "stress", 8),
    ("Excellent, bien dormi", "stress", 7),
    ("Oui, déconnecte bien", "stress", 8),
    ("Très bien, serein", "stress", 6),
    ("Faible, je gère bien", "stress", 12),
    ("Bien, pas de pression", "stress", 10),
    ("Reposé, équilibré", "stress", 8),
    ("Calme, aucun problème", "stress", 9),
    ("Très peu stressé", "stress", 10),
    ("Détendu, ça va bien", "stress", 7),
    ("Pas du tout stressé", "stress", 6),
    ("Serein, bien dans ma tête", "stress", 8),
    ("Je gère bien mon stress au quotidien", "stress", 12),
    ("Mon niveau de stress est très faible", "stress", 8),
    ("Je me sens serein et détendu au travail", "stress", 7),
    ("Je déconnecte facilement le soir", "stress", 9),
    ("Ma charge de travail est raisonnable", "stress", 10),
    ("Je suis calme et épanoui au travail", "stress", 8),
    ("Aucun stress, je suis bien dans mon travail", "stress", 6),
    ("Je prends du recul facilement", "stress", 10),
    ("J'arrive à équilibrer travail et vie personnelle", "stress", 9),
    ("Le rythme est supportable, je ne suis pas stressé", "stress", 11),
    ("Je me sens bien reposé et sans pression", "stress", 8),
    ("Peu stressé, je m'en sors facilement", "stress", 12),
    ("Bien dormi, reposé, aucune anxiété", "stress", 7),

    # ══════════════════════════════════════════════════════════════
    # STRESS — MOYEN (gérable, score 40-60)
    # ══════════════════════════════════════════════════════════════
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
    ("Je suis stressé mais j'aime mon travail", "stress", 48),
    ("Mon stress est modéré, je gère globalement bien", "stress", 50),
    ("Le stress est présent mais pas excessif", "stress", 52),
    ("Je suis parfois débordé mais globalement je tiens", "stress", 55),
    ("La pression est réelle mais pas insurmontable", "stress", 50),
    ("Je me sens stressé certains jours mais pas tous", "stress", 47),
    ("Je suis épuisé mais je tiens le coup", "stress", 55),
    ("Parfois stressé mais globalement bien", "stress", 48),

    # ══════════════════════════════════════════════════════════════
    # STRESS — ÉLEVÉ (épuisé, score 75-95)
    # ══════════════════════════════════════════════════════════════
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
    ("Je suis débordé et épuisé par la charge de travail", "stress", 88),
    ("Je n'arrive plus à déconnecter le soir", "stress", 85),
    ("Je suis au bord du burn-out", "stress", 90),
    ("Je rentre chez moi épuisé chaque soir", "stress", 85),
    ("Je suis épuisé mentalement et physiquement", "stress", 88),
    ("Je me sens constamment sous pression", "stress", 87),
    ("Je suis très stressé et épuisé, je n'en peux plus", "stress", 92),
    ("La charge est ingérable, je suis complètement débordé", "stress", 90),

    # ══════════════════════════════════════════════════════════════
    # ENGAGEMENT — BAS (score 5-25)
    # ══════════════════════════════════════════════════════════════
    ("Je n'ai aucune motivation au travail", "engagement", 8),
    ("Mon travail est ennuyeux et sans intérêt", "engagement", 10),
    ("Je fais le minimum syndical", "engagement", 7),
    ("Je me sens déconnecté de mes missions", "engagement", 12),
    ("Je n'ai plus envie de faire des efforts", "engagement", 8),
    ("Peu motivé, ennui", "engagement", 12),
    ("Démotivé, sans intérêt", "engagement", 10),
    ("Pas du tout motivé", "engagement", 8),
    ("Faible, je m'ennuie", "engagement", 12),
    ("Je ne m'investis plus dans mon travail", "engagement", 10),

    # ══════════════════════════════════════════════════════════════
    # ENGAGEMENT — MOYEN (score 40-60)
    # ══════════════════════════════════════════════════════════════
    ("Moyen, je fais mon travail", "engagement", 50),
    ("Correct, sans plus", "engagement", 48),
    ("Variable, selon les jours", "engagement", 50),
    ("Je suis assez engagé dans mon travail", "engagement", 55),
    ("Je suis impliqué mais parfois démotivé", "engagement", 48),
    ("Mon engagement varie selon les jours", "engagement", 50),
    ("Je fais correctement mon travail sans plus", "engagement", 47),
    ("Ma motivation est correcte mais pas exceptionnelle", "engagement", 50),
    ("Je suis modérément motivé", "engagement", 48),
    ("Malgré tout je reste motivé", "engagement", 52),

    # ══════════════════════════════════════════════════════════════
    # ENGAGEMENT — ÉLEVÉ (score 75-95)
    # ══════════════════════════════════════════════════════════════
    ("Très motivé, passionné", "engagement", 88),
    ("Excellent, j'adore", "engagement", 92),
    ("Très engagé", "engagement", 85),
    ("Passionné, investi", "engagement", 90),
    ("Bien, impliqué", "engagement", 75),
    ("Je suis très impliqué dans mon travail", "engagement", 88),
    ("Je suis passionné par mes missions", "engagement", 85),
    ("Je donne le meilleur de moi-même", "engagement", 82),
    ("Je suis fier de travailler ici", "engagement", 80),
    ("Je suis pleinement investi dans mon rôle", "engagement", 88),

    # ══════════════════════════════════════════════════════════════
    # SATISFACTION — BAS (score 5-25)
    # ══════════════════════════════════════════════════════════════
    ("Insatisfait, déçu", "satisfaction", 12),
    ("Mauvais, frustrant", "satisfaction", 10),
    ("Décevant, mal payé", "satisfaction", 15),
    ("Mon salaire ne correspond pas à mes efforts", "satisfaction", 12),
    ("Je suis mécontent de la façon dont je suis traité", "satisfaction", 10),
    ("Je suis frustré par le manque de reconnaissance", "satisfaction", 8),
    ("Je regrette d'avoir rejoint cette entreprise", "satisfaction", 10),
    ("Je suis insatisfait de mes conditions de travail", "satisfaction", 12),
    ("Je suis très mécontent de mon évolution", "satisfaction", 8),
    ("Les conditions sont mauvaises et le salaire insuffisant", "satisfaction", 10),

    # ══════════════════════════════════════════════════════════════
    # SATISFACTION — MOYEN (score 40-60)
    # ══════════════════════════════════════════════════════════════
    ("Correct, acceptable", "satisfaction", 50),
    ("Bien, quelques réserves", "satisfaction", 55),
    ("Moyen, peut mieux faire", "satisfaction", 48),
    ("Je suis satisfait dans l'ensemble", "satisfaction", 52),
    ("C'est correct comme poste sans plus", "satisfaction", 48),
    ("Je suis satisfait mais il y a des points à améliorer", "satisfaction", 55),
    ("L'ambiance est bonne mais le salaire insuffisant", "satisfaction", 50),
    ("Je suis globalement content mais pas totalement", "satisfaction", 52),
    ("Ma satisfaction est moyenne, certains aspects sont bons", "satisfaction", 48),
    ("Acceptable, ni très bien ni très mal", "satisfaction", 50),

    # ══════════════════════════════════════════════════════════════
    # SATISFACTION — ÉLEVÉ (score 75-95)
    # ══════════════════════════════════════════════════════════════
    ("Très satisfait", "satisfaction", 88),
    ("Excellent, épanoui", "satisfaction", 92),
    ("Très bien, content", "satisfaction", 85),
    ("Satisfaisant globalement", "satisfaction", 75),
    ("Je suis très satisfait de mon poste", "satisfaction", 88),
    ("Les conditions de travail sont excellentes", "satisfaction", 85),
    ("Je me sens bien dans cette entreprise", "satisfaction", 82),
    ("Je recommanderais cette entreprise", "satisfaction", 80),
    ("Je suis épanoui dans mon travail", "satisfaction", 88),
    ("Mon environnement de travail est confortable", "satisfaction", 82),

    # ══════════════════════════════════════════════════════════════
    # FIT_ORGANISATION — BAS (score 5-25)
    # ══════════════════════════════════════════════════════════════
    ("Pas du tout, culture étrangère", "fit_organisation", 8),
    ("Mal à l'aise, pas ma place", "fit_organisation", 10),
    ("Étranger, pas ma culture", "fit_organisation", 12),
    ("Je ne me reconnais pas dans la culture d'entreprise", "fit_organisation", 10),
    ("Je ne partage pas la vision de l'entreprise", "fit_organisation", 8),
    ("La culture d'entreprise ne me convient pas", "fit_organisation", 10),
    ("Je me sens étranger dans cette organisation", "fit_organisation", 8),
    ("Je ne comprends pas les décisions prises", "fit_organisation", 12),
    ("Je me sens mal à l'aise dans cette culture", "fit_organisation", 10),
    ("La direction de l'entreprise ne m'inspire pas", "fit_organisation", 8),

    # ══════════════════════════════════════════════════════════════
    # FIT_ORGANISATION — MOYEN (score 40-60)
    # ══════════════════════════════════════════════════════════════
    ("Partiellement, quelques valeurs", "fit_organisation", 50),
    ("Correct, globalement ok", "fit_organisation", 55),
    ("Moyen, quelques divergences", "fit_organisation", 48),
    ("Je me reconnais globalement dans l'entreprise", "fit_organisation", 52),
    ("Les valeurs correspondent à peu près", "fit_organisation", 50),
    ("Je me sens bien mais pas totalement à ma place", "fit_organisation", 48),
    ("Je partage certaines valeurs mais pas toutes", "fit_organisation", 52),
    ("Je m'identifie partiellement à l'entreprise", "fit_organisation", 50),
    ("Mon alignement avec l'entreprise est modéré", "fit_organisation", 48),
    ("L'alignement est partiel, certaines choses me correspondent", "fit_organisation", 52),

    # ══════════════════════════════════════════════════════════════
    # FIT_ORGANISATION — ÉLEVÉ (score 75-95)
    # ══════════════════════════════════════════════════════════════
    ("Très aligné, je me reconnais", "fit_organisation", 88),
    ("Parfait, je me sens chez moi", "fit_organisation", 92),
    ("Bien intégré", "fit_organisation", 80),
    ("Très bien, valeurs communes", "fit_organisation", 85),
    ("Les valeurs de l'entreprise correspondent aux miennes", "fit_organisation", 85),
    ("Je me sens parfaitement intégré dans l'équipe", "fit_organisation", 88),
    ("Je suis aligné avec les objectifs de l'organisation", "fit_organisation", 82),
    ("Je me sens à ma place dans cette entreprise", "fit_organisation", 85),
    ("Je crois en la mission de l'entreprise", "fit_organisation", 88),
    ("Je suis fier de représenter cette organisation", "fit_organisation", 85),
]

# Ajouter variations légères pour augmenter le dataset
variations = []
for phrase, dim, score in PHRASES:
    prefixes = ["Honnêtement, ", "Franchement, ", "Je dois dire que ", "Pour moi, "]
    for p in prefixes[:2]:
        new_score = max(5, min(95, score + random.randint(-3, 3)))
        variations.append((p + phrase.lower(), dim, new_score))

ALL = PHRASES + variations
random.shuffle(ALL)

df = pd.DataFrame(ALL, columns=['phrase', 'dimension', 'score'])
df = df.drop_duplicates(subset=['phrase'])
df['score'] = df['score'].astype(float) / 100.0  # normaliser 0-1 pour l'entraînement
df.to_csv('dataset_camembert_rh.csv', index=False)

print(f"Dataset total : {len(df)} phrases")
for dim in ['stress', 'risque_depart', 'engagement', 'satisfaction', 'fit_organisation']:
    sub = df[df['dimension'] == dim]
    bas   = len(sub[sub['score'] <= 0.30])
    moyen = len(sub[(sub['score'] > 0.30) & (sub['score'] < 0.70)])
    haut  = len(sub[sub['score'] >= 0.70])
    print(f"  {dim:20s} → bas={bas:3d} moyen={moyen:3d} haut={haut:3d} total={len(sub)}")
