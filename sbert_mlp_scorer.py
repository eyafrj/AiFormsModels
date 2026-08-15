"""
SBERT + MLP Scorer — remplace CamemBERT
Plus robuste sur les phrases ambiguës françaises RH
"""
import torch
import torch.nn as nn
import pickle
from sentence_transformers import SentenceTransformer

DEVICE      = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
MODEL_PATH  = 'sbert_mlp_model.pt'
CONFIG_PATH = 'sbert_mlp_config.pkl'
SBERT_FINETUNED = 'sbert_finetuned'  # dossier fine-tune depuis Colab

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

# ── Chargement unique au démarrage ────────────────────────────────────────────
_sbert_model  = None
_mlp_model    = None
_sbert_config = None

def _load():
    global _sbert_model, _mlp_model, _sbert_config
    if _mlp_model is not None:
        return True
    try:
        _sbert_config = pickle.load(open(CONFIG_PATH, 'rb'))
        # Utiliser le modele fine-tune si disponible
        import os
        sbert_path = SBERT_FINETUNED if os.path.exists(SBERT_FINETUNED) else 'paraphrase-multilingual-MiniLM-L12-v2'
        print(f"[SBERT+MLP] Chargement : {sbert_path}")
        _sbert_model  = SentenceTransformer(sbert_path)
        _mlp_model    = MLPScorer(
            input_size=_sbert_config['input_size'],
            num_dims=len(_sbert_config['dims'])
        ).to(DEVICE)
        _mlp_model.load_state_dict(torch.load(MODEL_PATH, map_location=DEVICE))
        _mlp_model.eval()
        print(f"[SBERT+MLP] Modèle chargé — MAE≈{_sbert_config['mae_pts']:.1f}pts")
        return True
    except Exception as e:
        print(f"[SBERT+MLP] Non disponible : {e}")
        return False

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
        emb = _sbert_model.encode([texte], convert_to_tensor=True).to(DEVICE)
        with torch.no_grad():
            score = _mlp_model(emb, dim_idx=dim_idx)
        return round(float(score.item()) * 100, 1)
    except Exception as e:
        print(f"[SBERT+MLP] Erreur : {e}")
        return None
