"""
RAG Engine — ChromaDB + Sentence-Transformers
Embedder chargé au niveau module (une seule fois au démarrage).
"""

import os
import re
import json
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

# ─── CONFIG ──────────────────────────────────────────────────────────────────
_CHROMA_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
_DOCS_PATH   = os.path.join(os.path.dirname(__file__), "rh_documents.json")
_DOCS_DIR    = os.path.join(os.path.dirname(__file__), "rag_documents")
_COLLECTION  = "rh_documents"
_MODEL_NAME  = "paraphrase-multilingual-MiniLM-L12-v2"
_TOP_K       = 4

# ─── CHARGEMENT EMBEDDER AU NIVEAU MODULE (une seule fois) ───────────────────
print("[RAG] Chargement embedder au demarrage...")
_EMBEDDER = SentenceTransformer(_MODEL_NAME)
print("[RAG] Embedder pret")

# ─── COLLECTION CHROMADB ─────────────────────────────────────────────────────
_chroma_client = chromadb.PersistentClient(path=_CHROMA_PATH)
_COLLECTION_OBJ = _chroma_client.get_or_create_collection(
    name=_COLLECTION,
    metadata={"hnsw:space": "cosine"}
)


# ─── CHARGEMENT MULTI-SOURCES ────────────────────────────────────────────────
def _charger_tous_documents() -> list:
    docs = []

    if os.path.exists(_DOCS_PATH):
        with open(_DOCS_PATH, "r", encoding="utf-8") as f:
            docs_json = json.load(f)
        docs.extend(docs_json)
        print(f"[RAG] {len(docs_json)} documents depuis rh_documents.json")

    if os.path.exists(_DOCS_DIR):
        for fname in sorted(os.listdir(_DOCS_DIR)):
            if not fname.endswith(".txt"):
                continue
            fpath = os.path.join(_DOCS_DIR, fname)
            try:
                docs_txt = _parser_txt(fpath, fname)
                docs.extend(docs_txt)
                print(f"[RAG] {len(docs_txt)} documents depuis {fname}")
            except Exception as e:
                print(f"[RAG] Erreur parsing {fname} : {e}")

    seen, unique = set(), []
    for d in docs:
        if d["id"] not in seen:
            seen.add(d["id"])
            unique.append(d)

    print(f"[RAG] Total : {len(unique)} documents uniques")
    return unique


def _parser_txt(fpath: str, fname: str) -> list:
    docs   = []
    source = fname.replace(".txt", "")

    with open(fpath, "r", encoding="utf-8") as f:
        content = f.read()

    blocs = re.split(r"^---\s+([A-Z0-9\-]+)\s+---", content, flags=re.MULTILINE)

    for i in range(1, len(blocs) - 1, 2):
        doc_id = blocs[i].strip().lower().replace(" ", "_")
        texte  = blocs[i + 1].strip()
        if not texte:
            continue

        titre_m    = re.search(r"^TITRE:\s*(.+)$",      texte, re.MULTILINE)
        role_m     = re.search(r"^ROLE_CIBLE:\s*(.+)$", texte, re.MULTILINE)
        dim_m      = re.search(r"^DIMENSION:\s*(.+)$",  texte, re.MULTILINE)

        type_map = {
            "rag_plans_action":              "plan_action",
            "rag_benchmarks_interpretation": "benchmark",
            "rag_guide_employe":             "guide_employe",
            "rag_droit_travail":             "droit_travail",
            "rag_psychologie_travail":       "psychologie",
            "rag_regles_metier":             "regle_metier",
        }

        docs.append({
            "id":           f"{source}_{doc_id}",
            "page_content": texte,
            "metadata": {
                "type":       type_map.get(source, "document_rh"),
                "titre":      titre_m.group(1).strip() if titre_m else doc_id,
                "role_cible": role_m.group(1).strip()  if role_m  else "tous",
                "dimension":  dim_m.group(1).strip()   if dim_m   else "",
                "source":     source,
            }
        })

    return docs


# ─── DÉTECTION CHANGEMENTS ───────────────────────────────────────────────────
def _docs_ont_change() -> bool:
    if _COLLECTION_OBJ.count() == 0:
        return True

    sources = []
    if os.path.exists(_DOCS_PATH):
        sources.append(_DOCS_PATH)
    if os.path.exists(_DOCS_DIR):
        for f in os.listdir(_DOCS_DIR):
            if f.endswith(".txt"):
                sources.append(os.path.join(_DOCS_DIR, f))
    if not sources:
        return False

    version_file = os.path.join(_CHROMA_PATH, "_version.txt")
    last_mtime   = max(os.path.getmtime(s) for s in sources)

    if not os.path.exists(version_file):
        return True
    try:
        with open(version_file, "r") as f:
            return last_mtime > float(f.read().strip())
    except:
        return True


