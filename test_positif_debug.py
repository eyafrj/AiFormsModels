import ollama

prompt = """Tu es un expert RH. Cet employe a d'excellents scores (engagement=82, satisfaction=78, stress=22/100 sain, risque_depart=15).
Poste : Manager
Profil :
- Poste      : Manager
- Contrat    : CDI
- Anciennete : 60 mois
- Performance: 3/5

CONTEXTE : Profil positif. Objectif = fideliser et faire evoluer cet employe performant.
INTERDIT ABSOLU : ne pas mentionner stress, charge, repos, soutien, probleme, difficulte, sante mentale.

REPONDS UNIQUEMENT EN FRANCAIS. FORMAT OBLIGATOIRE :
ACTION_RAPIDE_1: [action evolution/promotion/defi cette semaine]
ACTION_RAPIDE_2: [action reconnaissance/valorisation cette semaine]
ACTION_STRUCTURELLE_1: [plan carriere long terme]
ACTION_STRUCTURELLE_2: [programme mentorat ou leadership]
SIMULATION: engagement passera de 82 a 87 dans 3 mois
"""

response = ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])
print(response['message']['content'])
