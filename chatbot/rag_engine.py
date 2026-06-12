"""
RAG Engine — ChromaDB + Sentence-Transformers
Utilisé par le chatbot pour enrichir les réponses avec des documents RH pertinents.
"""

import os
import json
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# ─── CONFIG ──────────────────────────────────────────────────────────────────
_CHROMA_PATH  = os.path.join(os.path.dirname(__file__), "chroma_db")
_DOCS_PATH    = os.path.join(os.path.dirname(__file__), "rh_documents.json")
_COLLECTION   = "rh_documents"
_MODEL_NAME   = "paraphrase-multilingual-MiniLM-L12-v2"  # multilingue FR/EN
_TOP_K        = 4

# ─── SINGLETONS ──────────────────────────────────────────────────────────────
_client     = None
_collection = None
_embedder   = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        print("[RAG] Chargement modèle embeddings...")
        _embedder = SentenceTransformer(_MODEL_NAME)
        print("[RAG] Embedder prêt")
    return _embedder


def _get_collection():
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=_CHROMA_PATH)
        _collection = _client.get_or_create_collection(
            name=_COLLECTION,
            metadata={"hnsw:space": "cosine"}
        )
    return _collection


# ─── INDEXATION ──────────────────────────────────────────────────────────────
def indexer_documents(force: bool = False) -> int:
    """
    Indexe les documents depuis rh_documents.json dans ChromaDB.
    force=True : réindexe même si la collection existe déjà.
    Retourne le nombre de documents indexés.
    """
    col = _get_collection()

    if not force and col.count() > 0:
        print(f"[RAG] Collection existante : {col.count()} documents déjà indexés.")
        return col.count()

    if not os.path.exists(_DOCS_PATH):
        print(f"[RAG] ❌ Fichier introuvable : {_DOCS_PATH}")
        print("[RAG] Exécutez d'abord : python chatbot/build_rh_documents.py")
        return 0

    with open(_DOCS_PATH, "r", encoding="utf-8") as f:
        docs = json.load(f)

    embedder = _get_embedder()

    ids       = [d["id"] for d in docs]
    texts     = [d["page_content"] for d in docs]
    metadatas = [d.get("metadata", {}) for d in docs]

    # Nettoyer les métadonnées (ChromaDB n'accepte que str/int/float/bool)
    clean_meta = []
    for m in metadatas:
        clean = {}
        for k, v in m.items():
            if isinstance(v, (str, int, float, bool)):
                clean[k] = v
            elif isinstance(v, list):
                clean[k] = ", ".join(str(x) for x in v)
            else:
                clean[k] = str(v)
        clean_meta.append(clean)

    print(f"[RAG] Génération embeddings pour {len(texts)} documents...")
    embeddings = embedder.encode(texts, batch_size=32, show_progress_bar=True).tolist()

    # Vider et réindexer
    if force and col.count() > 0:
        col.delete(ids=col.get()["ids"])

    col.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=clean_meta)
    print(f"[RAG] ✅ {col.count()} documents indexés dans ChromaDB")
    return col.count()


# ─── RECHERCHE ───────────────────────────────────────────────────────────────
def rechercher(query: str, k: int = _TOP_K, filtre_type: str = None) -> list[dict]:
    """
    Recherche les k documents les plus pertinents pour une query.
    filtre_type : filtrer par type (definition, regle_scoring, cas_reel, etc.)
    Retourne une liste de dicts {id, content, metadata, score}.
    """
    col = _get_collection()
    if col.count() == 0:
        print("[RAG] Collection vide, indexation automatique...")
        indexer_documents()

    embedder   = _get_embedder()
    query_emb  = embedder.encode([query]).tolist()
    where      = {"type": filtre_type} if filtre_type else None

    results = col.query(
        query_embeddings=query_emb,
        n_results=min(k, col.count()),
        where=where,
        include=["documents", "metadatas", "distances"]
    )

    docs = []
    for i in range(len(results["ids"][0])):
        docs.append({
            "id":       results["ids"][0][i],
            "content":  results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "score":    round(1 - results["distances"][0][i], 3)  # cosine → similarité
        })

    return docs


# ─── CONTEXTE FORMATÉ POUR LE LLM ────────────────────────────────────────────
def get_contexte_rag(query: str, k: int = _TOP_K, score_min: float = 0.3) -> str:
    """
    Retourne un contexte textuel formaté à injecter dans le prompt LLM.
    Filtre les documents avec un score de similarité trop faible.
    """
    docs = rechercher(query, k=k)
    docs = [d for d in docs if d["score"] >= score_min]

    if not docs:
        return ""

    lignes = ["[CONTEXTE RAG — Documents RH pertinents :]"]
    for d in docs:
        meta = d["metadata"]
        type_doc = meta.get("type", "")
        dim      = meta.get("dimension", "")
        label    = f"{type_doc}" + (f" / {dim}" if dim else "")
        lignes.append(f"\n--- {label.upper()} (similarité {d['score']}) ---")
        lignes.append(d["content"])

    return "\n".join(lignes)


# ─── STATS ───────────────────────────────────────────────────────────────────
def stats() -> dict:
    col = _get_collection()
    return {"total": col.count(), "collection": _COLLECTION, "path": _CHROMA_PATH}


# ─── INIT AU DÉMARRAGE ────────────────────────────────────────────────────────
def init_rag():
    """À appeler au démarrage de Flask pour s'assurer que la collection est prête."""
    try:
        n = indexer_documents(force=False)
        print(f"[RAG] ✅ Prêt ({n} documents)")
        return True
    except Exception as e:
        print(f"[RAG] ⚠️ Erreur init : {e}")
        return False


if __name__ == "__main__":
    print("=== Test RAG Engine ===")
    indexer_documents(force=True)

    tests = [
        "employé très stressé qui risque de partir",
        "comment améliorer l'engagement d'un désengagé",
        "burn-out masqué engagement élevé stress élevé",
        "éligibilité congé annuel refusé",
        "entretien de rétention urgent",
    ]
    for q in tests:
        print(f"\n🔍 Query : {q}")
        docs = rechercher(q, k=3)
        for d in docs:
            print(f"  [{d['score']}] {d['id']} — {d['metadata'].get('type','')}")
