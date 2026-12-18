"""Proceso aislado y ligero: entrada JSON por stdin, salida JSON por stdout."""
import json, sys
from app.model import Model

if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(Model().predict(payload["query"]), ensure_ascii=False))
