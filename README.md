# Inventario WOM · Optimización EOQ

Prototipo académico para consultar 110 registros de herramientas y elementos de protección personal (EPP) y evaluar la reposición de 10 artículos de consumo. El modelo EOQ calcula la cantidad económica por pedido. El punto de reorden indica cuándo revisar una reposición.

## Ejecutar en Windows

Abre la carpeta Proyecto_WOM en Visual Studio Code. En la carpeta principal deben estar `app.py`, `leer_inventario.py` y `WOM_optimizacion_EOQ.ipynb`. Ejecuta los comandos desde la terminal PowerShell de esa carpeta.

Si preparas el proyecto por primera vez, crea el entorno e instala las dependencias.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install pandas numpy matplotlib ipykernel streamlit
```

Para generar los datos, abre el notebook en VS Code, elige el kernel de `.venv` y ejecuta todas las celdas. La aplicación lee `catalogo_precios_referenciales.csv` y `comparacion_politicas_SIMULADA.csv` desde `resultados_eoq_wom`. Si ya tienes el entorno y esos archivos, inicia directamente la aplicación.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre la dirección **Local URL** que aparece en la terminal. Para detener la aplicación presiona **Ctrl + C**. También puedes usar el menú de consola ejecutando `.\.venv\Scripts\python.exe .\leer_inventario.py`.

## Funciones de la aplicación

| Pestaña | Qué permite hacer |
|---|---|
| Catálogo y EOQ | Buscar por nombre, SKU o ID y filtrar los artículos del piloto. |
| Evaluar reposición | Ingresar unidades disponibles, en tránsito y comprometidas. Evaluar y guardar agrega una consulta al historial. |
| Historial de consultas | Revisar las evaluaciones recientes y descargar el historial completo en CSV para Excel. |
| Comparar políticas | Comparar el costo anual de una política de referencia de 20 días, del EOQ sin descuento y del EOQ con descuento hipotético. |

## Ejemplo de reposición

Selecciona el artículo **58** e ingresa **30** unidades disponibles, **10** en tránsito y **5** comprometidas. El disponible corresponde a las unidades utilizables antes de descontar las reservas. Excluye unidades dañadas, vencidas o pendientes de revisión.

La posición de inventario es **30 + 10 − 5 = 35 unidades**. Como 35 es menor o igual al punto de reorden de **47**, el resultado esperado es **REVISAR REPOSICIÓN**, con un lote simulado de **337 unidades por pedido**. Con una posición de 47 también se activa la revisión. Con 48 queda sobre el umbral.

Después de guardar, revisa la fila en **Historial de consultas**. El archivo local es `resultados_eoq_wom/historial_reposicion.csv` y cada envío agrega una fila. La descarga para Excel usa punto y coma como separador y codificación UTF-8 con BOM.

## Interpretación del piloto

Los precios son referenciales en pesos chilenos. La demanda diaria es simulada y los descuentos por volumen son hipotéticos. El costo anual modelado suma compras, emisión de pedidos y mantenimiento del inventario. Para el artículo 58, la referencia cuesta 1.366.585,00 CLP y el EOQ sin descuento cuesta 1.312.265,89 CLP. La diferencia de 54.319,11 CLP corresponde al escenario simulado.

Las consultas registran cantidades ingresadas manualmente. La operación de guardado escribe el historial. La gestión de órdenes de compra y movimientos de bodega queda fuera del alcance del prototipo.


## Modelos de consumo alto

El proyecto estima si el consumo acumulado de un artículo durante los
próximos cinco días hábiles superará su umbral histórico. Ese umbral
corresponde al percentil 75 del artículo, calculado con los datos de
entrenamiento. Los experimentos utilizan demanda simulada de 10 artículos.

| Notebook | Experimento |
|---|---|
| `WOM_ML_consumo_alto.ipynb` | Compara regresión logística, árbol de decisión y Naive Bayes con una regla de persistencia. |
| `WOM_DL_consumo_alto.ipynb` | Compara redes densas, convolucionales y recurrentes. Evalúa el refinamiento de la RNN de 8 a 16 unidades. |
| `WOM_ML_balanceo.ipynb` | Compara tres estrategias de balanceo, explica una predicción y exporta los resultados del período de prueba. |

### Reproducir las alertas en Windows

1. Desde la terminal de `Proyecto_WOM`, instala la dependencia adicional con
   `.\.venv\Scripts\python.exe -m pip install scikit-learn`.
2. Ejecuta `WOM_optimizacion_EOQ.ipynb` para generar el archivo
   `resultados_eoq_wom/demanda_SIMULADA.csv`.
3. Abre `WOM_ML_balanceo.ipynb`, selecciona el kernel `.venv` y pulsa
   **Ejecutar todo**. La última celda de exportación genera
   `resultados_eoq_wom/predicciones_ML_SIMULADAS.csv`.
4. Ejecuta `.\.venv\Scripts\python.exe -m streamlit run app.py`
   y abre la pestaña **Alertas de consumo**.

### Interpretar la pestaña «Alertas de consumo»

La pestaña presenta una evaluación histórica de Naive Bayes sin balanceo.
Permite filtrar por artículo, fecha y resultado. El umbral de probabilidad
para emitir una alerta es 0,15, seleccionado en validación.

En las 470 decisiones de prueba, el modelo emitió 403 alertas:
64 acertadas y 339 falsas. De los 69 casos de consumo alto, detectó
64 y omitió 5. Su precisión fue del 15,9 % y su recall del 92,8 %.

Para examinar una decisión, selecciona el artículo 6 y la fecha
02-09-2026. La probabilidad estimada fue del 18,95 %, suficiente para
emitir una alerta. El consumo posterior fue de 8 unidades y el umbral
de consumo alto del artículo era de 13 unidades. El caso quedó
registrado como falsa alerta.