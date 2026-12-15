from decimal import Decimal
from pathlib import Path
import numpy as np
import orjson
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat
from .motor import simular

app = FastAPI()
root = Path(__file__).resolve().parents[1]
modules = root / "node_modules"


class Datos(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Estado(Datos):
    n: int = Field(ge=0, strict=True)
    P: Decimal | None = Field(None, ge=0, le=1)
    fase: FiniteFloat = 0


class Caso(Datos):
    omega: FiniteFloat = Field(gt=0)
    entradas: list[Estado] = Field(min_length=1)
    ciclos: int = Field(ge=1, le=12, strict=True)
    b: int | None = Field(None, ge=3, le=15, strict=True)
    alpha: FiniteFloat = Field(0, ge=0, lt=1)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    campo = " · ".join(map(str, exc.errors()[0]["loc"][1:]))
    return JSONResponse(
        {
            "detail": f"Revisa el valor de {campo}. Debe respetar el formato y rango indicados."
        },
        422,
    )


def preparar(caso):
    resto = Decimal(1)
    entradas = []
    usados = set()
    for i, e in enumerate(caso.entradas):
        if e.n in usados:
            raise ValueError("Los números cuánticos no pueden repetirse.")
        usados.add(e.n)
        p = resto if i == len(caso.entradas) - 1 else e.P
        if p is None or p > resto or (e.P is not None and e.P != p):
            raise ValueError("Las probabilidades deben completar el 100 %.")
        entradas.append(dict(n=e.n, P=float(p), fase=e.fase if e.n else 0.0))
        resto -= p
    return sorted(entradas, key=lambda e: e["n"])


@app.post("/api/simular")
def calcular(caso: Caso):
    try:
        entradas = preparar(caso)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            r = simular(
                caso.omega, entradas, b=caso.b, alpha=caso.alpha, ciclos=caso.ciclos
            )
        r["escala"] = {
            k: 1.15 * max(abs(v[k]).max() for v in r["modelos"].values())
            for k in ["rho", "psi"]
        }
        for modelo in r["modelos"].values():
            if (
                not np.isfinite(modelo["rho"]).all()
                or not np.isfinite(modelo["norma_espacial"]).all()
            ):
                raise FloatingPointError()
            modelo.pop("estados")
            psi = modelo.pop("psi")
            modelo.update(real=psi.real, imag=psi.imag)
            for k, v in {
                **modelo["obs"],
                **modelo["energias"],
                "norma": modelo["norma_espacial"],
            }.items():
                modelo.setdefault("extremos", {})[k] = [v.min(), v.max()]
        for k in ["recurrencias", "fidelidades", "tabla_energia"]:
            r[k] = r[k].to_dict("list")
        r.update(
            entradas=entradas,
            omega=caso.omega,
            ciclos=caso.ciclos,
            b=caso.b,
            alpha=caso.alpha,
        )

        def serialize(v):
            if isinstance(v, np.ndarray):
                if not np.isfinite(v).all():
                    raise FloatingPointError()
                return np.ascontiguousarray(v)
            raise TypeError()

        return Response(
            orjson.dumps(r, option=orjson.OPT_SERIALIZE_NUMPY, default=serialize),
            media_type="application/json",
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (ArithmeticError, np.linalg.LinAlgError, TypeError) as exc:
        raise HTTPException(
            422, "No se pudo representar el resultado. Revisa las escalas numéricas."
        ) from exc


@app.get("/es.js")
def locale():
    js = (modules / "plotly.js-locales/es.js").read_text(encoding="utf8")
    return Response(
        "const module={};\n" + js + "\nPlotly.register(module.exports)",
        media_type="text/javascript",
    )


for url, folder in [
    ("plotly", "plotly.js-dist-min"),
    ("katex", "katex/dist"),
    ("icons", "lucide-static/font"),
]:
    app.mount("/" + url, StaticFiles(directory=modules / folder))
app.mount("/", StaticFiles(directory=root / "frontend", html=True))
