"""
Fine-tuning CamemBERT pour le scoring RH
Architecture : CamemBERT + couche de régression
Output : score 0-100 par dimension
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import torch
import pandas as pd
import numpy as np
from torch import nn
from torch.utils.data import Dataset, DataLoader
from transformers import CamembertTokenizer, CamembertModel
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error
import os

# ── Configuration ─────────────────────────────────────────────────
MODEL_NAME   = 'camembert-base'
MAX_LENGTH   = 128
BATCH_SIZE   = 16
EPOCHS       = 10
LEARNING_RATE= 2e-5
SAVE_PATH    = 'camembert_rh_model'
DEVICE       = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

print(f"Device : {DEVICE}")

# ── Charger le dataset ─────────────────────────────────────────────
df = pd.read_csv('dataset_camembert_rh.csv')
# Score deja normalise 0-1 si rebuild_dataset.py, sinon diviser par 100
if df['score'].max() > 1.0:
    df['score'] = df['score'].astype(float) / 100.0
else:
    df['score'] = df['score'].astype(float)
print(f"Dataset : {len(df)} phrases")
print(df['dimension'].value_counts())

# ── Dataset PyTorch ────────────────────────────────────────────────
class RHDataset(Dataset):
    def __init__(self, phrases, scores, tokenizer, max_length):
        self.phrases   = phrases
        self.scores    = scores
        self.tokenizer = tokenizer
        self.max_length= max_length

    def __len__(self):
        return len(self.phrases)

    def __getitem__(self, idx):
        encoding = self.tokenizer(
            str(self.phrases[idx]),
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )
        return {
            'input_ids':      encoding['input_ids'].squeeze(),
            'attention_mask': encoding['attention_mask'].squeeze(),
            'score':          torch.tensor(self.scores[idx], dtype=torch.float)
        }

# ── Modèle CamemBERT + Régression ─────────────────────────────────
class CamembertRegressor(nn.Module):
    def __init__(self):
        super().__init__()
        self.camembert = CamembertModel.from_pretrained(MODEL_NAME)
        self.dropout   = nn.Dropout(0.3)
        self.regressor = nn.Linear(768, 1)  # 768 → score

    def forward(self, input_ids, attention_mask):
        outputs = self.camembert(
            input_ids=input_ids,
            attention_mask=attention_mask
        )
        # Utiliser le token [CLS] = représentation globale de la phrase
        cls_output = outputs.last_hidden_state[:, 0, :]
        cls_output = self.dropout(cls_output)
        score      = self.regressor(cls_output)
        return torch.sigmoid(score).squeeze()  # 0-1

# ── Préparer les données ───────────────────────────────────────────
tokenizer = CamembertTokenizer.from_pretrained(MODEL_NAME)

X_train, X_test, y_train, y_test = train_test_split(
    df['phrase'].values,
    df['score'].values,
    test_size=0.2,
    random_state=42
)

train_dataset = RHDataset(X_train, y_train, tokenizer, MAX_LENGTH)
test_dataset  = RHDataset(X_test,  y_test,  tokenizer, MAX_LENGTH)

train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
test_loader  = DataLoader(test_dataset,  batch_size=BATCH_SIZE)

# ── Entraînement ───────────────────────────────────────────────────
model     = CamembertRegressor().to(DEVICE)
optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE)
criterion = nn.MSELoss()

print("\n── Entraînement ──────────────────────────────────────────")

best_mae = float('inf')

for epoch in range(EPOCHS):
    # Train
    model.train()
    train_loss = 0
    for batch in train_loader:
        input_ids      = batch['input_ids'].to(DEVICE)
        attention_mask = batch['attention_mask'].to(DEVICE)
        scores         = batch['score'].to(DEVICE)

        optimizer.zero_grad()
        predictions = model(input_ids, attention_mask)
        loss        = criterion(predictions, scores)
        loss.backward()
        optimizer.step()
        train_loss += loss.item()

    # Evaluation
    model.eval()
    preds, targets = [], []
    with torch.no_grad():
        for batch in test_loader:
            input_ids      = batch['input_ids'].to(DEVICE)
            attention_mask = batch['attention_mask'].to(DEVICE)
            scores         = batch['score'].to(DEVICE)
            predictions    = model(input_ids, attention_mask)
            preds.extend(predictions.cpu().numpy())
            targets.extend(scores.cpu().numpy())

    mae = mean_absolute_error(targets, preds) * 100
    print(f"Epoch {epoch+1}/{EPOCHS} → Loss: {train_loss/len(train_loader):.4f} | MAE: {mae:.2f}/100")

    # Sauvegarder le meilleur modèle
    if mae < best_mae:
        best_mae = mae
        os.makedirs(SAVE_PATH, exist_ok=True)
        torch.save(model.state_dict(), f'{SAVE_PATH}/model.pt')
        tokenizer.save_pretrained(SAVE_PATH)
        print(f"  ✅ Meilleur modèle sauvegardé (MAE: {mae:.2f})")

print(f"\n✅ Entraînement terminé — Meilleur MAE: {best_mae:.2f}/100")

# ── Test sur quelques phrases ──────────────────────────────────────
print("\n── Test sur phrases exemples ─────────────────────────────")

model.load_state_dict(torch.load(f'{SAVE_PATH}/model.pt'))
model.eval()

test_phrases = [
    "Je suis très stressé et épuisé",
    "Je gère bien mon stress au quotidien",
    "Je suis passionné par mon travail",
    "Je n'ai plus aucune motivation",
    "Je pense souvent à quitter l'entreprise",
    "Je suis fidèle à cette entreprise",
    "Mon manager m'écoute et me soutient",
    "Mon manager est injuste et partial",
    "Je suis un peu fatigué mais ça va",
]

for phrase in test_phrases:
    encoding = tokenizer(
        phrase,
        max_length=MAX_LENGTH,
        padding='max_length',
        truncation=True,
        return_tensors='pt'
    )
    with torch.no_grad():
        score = model(
            encoding['input_ids'].to(DEVICE),
            encoding['attention_mask'].to(DEVICE)
        )
    print(f"  '{phrase}'")
    print(f"  → Score : {score.item()*100:.1f}/100\n")
