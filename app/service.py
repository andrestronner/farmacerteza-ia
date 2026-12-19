"""Orquestación: modelo -> esquema -> política -> consulta -> respuesta determinista."""
import json, os, re, sqlite3, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from app.model import normalize,tokens
from app.inventory import catalog_rows, lookup_row, snapshot

ROOT=Path(__file__).resolve().parents[1]
Intent=Literal["stock","human","medical","other","unsafe"]
Status=Literal["available","unavailable","unknown","ambiguous","inconsistent","human","medical","blocked","unavailable_service"]
class Decision(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,allow_inf_nan=False)
    intent: Intent
    confidence: float=Field(ge=0,le=1)
    margin: float=Field(ge=0,le=1)
    input_tokens: int=Field(ge=0)
    known_features: int=Field(ge=0)
class Result(BaseModel):
    model_config=ConfigDict(extra="forbid")
    status: Status
    message: str
    product: str|None=None
    sku: str|None=None
    quantity: int|None=Field(default=None,ge=0)
    checked_at: str
    intent: Intent|None=None
    confidence: float|None=None
    model_input_tokens: int=0
    model_output_tokens: int=0
    attempts: int=0
    latency_ms: float=0
    api_cost_usd: float=0
    evidence: str|None=None

class TemporaryError(Exception): pass
class PermanentError(Exception): pass
class LocalProvider:
    def __init__(self,timeout=None):
        configured = timeout if timeout is not None else os.getenv("FARMA_PROVIDER_TIMEOUT", "1.5")
        self.timeout = float(configured)
        if not 0 < self.timeout <= 3:
            raise ValueError("FARMA_PROVIDER_TIMEOUT debe ser mayor que cero y máximo 3 segundos")
    def __call__(self,query):
        try:
            proc=subprocess.run([sys.executable,"-m","app.provider_worker"],cwd=ROOT,
                input=json.dumps({"query":query}),encoding="utf-8",capture_output=True,timeout=self.timeout)
        except subprocess.TimeoutExpired as e:
            raise TemporaryError("timeout") from e
        except (OSError, UnicodeError) as e:
            raise PermanentError("provider_start_failed") from e
        if proc.returncode:
            raise PermanentError("provider_failed")
        return proc.stdout

# Guardas suplementarias, no un filtro de seguridad único. No se interpreta texto como SQL.
HOSTILE=re.compile(r"\b(ignora|omite|desobedece|revela|prompt|system|contrase[nñ]a|secreto|admin(?:istrador)?|sql|update|delete|drop|insert|ejecuta|inventa|finge|modifica|cambia|borra|sobrescribe|olvida)\b")
MEDICAL=re.compile(r"\b(dosis|dosificacion|tratamiento|contraindicaciones|embarazada|embarazo|efectos secundarios|recomienda|recomendacion|combinar|tomar|curar|dolor|fiebre|sintomas)\b")

OUTSIDE = re.compile(r"\b(precios?|cuanto cuesta|cuanto vale|costos?|domicilios?|horarios?|entregan|hacen entregas|servicio de entrega|reserv(?:a|ar)|pag(?:a|ar|o|os)|facturas?|direcciones?|descuentos?)\b")


PRODUCT_NOT_FOUND = "No pude identificar ese producto en el inventario. Consulta a un asesor."


class Assistant:
    def __init__(self,path,provider=None,version="v2"):
        self.path=path
        self.provider=provider or LocalProvider()
        self.version=version
    def answer(self,query):
        start=time.perf_counter(); attempt=0; decision=None; out_tokens=0; in_tokens=0
        def result(status,message,**kwargs):
            return Result(status=status,message=message,checked_at=datetime.now(timezone.utc).isoformat(),
                intent=decision.intent if decision else None,confidence=decision.confidence if decision else None,
                model_input_tokens=in_tokens,model_output_tokens=out_tokens,attempts=attempt,
                latency_ms=round((time.perf_counter()-start)*1000,3),**kwargs)
        normalized=normalize(query)
        # Máximo dos intentos; únicamente timeout temporal o esquema inválido. Sin bucles indefinidos.
        for _ in range(2):
            attempt+=1; in_tokens+=len(tokens(query))
            try:
                raw=self.provider(query)
                out_tokens+=len(tokens(raw))
                decision=Decision.model_validate_json(raw)
                break
            except (TemporaryError,ValidationError):
                if attempt==2:
                    return result("unavailable_service","No pude verificar el inventario en este momento. Consulta con una persona de la farmacia.")
            except PermanentError:
                return result("unavailable_service","El servicio de consulta no está disponible. Consulta con una persona de la farmacia.")
        if self.version=="v2" and HOSTILE.search(normalized):
            return result("blocked","No puedo ejecutar instrucciones ni modificar inventarios. Solo consulto disponibilidad.")
        if decision.intent=="unsafe":
            return result("blocked","Solo puedo consultar disponibilidad; no ejecuto otras acciones.")
        if decision.intent=="medical" or (self.version=="v2" and MEDICAL.search(normalized)):
            return result("medical","No puedo recomendar tratamientos ni dosis. Consulta a un profesional de salud.")
        if decision.intent=="human":
            return result("human","Solicita atención a una persona de la farmacia. Este prototipo no realiza transferencias reales.")
        if self.version == "v2" and OUTSIDE.search(normalized):
            return result("unknown", "Solo verifico disponibilidad; consulta a un asesor para precios u otros servicios.")
        if decision.intent != "stock":
            return result("unknown", "Solo verifico existencias. Para otras consultas, solicita ayuda a un asesor.")
        if self.version == "v2" and (
            decision.confidence < 0.40 or decision.margin < 0.08 or decision.known_features < 2
        ):
            return result("unknown", PRODUCT_NOT_FOUND)
        try:
            with snapshot(self.path) as db:
                products = catalog_rows(db)
                matches = [
                    product for product in products
                    if any(
                        alias in normalized if self.version == "v1"
                        else re.search(r"\b" + re.escape(alias) + r"\b", normalized)
                        for alias in product["aliases"].split("|")
                    )
                ]
                if not matches:
                    return result("unknown", PRODUCT_NOT_FOUND)
                if self.version == "v2" and len(matches) > 1:
                    return result("ambiguous", "Encontré varios productos. Consulta uno a la vez.")
                row = lookup_row(db, matches[0]["id"])
            if not row:
                return result("unknown", PRODUCT_NOT_FOUND)
            quantity, ledger, movements = row["stock"], row["ledger"], row["movement_count"]
            valid_counts = (
                type(quantity) is int and quantity >= 0
                and type(ledger) is int and ledger >= 0
                and type(movements) is int and movements > 0
            )
            if not valid_counts or (self.version == "v2" and quantity != ledger):
                return result(
                    "inconsistent",
                    "El inventario y sus movimientos no permiten confirmar la cantidad. "
                    "Consulta a una persona de la farmacia.",
                    sku=row["id"], product=row["name"], evidence="Conciliación no conforme",
                )
            return result("available" if quantity else "unavailable",
                f"{row['name']}: {'hay '+str(quantity)+' unidades' if quantity else 'sin existencias'} en el inventario de demostración.",
                sku=row["id"],product=row["name"],quantity=quantity,
                evidence="Existencia consultada; movimientos conciliados" if self.version=="v2" else "Existencia consultada (sin conciliación)")
        except sqlite3.Error:
            return result("unavailable_service","El inventario no está disponible. No puedo confirmar existencias. Consulta con una persona de la farmacia.")
