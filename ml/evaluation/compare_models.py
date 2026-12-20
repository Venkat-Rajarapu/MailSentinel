import json
import pandas as pd

from pathlib import Path


# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# MODEL REPORT FILES
# ==========================================

model_reports = {
    "Linear SVM": "linear_svm_metrics.json",
    "Logistic Regression": "logistic_regression_metrics.json",
    "Multinomial Naive Bayes": "naive_bayes_metrics.json"
}


# ==========================================
# LOAD MODEL METRICS
# ==========================================

print("\n========== MODEL COMPARISON ==========\n")

results = []

for model_name, filename in model_reports.items():

    file_path = REPORT_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Missing report: {file_path}\n"
            "Please train all three models first."
        )

    with open(file_path, "r", encoding="utf-8") as file:
        metrics = json.load(file)

    results.append({
        "Algorithm": model_name,
        "Accuracy": metrics["accuracy"],
        "Precision": metrics["precision"],
        "Recall": metrics["recall"],
        "F1-Score": metrics["f1_score"],
        "ROC-AUC": metrics["roc_auc"],
        "PR-AUC": metrics["pr_auc"]
    })


# ==========================================
# CREATE COMPARISON TABLE
# ==========================================

df = pd.DataFrame(results)

print("MODEL PERFORMANCE COMPARISON\n")

print(
    df.to_string(
        index=False,
        formatters={
            "Accuracy": "{:.4f}".format,
            "Precision": "{:.4f}".format,
            "Recall": "{:.4f}".format,
            "F1-Score": "{:.4f}".format,
            "ROC-AUC": "{:.4f}".format,
            "PR-AUC": "{:.4f}".format
        }
    )
)


# ==========================================
# RANK MODELS
# ==========================================

# F1-score is the primary selection metric.
# PR-AUC and Recall are used as tie-breakers.

ranking = df.sort_values(
    by=["F1-Score", "PR-AUC", "Recall"],
    ascending=False
).reset_index(drop=True)

print("\n========== MODEL RANKING ==========\n")

for index, row in ranking.iterrows():

    print(
        f"{index + 1}. {row['Algorithm']} "
        f"| F1-Score: {row['F1-Score']:.4f} "
        f"| PR-AUC: {row['PR-AUC']:.4f} "
        f"| Recall: {row['Recall']:.4f}"
    )


# ==========================================
# IDENTIFY BEST MODEL
# ==========================================

best_model = ranking.iloc[0]

print("\n========== BEST MODEL ==========\n")

print("Algorithm :", best_model["Algorithm"])
print(f"Accuracy  : {best_model['Accuracy']:.4f}")
print(f"Precision : {best_model['Precision']:.4f}")
print(f"Recall    : {best_model['Recall']:.4f}")
print(f"F1-Score  : {best_model['F1-Score']:.4f}")
print(f"ROC-AUC   : {best_model['ROC-AUC']:.4f}")
print(f"PR-AUC    : {best_model['PR-AUC']:.4f}")


# ==========================================
# SAVE COMPARISON RESULTS
# ==========================================

csv_path = REPORT_DIR / "model_comparison.csv"

json_path = REPORT_DIR / "model_comparison.json"

df.to_csv(csv_path, index=False)

comparison_data = {
    "ranking": ranking.to_dict(orient="records"),
    "best_model": best_model["Algorithm"],
    "selection_metric": "F1-Score",
    "tie_breakers": ["PR-AUC", "Recall"]
}

with open(json_path, "w", encoding="utf-8") as file:
    json.dump(comparison_data, file, indent=4)

print("\nComparison files saved successfully!")

print("CSV:", csv_path)
print("JSON:", json_path)

print("\n========== COMPARISON COMPLETED ==========\n")