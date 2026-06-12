"""
Entraînement SBERT + MLP pour scoring RH
Remplace CamemBERT par une architecture plus robuste
"""
import pandas as pd
import numpy as np
import os 
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from sentence_transformers import SentenceTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import pickle

# ── CONFIG ────────────────────────────────────────────────────────────────────
SBERT_MODEL  = 'paraphrase-multilingual-MiniLM-L12-v2'
SBERT_FINETUNED = 'sbert_finetuned'  # dossier apres fine-tuning Colab
DATASET_PATH = 'dataset_camembert_rh.csv'
MODEL_PATH   = 'sbert_mlp_model.pt'
CONFIG_PATH  = 'sbert_mlp_config.pkl'
EPOCHS       = 100
BATCH_SIZE   = 32
LR           = 1e-3
DEVICE       = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

DIMS = ['engagement', 'satisfaction', 'stress', 'fit_organisation', 'risque_depart']

# ── MLP ───────────────────────────────────────────────────────────────────────
class MLPScorer(nn.Module):
    def __init__(self, input_size=384, num_dims=5):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(input_size, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
        )
        # Une tête par dimension (multi-task)
        self.heads = nn.ModuleList([
            nn.Sequential(nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1), nn.Sigmoid())
            for _ in range(num_dims)
        ])

    def forward(self, x, dim_idx=None):
        shared = self.shared(x)
        if dim_idx is not None:
            return self.heads[dim_idx](shared).squeeze()
        return torch.stack([h(shared).squeeze() for h in self.heads], dim=1)

# ── DATASET ───────────────────────────────────────────────────────────────────
class RHDataset(Dataset):
    def __init__(self, embeddings, scores, dim_indices):
        self.embeddings  = torch.tensor(embeddings, dtype=torch.float32)
        self.scores      = torch.tensor(scores, dtype=torch.float32)
        self.dim_indices = torch.tensor(dim_indices, dtype=torch.long)

    def __len__(self): return len(self.scores)

    def __getitem__(self, idx):
        return self.embeddings[idx], self.scores[idx], self.dim_indices[idx]

# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    print("Chargement du dataset...")
    df = pd.read_csv(DATASET_PATH)
    df = df[df['dimension'].isin(DIMS)].dropna()
    print(f"  {len(df)} phrases chargées")

    print(f"Chargement SBERT...")
    # Utiliser le modele fine-tune si disponible, sinon le modele de base
    sbert_path = SBERT_FINETUNED if os.path.exists(SBERT_FINETUNED) else SBERT_MODEL
    print(f"  Modele : {sbert_path}")
    sbert = SentenceTransformer(sbert_path)

    print("Calcul des embeddings...")
    embeddings = sbert.encode(df['phrase'].tolist(), show_progress_bar=True, batch_size=64)
    print(f"  Embeddings shape: {embeddings.shape}")

    dim_to_idx = {d: i for i, d in enumerate(DIMS)}
    dim_indices = df['dimension'].map(dim_to_idx).values
    scores      = df['score'].values.astype(float)

    X_train, X_val, y_train, y_val, d_train, d_val = train_test_split(
        embeddings, scores, dim_indices, test_size=0.15, random_state=42
    )

    train_loader = DataLoader(RHDataset(X_train, y_train, d_train), batch_size=BATCH_SIZE, shuffle=True)
    val_loader   = DataLoader(RHDataset(X_val,   y_val,   d_val),   batch_size=BATCH_SIZE)

    model     = MLPScorer(input_size=embeddings.shape[1], num_dims=len(DIMS)).to(DEVICE)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)
    criterion = nn.MSELoss()

    best_val_loss = float('inf')
    print(f"\nEntraînement sur {DEVICE}...")

    for epoch in range(EPOCHS):
        model.train()
        train_loss = 0
        for emb, score, dim_idx in train_loader:
            emb, score, dim_idx = emb.to(DEVICE), score.to(DEVICE), dim_idx.to(DEVICE)
            optimizer.zero_grad()
            # Forward par dimension
            preds = torch.zeros(len(emb), device=DEVICE)
            for i in range(len(DIMS)):
                mask = (dim_idx == i)
                if mask.sum() > 0:
                    preds[mask] = model(emb[mask], dim_idx=i)
            loss = criterion(preds, score)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()

        # Validation
        model.eval()
        val_loss = 0
        with torch.no_grad():
            for emb, score, dim_idx in val_loader:
                emb, score, dim_idx = emb.to(DEVICE), score.to(DEVICE), dim_idx.to(DEVICE)
                preds = torch.zeros(len(emb), device=DEVICE)
                for i in range(len(DIMS)):
                    mask = (dim_idx == i)
                    if mask.sum() > 0:
                        preds[mask] = model(emb[mask], dim_idx=i)
                val_loss += criterion(preds, score).item()

        train_loss /= len(train_loader)
        val_loss   /= len(val_loader)
        scheduler.step(val_loss)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            torch.save(model.state_dict(), MODEL_PATH)

        if (epoch + 1) % 10 == 0:
            mae = np.sqrt(val_loss) * 100
            print(f"  Epoch {epoch+1}/{EPOCHS} | train={train_loss:.4f} | val={val_loss:.4f} | MAE={mae:.1f}pts")

    # Sauvegarder config
    pickle.dump({
        'dims': DIMS,
        'dim_to_idx': dim_to_idx,
        'input_size': embeddings.shape[1],
        'sbert_model': SBERT_MODEL,
        'best_val_loss': best_val_loss,
        'mae_pts': np.sqrt(best_val_loss) * 100
    }, open(CONFIG_PATH, 'wb'))

    print(f"Modele sauvegarde : {MODEL_PATH}")
    print(f"MAE finale : {np.sqrt(best_val_loss)*100:.1f} pts / 100")
    print(f"Config sauvegardee : {CONFIG_PATH}")

if __name__ == '__main__':
    main()
