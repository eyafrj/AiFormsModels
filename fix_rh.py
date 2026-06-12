content = open('chatbot/chatbot_engine.py', 'rb').read().decode('utf-8')

# Remplacer le profil rh par admin dans ROLE_PROFILES
content = content.replace('"rh": {', '"admin": {')

# Remplacer les suggestions
content = content.replace('"rh": [', '"admin": [', 1)

# Remplacer dans les roles des DOC_BASE
content = content.replace('"rh"', '"admin"')
content = content.replace("'rh'", "'admin'")

# Remplacer dans les exemples de test
content = content.replace('("Voir les alertes urgentes",                      "rh")',
                           '("Voir les alertes urgentes",                      "admin")')
content = content.replace('("qui sont ??",                                    "rh")',
                           '("qui sont ??",                                    "admin")')
content = content.replace('("qui a une satisfaction élevée ?\",                "rh")',
                           '("qui a une satisfaction élevée ?\",                "admin")')
content = content.replace('("qui a une satisfaction moyenne ?\",               "rh")',
                           '("qui a une satisfaction moyenne ?\",               "admin")')
content = content.replace('("qui est à risque de stress ?\",                   "rh")',
                           '("qui est à risque de stress ?\",                   "admin")')

open('chatbot/chatbot_engine.py', 'w', encoding='utf-8').write(content)
print('Done')
