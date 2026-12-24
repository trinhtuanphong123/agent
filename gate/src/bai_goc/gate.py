# gate.py
import joblib

gate = joblib.load("gate.joblib")
THRESHOLD = 0.85
HANDLED = {"file", "act"}

def route(text: str) -> tuple[str, float]:
    probs = gate.predict_proba([text])[0]
    best = probs.argmax()
    label = gate.classes_[best]
    confidence = float(probs[best])
    if label not in HANDLED or confidence < THRESHOLD:
        return "escalate", confidence
    return label, confidence
