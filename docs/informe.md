# Informe de migración y validación

## Trazabilidad

| Función de origen | Implementación web | Estado y evidencia |
|---|---|---|
| pedir_float, pedir_entero, pedir_probabilidad e ingresar_datos | Configuración y preparar en backend/api.py. Coma, duplicados, fase cero, resto Decimal, orden y límites | Implementado. test_console, test_invalid y edición en Edge |
| simular, selección y comparación | POST /api/simular y backend/motor.py. Mismo vector inicial, ω, ciclos, b, α y λ | Implementado. test_comparison en siete casos |
| funcion_onda y base espacial | Recurrencia original en 900 puntos. Estado fundamental con E₀, Δx y Δp, superposición inicial sombreada | Implementado. Comparación de ψ₀, ψ y ρ, recuento de gráficos en Edge |
| operadores_energia, evolucion_h0 y evolucion_h | H₀ diagonal, potencia de Q ampliada, diagonalización de H y rama α cero | Implementado. Coeficientes complejos en cada instante contra ambas fuentes |
| observables, promedio y energias_temporales | Operadores X y P con nivel adicional, medias, dispersiones, producto y tres energías | Implementado. Comparación de todas las series y conservación |
| mostrar_evolucion, densidad y onda | Plotly con referencia t = 0 y componentes real e imaginaria. H₀ discontinua en comparación | Implementado. Revisión visual y prueba de zoom y PNG |
| Posición, Δx, Δp, producto y energía perturbativa | Curvas con marcas kT y puntos móviles, límite ℏ/2, cero de H₁ y balance total | Implementado. Series numéricas comparadas y cursores sincronizados en Edge |
| actualizar y FuncAnimation | Reloj global, 91 cuadros en 12 segundos nominales a 1×, pasos por muestra, pausa, reinicio, velocidad y bucle | Implementado. Pruebas de reproducción, pasos, reinicio, velocidad, barra y parada sin bucle |
| Estados y resumen | Tarjetas, parámetros, niveles, porcentajes, fases, valores iniciales, actuales y extremos | Implementado. Entradas contrastadas y series verificadas |
| tabla_energia | Energías iniciales, actuales, finales y extremos sobre el estado evolucionado. Referencia H₀ independiente | Implementado. Comparación completa con DataFrame |
| tabla_recurrencias_armonicas y fidelidad | Retornos físicos y complejos de H₀, F(kT) para cada modelo | Implementado. Comparación de tablas, series, signo armónico y ciclos |
| Diagnósticos y avisos | Integral espacial, deriva energética, ampliación de base, α grande y potencial impar | Implementado. test_warnings, norma y errores frente al original |
| Fundamentos y diseño adaptable | HTML, KaTeX, CSS e iconos locales | Implementado. Edge a 1440, 900 y 390 px. Capturas de escritorio y móvil, comprobación del ancho en tableta |

## Método y alcance

25 pruebas de Python aprobadas y recorrido Playwright en Edge aprobado. test_sources compara SHA-256 de los archivos de raíz con las copias y el contenido ejecutable de ambas fuentes. Se ejecutaron las funciones del cuaderno localmente en Python. La presentación de Colab se sustituyó por la web.

En todos los casos comparativos ω = 1,3, n = (0,1,2), P = (0,5 / 0,3 / 0,2) y fases (0 / 1,2 / 2,4) rad. Cada fila se ejecutó contra el script y el cuaderno con las mismas entradas.

| b | α | Ciclos | Comparación |
|---|---|---|---|
| Sin perturbación | 0 | 1 y 12 | Aprobada |
| 4 | 0 | 3 | Aprobada, ambas evoluciones coinciden |
| 3 | 0,002 | 2 | Aprobada |
| 4 | 0,005 | 3 | Aprobada |
| 5 | 0,0001 | 4 | Aprobada |
| 6 | 0,0001 | 5 | Aprobada |

Se exige diferencia absoluta ≤ 10⁻¹² + 10⁻¹¹ × |referencia|. El término absoluto protege los ceros y el relativo deja margen para redondeos acumulados en productos, diagonalización y serialización en doble precisión. Para Heisenberg se admite 10⁻¹² bajo 0,5. Se comprueban las series completas, incluida la integral espacial unitaria y la energía total constante en estos casos. El contraste comprueba fidelidad de la migración, sin constituir una validación física independiente ni cubrir todas las combinaciones de parámetros.

## Interpretación y límites heredados

Se mantienen m = ℏ = 1, T = 2π/ω y λ = αω^(1+b/2). La referencia evoluciona con H₀. El estado perturbado evoluciona con H y sobre él se evalúan H₀, H₁ y H. Las dos primeras contribuciones pueden intercambiar energía. El máximo de la desviación de la tercera se calcula respecto a su valor inicial.

Se conserva la dimensión máxima 120 y la ampliación de max(8,b) niveles para el diagnóstico. Diferencias mayores de 0,001 y 0,05 activan avisos sucesivos. Se advierte para α ≥ 0,3, potencia impar con α positivo y desviación espacial superior a 0,001 en modo perturbado. Incluso una energía bien conservada puede coexistir con dependencia de la base. El caso b = 3 y α = 0,3 activa los avisos de inestabilidad en las pruebas. No se introdujeron términos estabilizadores ni correcciones científicas.

La malla usa min(120,max(30,360 // ciclos)) intervalos por periodo. Los extremos son muestrales. Los dos MCD armónicos distinguen retorno hasta fase global y retorno de la función compleja. La tabla perturbada solo mide fidelidad en kT. Las pruebas de escritorio y móvil usan el mismo navegador con ventanas simuladas.

## Contrato local

El cuerpo JSON usa omega, ciclos, entradas con n, P en fracción y fase en radianes, b entero opcional y alpha. La última P puede omitirse. La repetición pertenece al navegador. Ejemplo

```json
{"omega":1,"ciclos":2,"b":4,"alpha":0.005,"entradas":[{"n":0,"P":"0.5"},{"n":1,"fase":1.2}]}
```

La respuesta contiene tiempos, x, modelos H0 y opcionalmente H, tablas, avisos y escalas. real, imag y rho se indexan por tiempo y luego por posición. Los coeficientes de base se conservan dentro del motor. Los errores de entrada devuelven HTTP 422. El motor no importa FastAPI ni Plotly. Un futuro modelo podrá tener su propio módulo sin alterar este núcleo.
