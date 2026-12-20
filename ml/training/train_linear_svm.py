import json
import joblib
import numpy as np

from pathlib import Path

from sklearn.svm import LinearSVC
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    classification_report,
    confusion_matrix
)


# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

FEATURE_DIR = BASE_DIR / "dataset" / "processed" / "features"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# LOAD DATA
# ==========================================

print("\n========== LINEAR SVM TRAINING ==========\n")

X_train = joblib.load(FEATURE_DIR / "X_train.pkl")
X_test = joblib.load(FEATURE_DIR / "X_test.pkl")

y_train = np.asarray(
    joblib.load(FEATURE_DIR / "y_train.pkl")
).ravel()

y_test = np.asarray(
    joblib.load(FEATURE_DIR / "y_test.pkl")
).ravel()

print("Training records:", X_train.shape[0])
print("Testing records:", X_test.shape[0])
print("Number of features:", X_train.shape[1])


# ==========================================
# CREATE LINEAR SVM MODEL
# ==========================================

model = LinearSVC(
    C=1.0,
    class_weight="balanced",
    max_iter=5000,
    random_state=42,
    dual="auto"
)


# ==========================================
# TRAIN MODEL
# ==========================================

print("\nTraining Linear SVM model...")

model.fit(X_train, y_train)

print("Training completed successfully!")


# ==========================================
# MAKE PREDICTIONS
# ==========================================

y_pred = model.predict(X_test)

# LinearSVC provides decision scores rather
# than predict_proba probabilities.
y_scores = model.decision_function(X_test)


# ==========================================
# MODEL EVALUATION
# ==========================================

accuracy = accuracy_score(y_test, y_pred)

precision = precision_score(
    y_test, y_pred, zero_division=0
)

recall = recall_score(
    y_test, y_pred, zero_division=0
)

f1 = f1_score(
    y_test, y_pred, zero_division=0
)

roc_auc = roc_auc_score(y_test, y_scores)

pr_auc = average_precision_score(y_test, y_scores)

cm = confusion_matrix(y_test, y_pred)

report = classification_report(
    y_test,
    y_pred,
    target_names=["Legitimate", "Suspicious"],
    output_dict=True,
    zero_division=0
)


# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n========== LINEAR SVM RESULTS ==========\n")

print(f"Accuracy  : {accuracy:.4f}")
print(f"Precision : {precision:.4f}")
print(f"Recall    : {recall:.4f}")
print(f"F1-Score  : {f1:.4f}")
print(f"ROC-AUC   : {roc_auc:.4f}")
print(f"PR-AUC    : {pr_auc:.4f}")

print("\nClassification Report:")
print(
    classification_report(
        y_test,
        y_pred,
        target_names=["Legitimate", "Suspicious"],
        zero_division=0
    )
)

print("\nConfusion Matrix:")
print(cm)


# ==========================================
# SAVE TRAINED MODEL
# ==========================================

model_path = MODEL_DIR / "linear_svm.pkl"

joblib.dump(model, model_path)

print("\nModel saved successfully!")
print("Model location:", model_path)


# ==========================================
# SAVE EVALUATION METRICS
# ==========================================

metrics = {
    "algorithm": "Linear SVM",
    "accuracy": float(accuracy),
    "precision": float(precision),
    "recall": float(recall),
    "f1_score": float(f1),
    "roc_auc": float(roc_auc),
    "pr_auc": float(pr_auc),
    "training_records": int(X_train.shape[0]),
    "testing_records": int(X_test.shape[0]),
    "features": int(X_train.shape[1]),
    "confusion_matrix": cm.tolist(),
    "classification_report": report
}

report_path = REPORT_DIR / "linear_svm_metrics.json"

with open(report_path, "w", encoding="utf-8") as file:
    json.dump(metrics, file, indent=4)

print("\nEvaluation metrics saved!")
print("Report location:", report_path)

print("\n========== LINEAR SVM COMPLETED ==========\n")