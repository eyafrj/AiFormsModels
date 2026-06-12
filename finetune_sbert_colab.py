# ============================================================
# FINE-TUNING SBERT POUR SCORING RH
# À exécuter dans Google Colab avec GPU
# ============================================================
# 
# ÉTAPES :
# 1. Uploader dataset_camembert_rh.csv dans Colab
# 2. Exécuter ce script
# 3. Télécharger sbert_finetuned/ et le coller dans c:\eyaPfe\
# ============================================================

# ── INSTALLATION ─────────────────────────────────────────────
# !pip install sentence-transformers datasets

import pandas as pd
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader
from sentence_transformers import SentenceTransformer, InputExample, losses, evaluation
from sentence_transformers.evaluation import EmbeddingSimilarityEvaluator
import random
import os

# ── CONFIG ───────────────────────────────────────────────────
SBERT_MODEL   = 'paraphrase-multilingual-MiniLM-L12-v2'
OUTPUT_PATH   = 'sbert_finetuned'
EPOCHS        = 10
BATCH_SIZE    = 16
WARMUP_STEPS  = 100
DATASET_PATH  = 'dataset_camembert_rh.csv'

print("GPU disponible :", torch.cuda.is_available())
print("Device :", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")

# ── CHARGER LE DATASET ───────────────────────────────────────
df = pd.read_csv(DATASET_PATH)
df = df.dropna()
print(f"Dataset : {len(df)} phrases")
print(df['dimension'].value_counts())

# ── CRÉER LES PAIRES D'ENTRAÎNEMENT ─────────────────────────
# Technique : Contrastive Learning
# On crée des paires (phrase1, phrase2, similarité)
# Similarité = 1 si même sens RH, 0 si sens opposé

def score_to_label(s1, s2):
    """Similarité entre deux scores RH (0 à 1)"""
    return 1.0 - abs(s1 - s2)

train_examples = []
phrases   = df['phrase'].tolist()
scores    = df['score'].tolist()
dims      = df['dimension'].tolist()

print("Création des paires d'entraînement...")

# Paires positives : même dimension + scores proches
for i in range(len(df)):
    for j in range(i+1, len(df)):
        if dims[i] == dims[j]:
            similarite = score_to_label(scores[i], scores[j])
            train_examples.append(
                InputExample(
                    texts=[phrases[i], phrases[j]],
                    label=float(similarite)
                )
            )

# Limiter à 5000 paires pour éviter la lenteur
random.shuffle(train_examples)
train_examples = train_examples[:5000]
print(f"Paires créées : {len(train_examples)}")

# ── PAIRES DE VALIDATION ──────────────────────────────────────
# Séparer 10% pour validation
split = int(len(train_examples) * 0.9)
val_examples  = train_examples[split:]
train_examples = train_examples[:split]

val_sentences1   = [e.texts[0] for e in val_examples]
val_sentences2   = [e.texts[1] for e in val_examples]
val_scores       = [e.label    for e in val_examples]

evaluator = EmbeddingSimilarityEvaluator(
    val_sentences1,
    val_sentences2,
    val_scores,
    name='val_rh'
)

# ── CHARGER SBERT ────────────────────────────────────────────
print(f"\nChargement SBERT : {SBERT_MODEL}")
model = SentenceTransformer(SBERT_MODEL)

# ── DATALOADER ───────────────────────────────────────────────
train_dataloader = DataLoader(
    train_examples,
    shuffle=True,
    batch_size=BATCH_SIZE
)

# ── LOSS FUNCTION ────────────────────────────────────────────
# CosineSimilarityLoss : apprend à rapprocher les phrases similaires
# et éloigner les phrases différentes
train_loss = losses.CosineSimilarityLoss(model)

# ── FINE-TUNING ──────────────────────────────────────────────
print(f"\nFine-tuning sur {len(train_examples)} paires...")
print(f"Epochs : {EPOCHS} | Batch size : {BATCH_SIZE}")

model.fit(
    train_objectives=[(train_dataloader, train_loss)],
    evaluator=evaluator,
    epochs=EPOCHS,
    warmup_steps=WARMUP_STEPS,
    output_path=OUTPUT_PATH,
    evaluation_steps=200,
    save_best_model=True,
    show_progress_bar=True
)

print(f"\nModele sauvegarde dans : {OUTPUT_PATH}/")

# ── TEST RAPIDE ───────────────────────────────────────────────
print("\nTest du modele fine-tune :")
model_ft = SentenceTransformer(OUTPUT_PATH)

phrases_test = [
    "Je suis tres motive et engage",
    "Je fais mon travail correctement sans plus",
    "Je veux quitter cette entreprise",
    "Cette experience est une etape dans mon parcours",
    "Je reste si les opportunites existent sinon je pars",
]

embeddings = model_ft.encode(phrases_test)

from sklearn.metrics.pairwise import cosine_similarity
sim_matrix = cosine_similarity(embeddings)

print("\nMatrice de similarite (1=identique, 0=oppose) :")
labels = ["tres engage", "correct", "veut quitter", "etape parcours", "conditionnel"]
for i, l in enumerate(labels):
    sims = [f"{sim_matrix[i][j]:.2f}" for j in range(len(labels))]
    print(f"{l:20} : {sims}")

# ── TÉLÉCHARGER ───────────────────────────────────────────────
print("\nPour telecharger le modele fine-tune dans Colab :")
print("from google.colab import files")
print("import shutil")
print("shutil.make_archive('sbert_finetuned', 'zip', 'sbert_finetuned')")
print("files.download('sbert_finetuned.zip')")
