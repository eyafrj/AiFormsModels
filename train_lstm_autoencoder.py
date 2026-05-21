# -*- coding: utf-8 -*-
"""
LSTM Autoencoder pour detection d anomalies RH
Apprend les profils normaux et detecte les ecarts
"""
import torch
import torch.nn as nn
import numpy as np
import pickle
from torch.utils.data import DataLoader, TensorDataset

# ── Generer dataset de profils normaux ───────────────────────────
np.random.seed(42)
N = 2000

def generer_profils_normaux():
    data = []
    for _ in range(N):
        # Profil coherent normal
        base = np.random.uniform(40, 85)
        engagement   = np.clip(base + np.random.normal(0, 8), 20, 95)
        satisfaction = np.clip(base + np.random.normal(0, 10), 20, 95)
        stress       = np.clip(100 - base + np.random.normal(0, 10), 10, 80)
        fit          = np.clip(base + np.random.normal(0, 8), 20, 95)
        risque       = np.clip(100 - base + np.random.normal(0, 8), 5, 75)
        data.append([engagement, satisfaction, stress, fit, risque])
    return np.array(data, dtype=np.float32) / 100.0

data = generer_profils_normaux()
print(f"Dataset : {len(data)} profils normaux")

# ── Architecture LSTM Autoencoder ─────────────────────────────────
class LSTMAutoencoder(nn.Module):
    def __init__(self, input_size=5, hidden_size=32, num_layers=2):
        super().__init__()
        # Encoder
        self.encoder = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2
        )
        # Decoder
        self.decoder = nn.LSTM(
            input_size=hidden_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2
        )
        self.output_layer = nn.Linear(hidden_size, input_size)
        self.sigmoid      = nn.Sigmoid()

    def forward(self, x):
        # x shape : (batch, seq_len, input_size)
        encoded, (h, c) = self.encoder(x)
        # Utiliser le dernier etat cache comme representation
        latent = encoded[:, -1:, :].repeat(1, x.size(1), 1)
        decoded, _ = self.decoder(latent)
        output = self.sigmoid(self.output_layer(decoded))
        return output

# ── Preparer les donnees ──────────────────────────────────────────
# Reshape pour LSTM : (batch, seq_len=1, features=5)
X = torch.tensor(data).unsqueeze(1)

dataset    = TensorDataset(X, X)
dataloader = DataLoader(dataset, batch_size=32, shuffle=True)

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"Device : {DEVICE}")

model     = LSTMAutoencoder().to(DEVICE)
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
criterion = nn.MSELoss()

# ── Entrainement ──────────────────────────────────────────────────
print("\n── Entrainement LSTM Autoencoder ─────────────────────────")
EPOCHS = 50

for epoch in range(EPOCHS):
    model.train()
    total_loss = 0
    for batch_x, batch_y in dataloader:
        batch_x = batch_x.to(DEVICE)
        batch_y = batch_y.to(DEVICE)
        optimizer.zero_grad()
        output = model(batch_x)
        loss   = criterion(output, batch_y)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()

    if (epoch + 1) % 10 == 0:
        print(f"  Epoch {epoch+1}/{EPOCHS} → Loss: {total_loss/len(dataloader):.6f}")

# ── Calculer le seuil d anomalie ──────────────────────────────────
model.eval()
erreurs = []
with torch.no_grad():
    for batch_x, _ in dataloader:
        batch_x = batch_x.to(DEVICE)
        output  = model(batch_x)
        erreur  = torch.mean((output - batch_x) ** 2, dim=[1, 2])
        erreurs.extend(erreur.cpu().numpy())

erreurs = np.array(erreurs)
# Seuil = moyenne + 2 ecarts-types
SEUIL = float(np.mean(erreurs) + 2 * np.std(erreurs))
print(f"\nSeuil anomalie : {SEUIL:.6f}")
print(f"Erreur moyenne : {np.mean(erreurs):.6f}")
print(f"Erreur max     : {np.max(erreurs):.6f}")

# ── Sauvegarder ───────────────────────────────────────────────────
torch.save(model.state_dict(), 'lstm_autoencoder.pt')
with open('lstm_config.pkl', 'wb') as f:
    pickle.dump({'seuil': SEUIL, 'hidden_size': 32, 'num_layers': 2}, f)

print("\nModele sauvegarde : lstm_autoencoder.pt")
print("Config sauvegardee : lstm_config.pkl")

# ── Test sur profils normaux et anormaux ──────────────────────────
print("\n── Test detection anomalies ──────────────────────────────")

def tester_profil(nom, scores):
    x = torch.tensor([[list(scores.values())]], dtype=torch.float32).to(DEVICE)
    x = x / 100.0
    with torch.no_grad():
        output = model(x)
        erreur = float(torch.mean((output - x) ** 2).cpu())
    anomalie = erreur > SEUIL
    print(f"\n{nom}")
    print(f"  Scores  : {scores}")
    print(f"  Erreur  : {erreur:.6f} (seuil={SEUIL:.6f})")
    print(f"  Resultat: {'ANOMALIE DETECTEE' if anomalie else 'Profil normal'}")

tester_profil("Profil normal", {
    'engagement': 75, 'satisfaction': 70, 'stress': 30, 'fit': 65, 'risque': 20
})
tester_profil("Burn-out (stress extreme + engagement eleve)", {
    'engagement': 80, 'satisfaction': 75, 'stress': 92, 'fit': 70, 'risque': 25
})
tester_profil("Contradiction (satisfaction haute + risque depart haut)", {
    'engagement': 80, 'satisfaction': 88, 'stress': 25, 'fit': 75, 'risque': 85
})
tester_profil("Desengagement total", {
    'engagement': 10, 'satisfaction': 15, 'stress': 80, 'fit': 20, 'risque': 90
})
