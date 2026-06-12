content = open('chatbot/chatbot_engine.py', 'rb').read().decode('utf-8')

# Chercher le bloc notification dans repondre()
idx = content.rfind("intention == 'notification'")  # dernier occurrence = dans repondre()
print('Last notification at:', idx)
print(repr(content[idx:idx+300]))