def _sauvegarder_version():
    sources = []
    if os.path.exists(_DOCS_PATH):
        sources.append(_DOCS_PATH)
    if os.path.exists(_DOCS_DIR):
        for f in os.listdir(_DOCS_DIR):
            if f.endswith(".txt"):
                sources.append(os.path.join(_DOCS_DIR, f))
    if not sources:
        return
    os.makedirs(_CHROMA_PATH, exist_ok=True)
    with open(os.path.join(_CHROMA_PATH, "_version.txt"), "w") as f:
        f.write(str(max(os.path.getmtime(s) for s in sources)))


# ─── INDEXATION ──────────────────────────────────────────────────────────────
def indexer_documents(force: bool = False) -> int:
    if not force and _COLLECTION_OBJ.count() > 0:
        print(f"[RAG] Collection existante : {_COLLECTION_OBJ.count()} documents")
        return _COLLECTION_OBJ.count()

    docs = _charger_tous_documents()
    if not docs:
        print("[RAG] Aucun document trouve.")
        return 0

    ids       = [d["id"] for d in docs]
    texts     = [d["page_content"] for d in docs]
    metadatas = []
    for m in [d.get("metadata", {}) for d in docs]:
        clean = {}
        for k, v in m.items():
            if isinstance(v, (str, int, float, bool)):
                clean[k] = v
            elif isinstance(v, list):
                clean[k] = ", ".join(str(x) for x in v)
            else:
                clean[k] = str(v)
        metadatas.append(clean)

    print(f"[RAG] Generation embeddings pour {len(texts)} documents...")
    embeddings = _EMBEDDER.encode(texts, batch_size=32, show_progress_bar=True).tolist()

    if force and _COLLECTION_OBJ.count() > 0:
        _COLLECTION_OBJ.delete(ids=_COLLECTION_OBJ.get()["ids"])

    _COLLECTION_OBJ.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metadatas)
    print(f"[RAG] {_COLLECTION_OBJ.count()} documents indexes dans ChromaDB")
    return _COLLECTION_OBJ.count()


# ─── RECHERCHE ───────────────────────────────────────────────────────────────
def rechercher(query: str, k: int = _TOP_K, filtre_type: str = None) -> list:
    if _COLLECTION_OBJ.count() == 0:
        indexer_documents()

    query_emb = _EMBEDDER.encode([query]).tolist()
    where     = {"type": filtre_type} if filtre_type else None

    results = _COLLECTION_OBJ.query(
        query_embeddings=query_emb,
        n_results=min(k, _COLLECTION_OBJ.count()),
        where=where,
        include=["documents", "metadatas", "distances"]
    )

    return [
        {
            "id":       results["ids"][0][i],
            "content":  results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "score":    round(1 - results["distances"][0][i], 3),
        }
        for i in range(len(results["ids"][0]))
    ]


# ─── CONTEXTE POUR LE LLM ────────────────────────────────────────────────────
def get_contexte_rag(query: str, k: int = _TOP_K, score_min: float = 0.3) -> str:
    docs = [d for d in rechercher(query, k=k) if d["score"] >= score_min]
    if not docs:
        return ""

    lignes = ["[CONTEXTE RAG — Documents RH pertinents :]"]
    for d in docs:
        meta     = d["metadata"]
        type_doc = meta.get("type", "")
        dim      = meta.get("dimension", "")
        label    = type_doc + (f" / {dim}" if dim else "")
        lignes.append(f"\n--- {label.upper()} (similarite {d['score']}) ---")
        lignes.append(d["content"])

    return "\n".join(lignes)


# ─── STATS ───────────────────────────────────────────────────────────────────
def stats() -> dict:
    return {"total": _COLLECTION_OBJ.count(), "collection": _COLLECTION, "path": _CHROMA_PATH}


# ─── INIT ────────────────────────────────────────────────────────────────────
def init_rag() -> bool:
    try:
        if _docs_ont_change():
            print("[RAG] Changements detectes - reindexation...")
            indexer_documents(force=True)
            _sauvegarder_version()
        else:
            print(f"[RAG] Collection a jour ({_COLLECTION_OBJ.count()} documents)")
        print(f"[RAG] Pret ({_COLLECTION_OBJ.count()} documents)")
        return True
    except Exception as e:
        print(f"[RAG] Erreur init : {e}")
        return False


if __name__ == "__main__":
    indexer_documents(force=True)
    for q in ["score engagement 45 benchmark", "stress burnout plan action", "conge annuel refuse"]:
        print(f"\nQuery: {q}")
        for d in rechercher(q, k=2):
            print(f"  [{d['score']}] {d['id']}")
