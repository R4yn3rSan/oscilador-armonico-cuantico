# Oscilador armónico cuántico

Simulador educativo no relativista con FastAPI, NumPy, Plotly y KaTeX. La interfaz y la API se sirven desde el mismo dominio, sin registro ni credenciales. Entorno probado en Windows con Python 3.14.6, Node.js 24.18 y Edge. Desde la raíz del proyecto en PowerShell, para una instalación nueva ejecuta

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd ci
```

Para iniciar en esta carpeta ya preparada basta con ejecutar

```powershell
.venv\Scripts\python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Abre [el simulador](http://127.0.0.1:8000). Para detener un servidor de consola usa Ctrl+C. Las bibliotecas y fuentes se sirven localmente.

## Primera sesión

La página calcula un ejemplo editable con ω = 1, dos ciclos y tres niveles con pesos 50, 30 y 20 %. Las fases son 0, 1,2 y 2,4 rad respectivamente. Edita los porcentajes en orden de ingreso. La última fila recibe el resto antes de ordenar los resultados por n. Se admite coma decimal. Pulsa Simular tras cambiar parámetros. Los resultados visibles corresponden a la última ejecución completada.

Activa Con perturbación para comparar ambas evoluciones en una sola ejecución. El ejemplo propone b = 4 y α = 0,005. Revisa λ y los avisos. Usa las leyendas para aislar curvas, arrastra para ampliar, selecciona la herramienta de desplazamiento para explorar y usa la cámara para guardar PNG. El doble clic restaura la escala. La barra y los pasos manuales alcanzan todas las muestras. El modo Repetir vuelve al primer cuadro sin extender el intervalo físico.

## Verificación

```powershell
.venv\Scripts\python -m pytest -q
node tests/browser.cjs
```

La segunda prueba usa Edge en Windows y Chromium de Playwright en Linux. Requiere el servidor activo en el puerto 8000 o la variable BASE_URL. Guarda capturas en la raíz. El script y el cuaderno originales se mantienen en la raíz y en original/. Las pruebas ejecutan su código local de confianza sin lanzar la entrada interactiva final ni Matplotlib en pantalla.

Consulta la [auditoría previa](docs/auditoria.md) y el [informe de migración y pruebas](docs/informe.md).

## Instalación en Linux

Se utilizan Python 3.14.6 y Node.js 24.18.0 con npm. Ejecuta desde la raíz del repositorio. FastAPI carga las bibliotecas instaladas en node_modules al arrancar.

```bash
git clone https://github.com/R4yn3rSan/oscilador-armonico-cuantico.git
cd oscilador-armonico-cuantico
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python -m pytest -q
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Para el recorrido en Linux, abre una segunda terminal en el proyecto con el entorno activado y ejecuta

```bash
python tests/smoke.py
npx playwright install --with-deps chromium
node tests/browser.cjs
```

El flujo [Linux de GitHub Actions](https://github.com/R4yn3rSan/oscilador-armonico-cuantico/actions) instala las dependencias de producción, prueba los recursos estáticos y ambos modelos por HTTP y ejecuta el recorrido en Chromium con las herramientas de desarrollo.

## Despliegue gratuito en Render

1. Entra en [Render](https://dashboard.render.com/) y selecciona **New → Blueprint**. Vincula GitHub y selecciona el repositorio R4yn3rSan/oscilador-armonico-cuantico.
2. Usa la rama main y el archivo [render.yaml](render.yaml) en la raíz. Comprueba que aparece un único Web Service Python con plan Free. Aplica el Blueprint.
3. Cuando el servicio indique **Live**, abre la URL HTTPS asignada por Render. Esa es la dirección para compartir con los estudiantes. La primera carga tras un periodo de inactividad puede tardar mientras el servicio gratuito se reactiva.
4. Para verificar la publicación desde PowerShell, sustituye el dominio de ejemplo y ejecuta

```powershell
$env:BASE_URL = "https://nombre-asignado.onrender.com"
.venv\Scripts\python tests/smoke.py
node tests/browser.cjs
Remove-Item Env:BASE_URL
```

### Configuración equivalente para Web Service manual

Usa la raíz del repositorio y las versiones de Python y Node indicadas en render.yaml. Establece OPENBLAS_NUM_THREADS en 1. Render proporciona PORT. La comprobación de salud usa GET /.

```bash
python -m pip install -r requirements.txt && npm ci --omit=dev
```

```bash
python -m uvicorn backend.api:app --host 0.0.0.0 --port "$PORT" --workers 1
```

El módulo backend.api expone la instancia app. Un solo proceso reduce el consumo de memoria. Las respuestas de POST /api/simular incluyen todas las muestras y pueden ocupar decenas de MB. Para una clase, prueba con la concurrencia esperada antes de la sesión. Consulta la [especificación de Blueprint](https://render.com/docs/blueprint-spec) y los [límites gratuitos](https://render.com/docs/free).
