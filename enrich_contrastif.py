import pandas as pd

# Contre-exemples : phrases similaires mais LOYALES (score bas)
CONTRE_EXEMPLES = [
    # Loyal mais avec nuance → score bas
    ("Je me vois rester ici et progresser dans cette entreprise", "risque_depart", 0.08),
    ("Je souhaite évoluer ici et contribuer sur le long terme", "risque_depart", 0.09),
    ("Cette entreprise correspond à mes ambitions professionnelles", "risque_depart", 0.08),
    ("Je me projette ici pour les prochaines années", "risque_depart", 0.07),
    ("Je veux construire ma carrière dans cette entreprise", "risque_depart", 0.07),
    ("Je suis attaché à cette entreprise et je veux y progresser", "risque_depart", 0.08),
    ("Mon avenir professionnel est ici, je ne cherche pas ailleurs", "risque_depart", 0.07),
    ("Je suis motivé à rester et à évoluer dans ce poste", "risque_depart", 0.08),

    # Risque élevé poli → score élevé (renforcement)
    ("Je ne me vois pas rester ici plus de 2 ans", "risque_depart", 0.78),
    ("Je cherche activement à évoluer vers d'autres entreprises", "risque_depart", 0.82),
    ("Cette expérience est temporaire dans mon parcours", "risque_depart", 0.75),
    ("Je suis en train de mettre à jour mon profil LinkedIn", "risque_depart", 0.80),
    ("Je passe des entretiens pour explorer d'autres opportunités", "risque_depart", 0.85),
    ("Je ne me sens pas lié à cette entreprise sur le long terme", "risque_depart", 0.75),
    ("Je cherche une entreprise qui correspond mieux à mes ambitions", "risque_depart", 0.78),
    ("Je suis en phase de transition professionnelle", "risque_depart", 0.72),
    ("Je ne renouvèlerai probablement pas mon contrat ici", "risque_depart", 0.80),
    ("Je commence à envisager sérieusement un changement de poste", "risque_depart", 0.75),
]

df = pd.read_csv('dataset_camembert_rh.csv')
print(f"Avant : {len(df)} phrases")

df_new = pd.DataFrame(CONTRE_EXEMPLES, columns=['phrase', 'dimension', 'score'])
df_final = pd.concat([df, df_new], ignore_index=True).drop_duplicates(subset=['phrase'])
df_final.to_csv('dataset_camembert_rh.csv', index=False)
print(f"Apres : {len(df_final)} phrases")
print("OK !")
