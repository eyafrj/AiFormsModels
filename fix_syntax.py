content = open('scoring_engine.py', 'rb').read().decode('utf-8')

old = '- Si PROFIL POSITIF (tous scores > 65) : proposer UNIQUEMENT evolution, promotion, nouvelles responsabilites, reconnaissance, mentorat. NE PAS mentionner de problemes, formation corrective ou amelioration de competences.\\n\"\n        \"  Exemple : ACTION_RAPIDE_1: Feliciter et proposer de mentorer un junior. ACTION_STRUCTURELLE_1: Plan de promotion sur 6 mois.\\n\"'

new = '- Si PROFIL POSITIF (tous scores > 65) : proposer UNIQUEMENT evolution, promotion, nouvelles responsabilites, reconnaissance, mentorat. NE PAS mentionner de problemes, formation corrective ou amelioration de competences. Exemple : ACTION_RAPIDE_1: Feliciter et proposer de mentorer un junior. ACTION_STRUCTURELLE_1: Plan de promotion sur 6 mois.\\n\"'

if old in content:
    content = content.replace(old, new)
    open('scoring_engine.py', 'w', encoding='utf-8').write(content)
    print('OK')
else:
    print('NOT FOUND')
    idx = content.find('PROFIL POSITIF')
    print(repr(content[idx:idx+300]))
