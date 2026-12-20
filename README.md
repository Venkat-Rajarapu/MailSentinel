# Intelligent Phishing Email Detection System

B.Tech mini project based on SIH 2026 Problem Statement SIH26106.

A web application that analyses email content, identifies phishing attempts
with NLP and machine learning, detects suspicious URLs, calculates a risk score
and generates a security analysis report.

> **Status:** project scaffold only. The features below are planned.

## Planned features
- Email parsing (headers, body, links)
- Phishing classification with TF-IDF, Logistic Regression and Random Forest
- Suspicious URL detection
- Phishing risk score
- Security analysis reports
- Analysis history in SQLite

## Tech stack
Python, Flask, HTML5, CSS3, JavaScript, SQLite, Pandas, NumPy, Scikit-learn,
NLTK, BeautifulSoup, Joblib, Matplotlib, Seaborn

## Project layout
| Path | Purpose |
|------|---------|
| `backend/` | Routes, services, utilities, database access |
| `frontend/` | Templates and static assets |
| `ml/` | Preprocessing, training, evaluation, prediction |
| `email_analysis/` | Email parser, text analysis, URL analysis |
| `dataset/` | Raw, processed and external data (not committed) |
| `models/` | Saved model files (not committed) |
| `reports/` | Generated reports (not committed) |
| `tests/` | Unit tests |

## Setup
```bash
python -m venv venv
# Windows:      venv\Scripts\activate
# macOS/Linux:  source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 to see the status response.

## Tests
```bash
python -m unittest discover -s tests -t .
```
