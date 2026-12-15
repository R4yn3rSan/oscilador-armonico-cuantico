# Inventario y plan previo

Las dos celdas ejecutables coinciden con el script salvo espacios de separación. No hay salidas guardadas. Conservar ambas fuentes y sus copias.

1. Sustituir pedir_float, pedir_entero, pedir_probabilidad e ingresar_datos por formulario y validación en Python. Coma decimal, ω positiva, al menos un n entero no negativo único, fase finita salvo cero automático, resto decimal antes de ordenar, b entero 3–15, α en [0,1), ciclos enteros 1–12 y repetición.
2. Extraer funcion_onda (recurrencia), tabla_recurrencias_armonicas (dos MCD), evolucion_h0, operadores_energia (Q ampliado), evolucion_h (eigh), promedio, energias_temporales, observables (nivel extra), fidelidad y simular hasta su retorno numérico. Conservar tolerancia 1e-9, dimensión 120, 900 posiciones, muestreo temporal y comparación de bases. Separar avisos de la consola.
3. Exponer por FastAPI series y tablas de estados, resumen, energías inicial/final/extremos, norma, desviaciones, retornos físicos y complejos y fidelidades kT.
4. Reconstruir las dos figuras iniciales con anotaciones y mostrar_evolucion en Plotly. Densidad con referencia inicial, partes real e imaginaria, posición, ambas dispersiones, producto y límite, energía H₁ y balance total. Marcas kT, punto y cursor, 91 cuadros en 12 s y repetición opcional.
5. Contrastar con fuentes intactas, probar API y navegador y documentar.

Limitaciones heredadas sin corregir. Potenciales impares no acotados, truncamiento de base y ventana espacial, muestreo finito y posible salida del régimen perturbativo. No inferir periodicidad de H.
