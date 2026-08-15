"""
SBERT + MLP Scorer — remplace CamemBERT
Plus robuste sur les phrases ambiguës françaises RH

Version allégée pour Render (plan gratuit, 512 Mo RAM) :
- Le gros modèle SBERT (471 Mo) n'est PLUS chargé en local.
- Les embeddings sont calculés à distance via l'Inference API Hugging Face.
- Seul le petit MLP (701 Ko, entraîné par toi) reste chargé en local.
"""
import os
import time
import pickle
import requests
import torch
import torch.nn as nn

DEVICE      = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
MODEL_PATH  = 'sbert_mlp_model.pt'
CONFIG_PATH = 'sbert_mlp_config.pkl'

# ── Config Hugging Face Inference API ──────────────────────────────────────
# Le repo perso fine-tuné n'est pas supporté par Inference Providers (modèle non "warm").
# On utilise donc le modèle public de base (le même fallback déjà prévu dans le code original).
HF_TOKEN   = os.environ.get("HF_TOKEN")  # à créer sur huggingface.co/settings/tokens (permission "Make calls to Inference Providers") et à ajouter dans Render > Environment
HF_REPO    = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
HF_API_URL = f"https://router.huggingface.co/hf-inference/models/{HF_REPO}/pipeline/feature-extraction"
HF_HEADERS = {"Authorization": f"Bearer {HF_TOKEN}"} if HF_TOKEN else {}


class MLPScorer(nn.Module):
    def __init__(self, input_size=384, num_dims=5):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(input_size, 256), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(256, 128),        nn.ReLU(), nn.Dropout(0.2),
        )
        self.heads = nn.ModuleList([
            nn.Sequential(nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1), nn.Sigmoid())
            for _ in range(num_dims)
        ])

    def forward(self, x, dim_idx=None):
        shared = self.shared(x)
        if dim_idx is not None:
            return self.heads[dim_idx](shared).squeeze()
        return torch.stack([h(shared).squeeze() for h in self.heads], dim=1)


# ── Chargement unique au démarrage (uniquement le petit MLP) ──────────────
_mlp_model    = None
_sbert_config = None


def _load():
    global _mlp_model, _sbert_config
    if _mlp_model is not None:
        return True
    try:
        _sbert_config = pickle.load(open(CONFIG_PATH, 'rb'))
        _mlp_model = MLPScorer(
            input_size=_sbert_config['input_size'],
            num_dims=len(_sbert_config['dims'])
        ).to(DEVICE)
        _mlp_model.load_state_dict(torch.load(MODEL_PATH, map_location=DEVICE))
        _mlp_model.eval()
        print(f"[SBERT+MLP] MLP chargé (léger) — MAE≈{_sbert_config['mae_pts']:.1f}pts")
        print(f"[SBERT+MLP] Embeddings via HF Inference API : {HF_REPO}")
        return True
    except Exception as e:
        print(f"[SBERT+MLP] Non disponible : {e}")
        return False


def _get_embedding_distant(texte, max_retries=3):
    """
    Récupère l'embedding SBERT via l'Inference API Hugging Face,
    sans jamais charger le modèle en local.
    Gère le cold start HF (503 + estimated_time) avec retry.
    """
    for tentative in range(max_retries):
        try:
            response = requests.post(
                HF_API_URL,
                headers=HF_HEADERS,
                json={"inputs": texte, "options": {"wait_for_model": True}},
                timeout=30
            )
            if response.status_code == 503:
                data = response.json()
                wait = data.get("estimated_time", 5)
                print(f"[SBERT+MLP] Modèle en cours de chargement sur HF, attente {wait:.0f}s...")
                time.sleep(min(wait, 20))
                continue
            response.raise_for_status()
            embedding = response.json()
            # L'API renvoie parfois [[...]] (batch) ou [...] selon le modèle
            if isinstance(embedding, list) and len(embedding) > 0 and isinstance(embedding[0], list):
                embedding = embedding[0]
            return embedding
        except requests.exceptions.RequestException as e:
            print(f"[SBERT+MLP] Erreur appel HF (tentative {tentative+1}/{max_retries}) : {e}")
            time.sleep(2)
    return None


def scorer_sbert_mlp(texte, dimension):
    """
    Retourne un score 0-100 pour une phrase RH.
    Plus robuste que CamemBERT sur les phrases ambiguës.
    """
    if not _load():
        return None
    try:
        dim_to_idx = _sbert_config['dim_to_idx']
        if dimension not in dim_to_idx:
            return None
        dim_idx = dim_to_idx[dimension]

        embedding = _get_embedding_distant(texte)
        if embedding is None:
            print("[SBERT+MLP] Embedding distant indisponible, score ignoré")
            return None

        emb_tensor = torch.tensor([embedding], dtype=torch.float32).to(DEVICE)
        with torch.no_grad():
            score = _mlp_model(emb_tensor, dim_idx=dim_idx)
        return round(float(score.item()) * 100, 1)
    except Exception as e:
        print(f"[SBERT+MLP] Erreur : {e}")
        return None