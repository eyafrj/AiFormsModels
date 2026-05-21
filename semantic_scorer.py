"""
semantic_scorer.py
Scoring sémantique basé sur sentence-transformers (paraphrase-multilingual)
Fonctionne sur n'importe quelle phrase sans fine-tuning
"""
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

_model = None

def _get_model():
    global _model
    if _model is None:
        print("[SEMANTIC] Chargement paraphrase-multilingual-MiniLM-L12-v2...")
        _model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        print("[SEMANTIC] Modèle chargé")
    return _model

# Phrases de référence avec scores connus par dimension
REFERENCES = {
    'risque_depart': [
        ("Je suis très attaché à cette entreprise", 5),
        ("Je me vois rester ici encore longtemps", 8),
        ("Je construis mon avenir ici", 10),
        ("Je refuse les offres extérieures", 8),
        ("Je ne cherche pas d'autre emploi", 10),
        ("Je ne cherche pas activement mais je reste ouvert", 45),
        ("Je surveille le marché sans conviction", 50),
        ("Je pourrais partir si une bonne offre se présentait", 55),
        ("Je pense parfois à partir", 48),
        ("Je cherche activement un autre poste", 90),
        ("Je pense à démissionner dans les prochains mois", 88),
        ("Je veux quitter cette entreprise", 92),
        ("J'ai mis mon CV à jour et je postule ailleurs", 93),
        ("Je n'ai plus de raison de rester ici", 87),
    ],
    'stress': [
        ("Je suis serein et détendu au travail", 5),
        ("Je déconnecte facilement le soir", 8),
        ("Ma charge de travail est raisonnable", 10),
        ("Pas du tout stressé, je gère bien", 7),
        ("Parfois stressé mais ça reste gérable", 48),
        ("Modéré, quelques pics de pression", 52),
        ("Fatigué, insomnie parfois", 55),
        ("Je suis épuisé et débordé", 85),
        ("Je suis au bord du burn-out", 90),
        ("Je n'arrive plus à déconnecter", 88),
        ("Insupportable, je suis à bout", 93),
        ("Burn-out proche, je craque", 92),
    ],
    'engagement': [
        ("Je n'ai aucune motivation au travail", 5),
        ("Je fais le minimum syndical", 8),
        ("Je me sens déconnecté de mes missions", 10),
        ("Démotivé, sans intérêt", 8),
        ("Je fais correctement mon travail sans plus", 48),
        ("Impliqué mais parfois démotivé", 50),
        ("Correct, sans passion particulière", 47),
        ("Je suis passionné par mes missions", 88),
        ("Je suis très investi et motivé", 90),
        ("Je donne le meilleur de moi-même", 85),
        ("Je suis enthousiaste chaque matin", 88),
    ],
    'satisfaction': [
        ("Je suis très insatisfait de mon poste", 5),
        ("Décevant, mal payé, frustrant", 10),
        ("Je regrette d'avoir rejoint cette entreprise", 8),
        ("Correct, quelques réserves", 48),
        ("Globalement satisfait mais peut mieux faire", 55),
        ("Acceptable, ni très bien ni très mal", 50),
        ("Je suis très satisfait et épanoui", 88),
        ("Excellent, je recommande cette entreprise", 92),
        ("Les conditions sont parfaites", 90),
    ],
    'fit_organisation': [
        ("Je ne me reconnais pas dans la culture d'entreprise", 5),
        ("Étranger, pas ma place ici", 8),
        ("Je ne partage pas les valeurs de l'entreprise", 10),
        ("Je partage certaines valeurs mais pas toutes", 50),
        ("Globalement aligné, quelques divergences", 55),
        ("Modérément intégré", 48),
        ("Je me sens parfaitement à ma place", 88),
        ("Valeurs communes, je crois au projet", 90),
        ("Parfaitement intégré et aligné", 92),
    ],
    'management': [
        ("Mon manager est absent et injuste", 5),
        ("Je ne fais pas confiance à mon manager", 8),
        ("Manager correct mais pas exceptionnel", 50),
        ("Mon manager m'écoute et me soutient", 85),
        ("Mon manager est excellent et inspirant", 92),
    ],
}

# Cache des embeddings de référence
_ref_embeddings_cache = {}

def _get_ref_embeddings(dimension):
    if dimension in _ref_embeddings_cache:
        return _ref_embeddings_cache[dimension]
    model = _get_model()
    refs  = REFERENCES.get(dimension, REFERENCES['engagement'])
    phrases = [r[0] for r in refs]
    scores  = [r[1] for r in refs]
    embeddings = model.encode(phrases)
    _ref_embeddings_cache[dimension] = (embeddings, scores)
    return embeddings, scores

def scorer_semantique(texte, dimension='engagement'):
    """Score un texte par similarité sémantique avec les phrases de référence."""
    if not texte or len(texte.strip()) < 3:
        return 50.0
    try:
        model = _get_model()
        emb_texte = model.encode([texte])
        ref_embeddings, ref_scores = _get_ref_embeddings(dimension)

        sims = cosine_similarity(emb_texte, ref_embeddings)[0]

        # Top-3 voisins les plus proches
        top_idx = np.argsort(sims)[-3:][::-1]
        top_sims   = sims[top_idx]
        top_scores = np.array(ref_scores)[top_idx]

        # Moyenne pondérée par similarité
        total = top_sims.sum()
        if total < 0.01:
            return 50.0
        score = float(np.dot(top_sims, top_scores) / total)
        score = round(max(0.0, min(100.0, score)), 1)

        print(f"[SEMANTIC] dim={dimension} score={score} | '{texte[:50]}'")
        return score
    except Exception as e:
        print(f"[SEMANTIC] erreur : {e}")
        return 50.0
