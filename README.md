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
