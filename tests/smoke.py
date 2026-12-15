"""Comprueba el servidor por HTTP, incluidos los recursos de npm."""
import json
import os
from urllib.request import Request, urlopen

base = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
for path in (
    "/", "/style.css", "/app.js", "/theory.html", "/es.js",
    "/plotly/plotly.min.js", "/icons/lucide.css", "/icons/lucide.woff2",
    "/katex/katex.min.js", "/katex/katex.min.css",
    "/katex/contrib/auto-render.min.js", "/katex/fonts/KaTeX_Main-Regular.woff2",
):
    with urlopen(base + path, timeout=120) as response:
        assert response.status == 200 and response.read(), path
        assert (response.headers.get_content_type() == "text/html") == path.endswith(("/", ".html")), path

for b in (None, 4):
    payload = dict(omega=1, ciclos=2, entradas=[dict(n=0, P=0.5), dict(n=1)],
                   b=b, alpha=0.005 if b else 0)
    request = Request(base + "/api/simular", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        result = json.load(response)
    assert set(result["modelos"]) == ({"H0", "H"} if b else {"H0"})
    for model in result["modelos"].values():
        assert len(model["rho"]) == len(result["tiempos"]) == 241
        assert len(model["real"][0]) == len(result["x"]) == 900
    del model, result
print("HTTP OK")
