""
"""Healthcare Chatbot:Flask backend.

Loads: data/Disease_symptom_and_patient_profile_dataset.csv (pandas)
API:    POST /chat  = JSON { "reply": "..." }
Server: http://localhost:5000

Install and run:
    pip install flask pandas flask-cors
    python app.py
    """

from pathlib import Path
from typing import Optional, Tuple
import pandas as pd
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "data" / "Disease_symptom_and_patient_profile_dataset.csv"

app = Flask(__name__)
# Frontend (e.g. Live Server): http://127.0.0.1:5500
CORS(
    app,
    resources={
        r"/*": {
            "origins": [
                "http://127.0.0.1:5500",
                "http://localhost:5500",
                "http://127.0.0.1:5173",
                "http://localhost:5173",
                "http://127.0.0.1:5000",
                "http://localhost:5000",
            ],
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    },
)

SYMPTOM_PHRASES = [
    ("difficulty breathing", "Difficulty Breathing"),
    ("shortness of breath", "Difficulty Breathing"),
    ("trouble breathing", "Difficulty Breathing"),
    ("can't breathe", "Difficulty Breathing"),
    ("cannot breathe", "Difficulty Breathing"),
    ("breathless", "Difficulty Breathing"),
    ("wheezing", "Difficulty Breathing"),
    ("fever", "Fever"),
    ("chills", "Fever"),
    ("cough", "Cough"),
    ("coughing", "Cough"),
    ("fatigue", "Fatigue"),
    ("tired", "Fatigue"),
    ("exhausted", "Fatigue"),
    ("weakness", "Fatigue"),
]

DISEASE_HINTS = [("headache", "Migraine"), ("migraine", "Migraine")]


def load_dataset():
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {CSV_PATH}")
    df = pd.read_csv(CSV_PATH)
    df.columns = df.columns.str.strip()
    return df


try:
    DATA = load_dataset()
except Exception as e:
    DATA = None
    _LOAD_ERROR = str(e)
else:
    _LOAD_ERROR = None


def extract_symptom_columns(message: str) -> set:
    text = message.lower()
    found = set()
    for phrase, col in SYMPTOM_PHRASES:
        if phrase in text:
            found.add(col)
    return found


def disease_hint(message: str) -> Optional[str]:
    text = message.lower()
    for phrase, name in DISEASE_HINTS:
        if phrase in text:
            return name
    return None


def score_rows(df: pd.DataFrame, symptom_cols: set, hint: Optional[str]) -> pd.DataFrame:
    work = df.copy()
    work["_score"] = 0
    for col in symptom_cols:
        if col in work.columns:
            work["_score"] += (work[col].astype(str).str.strip().str.lower() == "yes").astype(int)
    if hint and "Disease" in work.columns:
        mask = work["Disease"].astype(str).str.contains(hint, case=False, na=False)
        work.loc[mask, "_score"] += 1
    return work


def best_match(df_scored: pd.DataFrame) -> Tuple[str, str]:
    if df_scored.empty or df_scored["_score"].max() == 0:
        return "", ""
    top = df_scored[df_scored["_score"] == df_scored["_score"].max()]
    mode = top["Disease"].mode()
    disease = str(mode.iloc[0]) if len(mode) else str(top["Disease"].iloc[0])
    tips = {
        "Influenza": "Rest and fluids; seek care if symptoms worsen.",
        "Common Cold": "Rest and fluids; see a clinician if symptoms persist.",
        "Asthma": "Avoid triggers; seek urgent care for severe breathing problems.",
        "Migraine": "Rest; consult a doctor for recurring or severe headaches.",
    }
    advice = tips.get(disease, "Discuss these symptoms with a healthcare professional.")
    return disease, advice


def build_reply(message: str) -> str:
    if DATA is None:
        return f"Could not load dataset: {_LOAD_ERROR}"

    cols = extract_symptom_columns(message)
    hint = disease_hint(message)

    if not cols and not hint:
        return (
            "Describe symptoms such as fever, cough, fatigue, or difficulty breathing. "
            "For emergencies, contact emergency services. This is not medical advice."
        )

    scored = score_rows(DATA, cols, hint)
    disease, advice = best_match(scored)

    if not disease:
        return (
            "No close match in the reference data. Please consult a doctor for an accurate assessment."
        )

    return (
        f"Based on your symptoms, a possible related condition in our data is {disease}. "
        f"{advice} Please consult a doctor — this is not a diagnosis."
    )


@app.route("/chat", methods=["POST"])
def chat():
    """
    JSON in:  { "message": "user symptoms" }
    JSON out: { "reply": "healthcare advice or possible disease" }
    """
    if not request.is_json:
        return jsonify({"reply": "Expected JSON with a 'message' field."}), 400

    body = request.get_json(silent=True) or {}
    msg = (body.get("message") or "").strip()
    if not msg:
        return jsonify({"reply": "Please send a non-empty message."}), 400

    return jsonify({"reply": build_reply(msg)})


@app.route("/health", methods=["GET"])
def health():
    ok = DATA is not None
    return jsonify({"ok": ok, "rows": len(DATA) if ok else 0, "error": _LOAD_ERROR})


STATIC_FILES = {"index.html", "style.css", "script.js", "config.json"}


@app.route("/")
@app.route("/index.html")
def serve_index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/<path:filename>")
def serve_static(filename):
    if filename not in STATIC_FILES:
        return jsonify({"error": "Not found"}), 404
    return send_from_directory(BASE_DIR, filename)


if __name__ == "__main__":
    print("Healthcare Chatbot")
    print("  App (frontend + backend): http://localhost:5000/")
    print("  API:  POST http://localhost:5000/chat")
    print("  Health: GET http://localhost:5000/health")
    print("  pip install flask pandas flask-cors")
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
