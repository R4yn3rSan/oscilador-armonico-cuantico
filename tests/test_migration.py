from pathlib import Path
import json
import hashlib
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.api import app
from backend.motor import simular

client = TestClient(app)
folder = Path("original")
script = next(folder.glob("*.py")).read_text(encoding="utf8")
notebook = json.loads(next(folder.glob("*.ipynb")).read_text(encoding="utf8"))
cells = "\n".join(
    "".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"
)
sources = []
for source in [script, cells]:
    ns = {}
    exec(source.split("resultado=simular")[0], ns)
    sources.append(ns)


def test_sources():
    for file in folder.glob("Oscilador*"):
        assert (
            hashlib.sha256(file.read_bytes()).digest()
            == hashlib.sha256(Path(file.name).read_bytes()).digest()
        )
    assert script.split() == cells.split()


def same(a, b):
    np.testing.assert_allclose(a, b, rtol=1e-11, atol=1e-12, equal_nan=False)


@pytest.mark.parametrize(
    "b,alpha,cycles",
    [
        (None, 0, 1),
        (None, 0, 12),
        (4, 0, 3),
        (3, 0.002, 2),
        (4, 0.005, 3),
        (5, 0.0001, 4),
        (6, 0.0001, 5),
    ],
)
def test_comparison(b, alpha, cycles):
    entries = [
        dict(n=0, P=0.5, fase=0),
        dict(n=1, P=0.3, fase=1.2),
        dict(n=2, P=0.2, fase=2.4),
    ]
    args = dict(omega=1.3, entradas=entries, b=b, alpha=alpha, ciclos=cycles)
    result = simular(**args)
    response = client.post("/api/simular", json=args)
    assert response.status_code == 200
    web = json.loads(response.content)
    for ns in sources:
        ref = ns["simular"](**args, mostrar=False)
        for key in ["x", "tiempos", "T", "lambda_val", "norma", "error_energia"] + (
            ["error_base"] if b else []
        ):
            same(web[key], ref[key])
        same(web["fundamental"], ns["funcion_onda"](0, ref["x"], args["omega"]))
        assert web["recurrencias"] == ns["tabla_recurrencias_armonicas"](
            [0, 1, 2], ref["T"], cycles
        ).to_dict("list")
        for table in ["fidelidades", "tabla_energia"]:
            for col in ref[table]:
                if col == "Magnitud":
                    assert web[table][col] == ref[table][col].tolist()
                else:
                    same(web[table][col], ref[table][col])
        for key, original in ref["modelos"].items():
            model = web["modelos"][key]
            same(result["modelos"][key]["estados"], original["estados"])
            same(
                np.array(model["real"]) + 1j * np.array(model["imag"]), original["psi"]
            )
            for field in ["rho", "fidelidad", "norma_espacial"]:
                same(model[field], original[field])
            for field in ["obs", "energias"]:
                for prop, values in original[field].items():
                    same(model[field][prop], values)
            same(model["norma_espacial"], 1)
            same(model["energias"]["H"], model["energias"]["H"][0])
            assert min(model["obs"]["producto"]) >= 0.5 - 1e-12
        same(web["fidelidades"]["F(kT) sin perturbación"], 1)
        psi = result["modelos"]["H0"]["psi"]
        same(psi[-1], (-1) ** cycles * psi[0])
        if b:
            other = result["modelos"]["H"]["psi"]
            same(psi[0], other[0])
            if not alpha:
                same(psi, other)
            else:
                assert np.max(abs(psi - other)) > 1e-6


def test_console():
    with patch(
        "builtins.input",
        side_effect=["1", "1,2", "3", "2", "0,3", "-1", "0", "0,6", "1", "2", "1", "s"],
    ):
        case = sources[0]["ingresar_datos"]()
    response = client.post(
        "/api/simular",
        json=dict(
            omega=1.2,
            ciclos=1,
            entradas=[
                dict(n=2, P="0.3", fase=-1),
                dict(n=0, P="0.6", fase=8),
                dict(n=1, fase=2),
            ],
        ),
    )
    assert response.json()["entradas"] == case["entradas"]


@pytest.mark.parametrize(
    "invalid",
    [
        dict(omega=0),
        dict(ciclos=13),
        dict(ciclos=0),
        dict(b=2),
        dict(b=16),
        dict(b=3.5),
        dict(alpha=1),
        dict(alpha=-0.1),
        dict(entradas=[]),
        dict(entradas=[dict(n=-1)]),
        dict(entradas=[dict(n=119)]),
        dict(entradas=[dict(n=2, P=0.5), dict(n=2)]),
        dict(entradas=[dict(n=2, P=0.9), dict(n=1, P=0.2), dict(n=0)]),
        dict(entradas=[dict(n=0, P=0.8)]),
        dict(entradas=[dict(n=0, fase="NaN")]),
    ],
)
def test_invalid(invalid):
    case = dict(omega=1, ciclos=1, entradas=[dict(n=0)])
    assert client.post("/api/simular", json=case | invalid).status_code == 422


def test_warnings():
    result = simular(1, [dict(n=0, P=1, fase=0)], b=3, alpha=0.3)
    assert result["error_base"] > 0.05
    for text in ["impar", "sensibilidad", "no son estables", "régimen"]:
        assert any(text in warning for warning in result["avisos"])
