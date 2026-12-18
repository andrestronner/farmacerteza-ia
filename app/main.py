import os, sqlite3
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from app.inventory import seed, catalog
from app.service import Assistant, Result, ROOT

DB=Path(os.getenv("FARMA_DB",str(ROOT/"data"/"inventario.sqlite")))
seed(DB)
app=FastAPI(title="FarmaCerteza IA",version="0.2.0")
assistant=Assistant(DB)
class Query(BaseModel):
    model_config=ConfigDict(extra="forbid")
    query: str=Field(min_length=1,max_length=500)
@app.post("/api/consultar",response_model=Result)
def consultar(body: Query):
    if not body.query.strip():
        raise HTTPException(422,"Escribe una consulta.")
    return assistant.answer(body.query)
@app.get("/api/catalogo")
def get_catalog():
    try:
        return {"products":[{"id":p["id"],"name":p["name"]} for p in catalog(DB)]}
    except sqlite3.Error:
        raise HTTPException(503,"Inventario no disponible")
@app.get("/api/health")
def health():
    return {"service":"online","model":"Clasificador local","mode":"synthetic"}
app.mount("/",StaticFiles(directory=ROOT/"app"/"static",html=True),name="web")
