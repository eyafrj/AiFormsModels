content = open('chatbot/chatbot_engine.py', 'rb').read().decode('utf-8')

# Trouver la position de repondre
idx = content.find('def repondre(question')
print('Found at char:', idx)
print(repr(content[idx:idx+800]))
