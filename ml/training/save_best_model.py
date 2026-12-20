import json
import joblib

from pathlib import Path


# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# LOAD BEST MODEL
# ==========================================

print("\n========== SAVING BEST MODEL ==========\n")

best_model_path = MODEL_DIR / "linear_svm.pkl"

model = joblib.load(best_model_path)


# ==========================================
# SAVE SELECTED MODEL
# ==========================================

final_model_path = MODEL_DIR / "best_model.pkl"

joblib.dump(model, final_model_path)

print("Best model saved successfully!")
print("Model:", final_model_path)


# ==========================================
# SAVE MODEL INFORMATION
# ==========================================

metadata = {
    "project": "Intelligent Email Threat Detection and Risk Assessment System",
    "selected_algorithm": "Linear SVM",
    "model_file": "best_model.pkl",
    "vectorizer_file": "tfidf_vectorizer.pkl",
    "selection_metric": "F1-Score",
    "accuracy": 0.9889,
    "precision": 0.9869,
    "recall": 0.9919,
    "f1_score": 0.9894,
    "roc_auc": 0.9990,
    "pr_auc": 0.9989,
    "training_records": 65512,
    "testing_records": 16378,
    "features": 10000,
    "status": "Selected"
}

metadata_path = MODEL_DIR / "best_model_metadata.json"

with open(metadata_path, "w", encoding="utf-8") as file:
    json.dump(metadata, file, indent=4)

print("\nModel metadata saved successfully!")
print("Metadata:", metadata_path)


print("\n========== BEST MODEL EXPORT COMPLETED ==========\n")