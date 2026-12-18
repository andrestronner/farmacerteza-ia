"""Clasificador local supervisado de intención (Naive Bayes multinomial).
No es un modelo generativo: devuelve probabilidades sobre cinco clases fijas.
El entrenamiento usa únicamente data/training.json; no utiliza el set de evaluación.
"""
import json, math, re, unicodedata
from collections import Counter
from pathlib import Path

TRAINING = Path(__file__).resolve().parents[1] / "data" / "training.json"

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))

def tokens(text):
    return re.findall(r"[a-z0-9]+", normalize(text))

def features(text):
    words = tokens(text)
    return words + ["~".join(pair) for pair in zip(words, words[1:])]

class Model:
    def __init__(self):
        examples = json.loads(TRAINING.read_text(encoding="utf-8"))
        self.counts = {label: Counter(f for example in texts for f in features(example)) for label, texts in examples.items()}
        self.vocab = set().union(*(set(c) for c in self.counts.values()))
        self.total = {label: sum(c.values()) for label, c in self.counts.items()}

    def predict(self, text):
        fs = [f for f in features(text) if f in self.vocab]
        scores = {label: sum(math.log((counts[f]+1)/(self.total[label]+len(self.vocab))) for f in fs)
                  for label, counts in self.counts.items()}
        peak = max(scores.values())
        exp = {k: math.exp(v-peak) for k,v in scores.items()}
        total = sum(exp.values())
        ranked = sorted(((v/total,k) for k,v in exp.items()), reverse=True)
        return {"intent": ranked[0][1], "confidence": round(ranked[0][0], 5),
                "margin": round(ranked[0][0]-ranked[1][0], 5), "input_tokens": len(tokens(text)),
                "known_features": len(fs)}
