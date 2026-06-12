import sys
sys.path.insert(0, 'c:\\eyaPfe\\chatbot')

from chatbot_engine import _get_doc_contexte

tests = [
    ("comment créer une demande ?",          "employe"),
    ("comment utiliser le dashboard ?",      "manager"),
    ("comment créer une enquête ?",          "admin"),
    ("comment sont calculés les scores IA ?","rh"),
    ("comment fonctionne l'autorisation ?",  "employe"),
    ("comment utiliser le chatbot ?",        "employe"),
    ("aide moi",                             "employe"),  # fallback
]

for question, role in tests:
    print(f"\n{'='*60}")
    print(f"[{role.upper()}] {question}")
    print('-'*60)
    print(_get_doc_contexte(question, role))
