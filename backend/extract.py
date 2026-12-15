from pathlib import Path

source = next(Path("original").glob("*.py")).read_text(encoding="utf8")
core = source[: source.index("def mostrar_evolucion")]
core = "\n".join(
    line
    for line in core.splitlines()
    if "matplotlib" not in line and "IPython" not in line
)
body = source[
    source.index("def simular") : source.index("    if not mostrar: return salida")
]
body = (
    body.replace("mostrar=True", "avisos=None")
    .replace("    numeros=", "    if avisos is None: avisos=[]\n    numeros=")
    .replace("print(", "avisos.append(")
)
body += """    if comparar and np.max(abs(d['norma_espacial']-1))>1e-3:
        avisos.append('Parte de la densidad puede estar fuera del intervalo espacial mostrado.')
    salida.update(avisos=avisos, recurrencias=tabla_recurrencias_armonicas(activos,T,ciclos),
                  fundamental=base[0], rango=4*longitud, limite=hbar/2,
                  anotacion=[hbar*omega/2,longitud/np.sqrt(2),hbar/(longitud*np.sqrt(2))],
                  niveles=hbar*omega*(np.array(numeros)+.5), porcentajes=100*p,
                  cuadros=np.unique(np.linspace(0,len(tiempos)-1,min(91,len(tiempos)),dtype=int)),
                  duracion=DURACION_PANTALLA, razon=tiempos/T)
    return salida
"""
Path("backend/motor.py").write_text(core + "\n" + body, encoding="utf8")
