import pandas as pd

PHRASES_RISQUE_ELEVE_POLI = [
    # Phrases polies mais risque élevé
    ("Dans deux ans je ne suis pas certain de rester dans cette entreprise", "risque_depart", 0.72),
    ("Je souhaite acquérir de l'expérience et évoluer vers d'autres opportunités", "risque_depart", 0.70),
    ("Je considère cette expérience comme une étape dans mon parcours professionnel", "risque_depart", 0.72),
    ("Mon attachement à l'entreprise est limité", "risque_depart", 0.75),
    ("Un manque d'évolution pourrait me pousser à quitter l'entreprise", "risque_depart", 0.72),
    ("Je ne me projette pas forcément ici sur le long terme", "risque_depart", 0.70),
    ("Cette entreprise est une étape, pas une destination finale", "risque_depart", 0.75),
    ("Je suis ouvert à d'autres opportunités si elles se présentent", "risque_depart", 0.68),
    ("Je ne suis pas sûr de mon avenir dans cette entreprise", "risque_depart", 0.70),
    ("Je cherche à progresser, ici ou ailleurs selon les opportunités", "risque_depart", 0.72),
    ("Mon engagement ici est temporaire, je vise une évolution externe", "risque_depart", 0.78),
    ("Je ne me vois pas rester indéfiniment dans ce poste", "risque_depart", 0.72),
    ("Je suis en train d'explorer d'autres pistes professionnelles", "risque_depart", 0.80),
    ("Je garde un oeil sur le marché et je suis ouvert aux propositions", "risque_depart", 0.68),
    ("Je ne ferme pas la porte à un changement d'entreprise prochainement", "risque_depart", 0.70),
    ("Mon avenir professionnel n'est pas forcément lié à cette entreprise", "risque_depart", 0.73),
    ("Je suis ici pour apprendre puis je verrai la suite ailleurs", "risque_depart", 0.75),
    ("Je n'exclus pas de partir si une meilleure opportunité se présente rapidement", "risque_depart", 0.72),
    ("Je suis en réflexion sur mon avenir professionnel et cette entreprise n'est pas certaine", "risque_depart", 0.75),
    ("Je commence à regarder ce qui se fait ailleurs sur le marché", "risque_depart", 0.78),
]

df = pd.read_csv('dataset_camembert_rh.csv')
print(f"Avant : {len(df)} phrases")

df_new = pd.DataFrame(PHRASES_RISQUE_ELEVE_POLI, columns=['phrase', 'dimension', 'score'])
df_final = pd.concat([df, df_new], ignore_index=True).drop_duplicates(subset=['phrase'])
df_final.to_csv('dataset_camembert_rh.csv', index=False)

print(f"Apres : {len(df_final)} phrases")
print(df_final['dimension'].value_counts())
print("Dataset mis a jour !")
