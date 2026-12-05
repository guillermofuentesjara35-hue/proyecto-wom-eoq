# Bodega WOM · Entrega de semana 9

Panel local de inventario, entregas por técnico y alertas de consumo a cinco días. Incluye el modelo Naive Bayes y la explicación de cada predicción.

## Abrir la aplicación en Windows

1. Instala Python 3.12 con el lanzador de Windows si es tu primera instalación. Clona el repositorio o descarga y extrae el ZIP completo.
2. Haz doble clic en **BodegaWOM.exe** (Windows x64). El lanzador abre **Abrir_bodega.cmd** en la carpeta del proyecto. También puedes abrir ese archivo CMD directamente.
3. La primera ejecución reutiliza el entorno local `.venv-1` o `.venv`, o crea uno nuevo. Necesita internet para instalar las dependencias que falten. La consola solicitará crear la primera cuenta y confirmar su contraseña. Al escribir la contraseña, la consola oculta los caracteres.
4. En el navegador escribe tu usuario y contraseña y pulsa **Ingresar**. El botón **Cerrar sesión** devuelve el panel a la pantalla de acceso. Para detener el servidor, usa **Ctrl+C** en la consola.

### Una cuenta por persona

Desde el mismo perfil de Windows que ejecuta el panel, abre **Crear_otro_usuario.cmd** una vez por persona. Ingresa un nombre único de 3 a 40 caracteres (letras sin tilde, números, punto, guion o guion bajo) y una contraseña de al menos 12 caracteres. Un usuario existente conserva su contraseña si intentas registrarlo de nuevo. Dos navegadores o ventanas privadas pueden mantener sesiones independientes en la misma instancia.

Las cuentas usan la base local de la versión anterior en `%LOCALAPPDATA%\WOMPanel\cuentas.sqlite3`. Todas acceden a la misma bodega. En otro perfil de Windows o en otro equipo, el panel usa la base de esa instalación. El ejecutable inicia el servicio en `127.0.0.1`. Los movimientos de técnicos se conservan por navegador y se pueden exportar a CSV.

### Datos y demostración

El repositorio público contiene el catálogo del piloto, el modelo y la serie diaria simulada. En **Predicción a 5 días**, selecciona el ID 6 y la fecha 02/09/2026. Deben aparecer un puntaje de 18,95 % y un umbral del 15 %. Al comparar con el resultado posterior aparecen ocho unidades y una falsa alerta.

**Técnicos y entregas** muestra técnicos identificados por código. **Tendencias** y **Alertas mensuales** usan cantidades ficticias cuando la instalación no tiene el archivo de bodega. Para recuperar tus datos desde el paquete anterior, copia estos dos archivos en tu instalación local. Git los excluye.

| Archivo del paquete anterior | Destino junto al ejecutable |
|---|---|
| `datos_locales/entregas_2026.csv` | `datos_locales/entregas_2026.csv` |
| `Tecnicos_y_entregas.html` | `datos_locales/Tecnicos_y_entregas.html` |

El modelo y sus parámetros están en `motor_cinco.py` y `modelo_cinco.json`. La navegación y las vistas están en `centro.py`, `vista_cinco.py`, `tendencias.py` y `catalogo_wom.py`. Para ejecutar con un entorno ya activado, usa `python -m pip install -r requirements-panel.txt`, luego `python acceso.py` y `python -m streamlit run app.py --server.address 127.0.0.1`.

## Experimentos de reposición y aprendizaje automático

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