"""Arranque para Windows/Linux/macOS tras instalar las dependencias."""
import os
from pathlib import Path
import uvicorn
# Lee un archivo .env de forma mínima sin volcar ninguna variable ni credencial.
for line in Path(".env").read_text(encoding="utf-8").splitlines() if Path(".env").exists() else []:
    if line.strip() and not line.lstrip().startswith("#") and "=" in line:
        key,value=line.split("=",1)
        if key.strip().startswith("FARMA_"):
            os.environ.setdefault(key.strip(),value.strip())
if __name__=="__main__":
    host = os.getenv("FARMA_HOST", "127.0.0.1")
    if host not in {"127.0.0.1", "::1"}:
        raise SystemExit("La demostración solo admite interfaces loopback.")
    uvicorn.run("app.main:app", host=host, port=int(os.getenv("FARMA_PORT", "8080")))
