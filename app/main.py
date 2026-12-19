"""HTTP and web interface for the synthetic, local inventory demo."""
import os
import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, StringConstraints

from app.inventory import catalog, seed
from app.service import Assistant, Result, ROOT


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


def create_app(database: Path | None = None) -> FastAPI:
    database = database if database is not None else Path(
        os.getenv("FARMA_DB", str(ROOT / "data" / "inventario.sqlite"))
    )
    seed(database)
    assistant = Assistant(database)
    api = FastAPI(title="FarmaCerteza IA", version="1.0.0")

    @api.middleware("http")
    async def response_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif request.url.path not in {"/docs", "/redoc"}:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )
        return response

    @api.exception_handler(RequestValidationError)
    async def request_validation(_request: Request, _error: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={"detail": "Escribe una consulta de 1 a 500 caracteres."},
        )

    @api.post("/api/consultar", response_model=Result)
    def consultar(body: Query):
        return assistant.answer(body.query)

    @api.get("/api/catalogo")
    def get_catalog():
        try:
            return {
                "products": [{"id": row["id"], "name": row["name"]} for row in catalog(database)]
            }
        except sqlite3.Error as error:
            raise HTTPException(503, "Inventario no disponible") from error

    @api.get("/api/health")
    def health():
        return {"service": "online", "model": "Clasificador local", "mode": "synthetic"}

    api.mount("/", StaticFiles(directory=ROOT / "app" / "static", html=True), name="web")
    return api


app = create_app()