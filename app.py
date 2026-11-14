import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from leer_inventario import cargar_inventario


st.set_page_config(page_title="Inventario WOM", page_icon="📦", layout="wide")

CARPETA = Path(__file__).resolve().parent / "resultados_eoq_wom"
HISTORIAL = CARPETA / "historial_reposicion.csv"
POLITICAS = CARPETA / "comparacion_politicas_SIMULADA.csv"
ALERTAS = CARPETA / "predicciones_ML_SIMULADAS.csv"


def guardar_registro(registro):
    """Agregar una consulta al CSV existente usando el mismo formato que la consola."""
    nuevo = not HISTORIAL.exists() or HISTORIAL.stat().st_size == 0
    campos = list(registro)

    if not nuevo:
        with HISTORIAL.open("r", encoding="utf-8-sig", newline="") as archivo:
            encabezado = next(csv.reader(archivo, delimiter=";"), [])
        if encabezado != campos:
            raise ValueError("Las columnas del historial existente son diferentes.")

    with HISTORIAL.open("a", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos, delimiter=";")
        if nuevo:
            escritor.writeheader()
        escritor.writerow(registro)


def mostrar_catalogo(inventario):
    st.subheader("Buscar artículos")
    texto = st.text_input(
        "Nombre, SKU o ID", placeholder="Ejemplo: guante, alicate o 58"
    ).strip()
    solo_eoq = st.checkbox("Mostrar únicamente artículos con cálculo EOQ")
    vista = inventario

    if texto:
        nombre = vista["articulo"].str.contains(texto, case=False, na=False, regex=False)
        sku = vista["sku"].str.contains(texto, case=False, na=False, regex=False)
        identificador = vista["id"].astype(str).eq(texto)
        vista = vista[nombre | sku | identificador]

    if solo_eoq:
        vista = vista[vista["cantidad_optima"].notna()]

    st.write(f"Artículos encontrados: **{len(vista)}**")
    if vista.empty:
        st.info("No hay artículos que coincidan con los filtros.")
        return

    nombres = {
        "id": "ID",
        "sku": "SKU",
        "articulo": "Artículo",
        "unidad": "Unidad",
        "precio_referencia_clp": "Precio referencial CLP",
        "cantidad_optima": "Cantidad EOQ simulada",
        "stock_seguridad": "Stock de seguridad simulado",
        "punto_reorden": "Punto de reorden simulado",
        "costo_anual_modelado_clp": "Costo anual modelado CLP",
    }
    tabla = vista[list(nombres)].copy()
    for campo in ["cantidad_optima", "stock_seguridad", "punto_reorden"]:
        tabla[campo] = tabla[campo].astype("Int64")

    st.dataframe(tabla.rename(columns=nombres), hide_index=True, width="stretch")
    st.caption("Los campos EOQ vacíos corresponden a artículos fuera del piloto.")


def mostrar_reposicion(inventario):
    st.subheader("Evaluar reposición")
    piloto = inventario.dropna(subset=["cantidad_optima"]).set_index("id")
    if piloto.empty:
        st.info("No hay artículos con cálculo EOQ.")
        return

    articulo_id = st.selectbox(
        "Selecciona un artículo",
        options=piloto.index.tolist(),
        format_func=lambda i: f"{i} — {piloto.at[i, 'articulo']}",
        key="articulo_reposicion",
    )
    articulo = piloto.loc[articulo_id]
    punto = int(articulo["punto_reorden"])
    lote = int(articulo["cantidad_optima"])

    st.write(f"**Unidad del catálogo:** {articulo['unidad']}")
    c1, c2 = st.columns(2)
    c1.metric("Punto de reorden simulado", punto)
    c2.metric("Cantidad EOQ simulada", lote)

    st.info(
        "Ingresa el stock utilizable antes de descontar lo comprometido. "
        "Excluye las unidades vencidas, dañadas o pendientes de revisión."
    )

    with st.form(f"reposicion_{articulo_id}"):
        disponible = st.number_input("Cantidad disponible", min_value=0, step=1)
        transito = st.number_input(
            "Cantidad en tránsito", min_value=0, step=1,
            help="Pedidos pendientes de recibir.",
        )
        comprometido = st.number_input(
            "Cantidad comprometida", min_value=0, step=1,
            help="Cantidades reservadas o pendientes de entregar.",
        )
        enviar = st.form_submit_button("Evaluar y guardar consulta")

    if enviar:
        posicion = disponible + transito - comprometido
        estado = (
            "REVISAR REPOSICIÓN" if posicion <= punto
            else "SOBRE EL PUNTO DE REORDEN"
        )

        # Conservar los nombres y el orden de las columnas del historial.
        registro = {
            "fecha_hora": datetime.now().astimezone().isoformat(timespec="seconds"),
            "id": int(articulo_id),
            "articulo": articulo["articulo"],
            "unidad": articulo["unidad"],
            "disponible": int(disponible),
            "en_transito": int(transito),
            "comprometido": int(comprometido),
            "posicion_inventario": int(posicion),
            "punto_reorden_simulado": punto,
            "cantidad_eoq_simulada": lote,
            "estado": estado,
            "origen_cantidades": "Ingreso manual sin verificar",
            "base_evaluacion": "EOQ sin descuento con demanda simulada",
        }

        error_guardado = ""
        try:
            guardar_registro(registro)
        except (OSError, ValueError, csv.Error) as error:
            error_guardado = str(error)

        st.session_state["ultima_reposicion"] = (registro, error_guardado)

    ultima = st.session_state.get("ultima_reposicion")
    if ultima and ultima[0]["id"] == articulo_id:
        registro, error_guardado = ultima
        st.markdown("**Última evaluación enviada**")
        st.caption(registro["fecha_hora"])
        st.write(
            f"Posición de inventario: {registro['disponible']} + "
            f"{registro['en_transito']} − {registro['comprometido']} "
            f"= **{registro['posicion_inventario']}**."
        )
        if registro["estado"] == "REVISAR REPOSICIÓN":
            st.warning(f"REVISAR REPOSICIÓN. Lote EOQ simulado: {lote} unidades.")
        else:
            st.success("SOBRE EL PUNTO DE REORDEN.")

        if error_guardado:
            st.error(f"Se calculó la posición, pero falló el guardado: {error_guardado}")
        else:
            st.success("Consulta guardada en el historial.")

    st.caption("Cada envío guarda una evaluación. Las existencias se gestionan por separado.")


def mostrar_historial():
    st.subheader("Historial de consultas de reposición")
    st.button("Actualizar historial", key="actualizar_historial")

    if not HISTORIAL.is_file():
        st.info("Realiza una evaluación de reposición para iniciar el historial.")
        return

    try:
        historial = pd.read_csv(HISTORIAL, sep=";", encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        st.info("El historial está vacío.")
        return

    if historial.empty:
        st.info("Todavía no hay consultas registradas.")
        return

    recientes = historial.iloc[::-1]
    st.write(f"Consultas registradas: **{len(historial)}**")
    st.dataframe(recientes, hide_index=True, width="stretch")
    st.download_button(
        "Descargar historial CSV",
        data=recientes.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="historial_reposicion_WOM.csv",
        mime="text/csv",
        key="descargar_historial",
    )


def mostrar_politicas():
    st.subheader("Comparación de costos anuales")
    st.caption("Demanda simulada y precios referenciales. Los descuentos son hipotéticos.")

    datos = pd.read_csv(POLITICAS, encoding="utf-8-sig")
    if datos.empty:
        st.info("No hay políticas para comparar.")
        return

    productos = datos.drop_duplicates("id").set_index("id")["articulo"]
    elegido = st.selectbox(
        "Artículo para comparar",
        options=productos.index.tolist(),
        format_func=lambda i: f"{i} — {productos.at[i]}",
        key="articulo_comparacion",
    )
    detalle = datos.loc[datos["id"].eq(elegido)].copy()

    nombres = {
        "politica": "Política",
        "q": "Cantidad por pedido",
        "stock_seguridad": "Stock de seguridad",
        "punto_reorden": "Punto de reorden",
        "costo_total": "Costo anual modelado CLP",
    }
    tabla = detalle[list(nombres)].rename(columns=nombres)
    st.bar_chart(tabla.set_index("Política")[["Costo anual modelado CLP"]])
    st.dataframe(tabla, hide_index=True, width="stretch")

    costos = detalle.set_index("politica")["costo_total"]
    if "Referencia 20 días" in costos and "EOQ sin descuento" in costos:
        base = float(costos["Referencia 20 días"])
        diferencia = base - float(costos["EOQ sin descuento"])
        valor_clp = f"{diferencia:,.2f}".translate(str.maketrans(",.", ".,"))
        st.metric("Reducción modelada con EOQ sin descuento", f"{valor_clp} CLP")
        if base > 0:
            st.caption(f"Equivale al {100 * diferencia / base:.2f} % del costo de referencia.")


def mostrar_alertas(inventario):
    st.subheader("Alertas de consumo alto")
    st.caption(
        "Evaluación histórica de Naive Bayes con demanda simulada. Cada fila "
        "corresponde a un artículo y una fecha de decisión. El modelo estima "
        "la probabilidad de consumo alto durante los cinco días hábiles siguientes."
    )

    if not ALERTAS.is_file():
        st.info(
            "Ejecuta la celda de exportación en WOM_ML_balanceo.ipynb. "
            "El archivo esperado es resultados_eoq_wom/predicciones_ML_SIMULADAS.csv."
        )
        return

    datos = pd.read_csv(ALERTAS, encoding="utf-8-sig")
    requeridas = {
        "fecha_decision", "id", "resultado", "probabilidad_consumo_alto",
        "umbral_alerta", "consumo_observado_5_dias", "umbral_consumo_unidades",
        "alerta_emitida", "consumo_alto_observado",
    }
    faltantes = requeridas.difference(datos.columns)
    if faltantes:
        st.error("Faltan columnas en el CSV de predicciones: " + ", ".join(sorted(faltantes)))
        return
    if datos.empty:
        st.info("El archivo de predicciones está vacío.")
        return

    datos["fecha_decision"] = pd.to_datetime(
        datos["fecha_decision"], format="%Y-%m-%d", errors="raise"
    ).dt.date

    nombres = inventario.set_index("id")["articulo"].to_dict()
    f1, f2, f3 = st.columns(3)

    articulo_id = f1.selectbox(
        "Artículo",
        options=[None] + sorted(datos["id"].unique().tolist()),
        format_func=lambda i: "Todos" if i is None else f"{i} — {nombres.get(i, '')}",
        key="ml_articulo",
    )
    fecha = f2.selectbox(
        "Fecha de decisión",
        options=[None] + sorted(datos["fecha_decision"].unique().tolist()),
        format_func=lambda f: "Todas" if f is None else f.strftime("%d-%m-%Y"),
        key="ml_fecha",
    )
    resultado = f3.selectbox(
        "Resultado",
        options=["Todos"] + sorted(datos["resultado"].unique().tolist()),
        key="ml_resultado",
    )

    vista = datos
    if articulo_id is not None:
        vista = vista[vista["id"].eq(articulo_id)]
    if fecha is not None:
        vista = vista[vista["fecha_decision"].eq(fecha)]
    if resultado != "Todos":
        vista = vista[vista["resultado"].eq(resultado)]

    if vista.empty:
        st.info("No hay decisiones que coincidan con los filtros.")
        return

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Decisiones", len(vista))
    m2.metric("Alertas emitidas", int(vista["alerta_emitida"].sum()))
    m3.metric("Falsas alertas", int(vista["resultado"].eq("Falsa alerta").sum()))
    m4.metric("Casos altos omitidos", int(vista["resultado"].eq("Caso alto omitido").sum()))

    tabla = vista.sort_values(["fecha_decision", "id"]).copy()
    tabla["probabilidad_pct"] = (100 * tabla["probabilidad_consumo_alto"]).round(2)

    columnas = {
        "fecha_decision": "Fecha de decisión",
        "id": "ID",
        "probabilidad_pct": "Probabilidad (%)",
        "consumo_observado_5_dias": "Consumo posterior (unidades)",
        "resultado": "Resultado",
    }
    st.dataframe(
        tabla[list(columnas)].rename(columns=columnas),
        hide_index=True,
        width="stretch",
    )

    if len(vista) == 1:
        caso = vista.iloc[0]
        probabilidad = float(caso["probabilidad_consumo_alto"])
        corte = float(caso["umbral_alerta"])
        consumo = float(caso["consumo_observado_5_dias"])
        limite = float(caso["umbral_consumo_unidades"])

        st.markdown("**Explicación de la decisión**")
        if int(caso["alerta_emitida"]) == 1:
            st.write(
                f"El modelo emitió una alerta. La probabilidad estimada fue "
                f"{probabilidad:.2%} y el umbral para alertar era {corte:.2%}."
            )
        else:
            st.write(
                f"La probabilidad estimada fue {probabilidad:.2%}, "
                f"inferior al umbral de alerta de {corte:.2%}."
            )

        st.write(
            f"En los cinco días hábiles siguientes se observaron **{consumo:g} unidades**. "
            f"El consumo se clasificaba como alto si superaba **{limite:g} unidades**. "
            f"Resultado: **{caso['resultado']}**."
        )


# Cargar el catálogo una vez por ejecución y presentar las cinco pestañas.
st.title("📦 Inventario WOM")
st.caption("Prototipo académico de inventario, reposición y alertas de consumo.")
st.info("Precios referenciales en CLP. Los cálculos EOQ y de consumo utilizan demanda simulada.")

try:
    inventario = cargar_inventario(CARPETA)
except (OSError, ValueError, KeyError) as error:
    st.error(f"No se pudo cargar el inventario: {error}")
    st.stop()

c1, c2 = st.columns(2)
c1.metric("Registros del catálogo", len(inventario))
c2.metric("Artículos con EOQ simulado", int(inventario["cantidad_optima"].notna().sum()))

catalogo, reposicion, historial, comparacion, alertas = st.tabs([
    "Catálogo y EOQ",
    "Evaluar reposición",
    "Historial de consultas",
    "Comparar políticas",
    "Alertas de consumo",
])

with catalogo:
    mostrar_catalogo(inventario)

with reposicion:
    mostrar_reposicion(inventario)

with historial:
    try:
        mostrar_historial()
    except (OSError, ValueError, KeyError) as error:
        st.error(f"No se pudo leer el historial: {error}")

with comparacion:
    try:
        mostrar_politicas()
    except (OSError, ValueError, KeyError) as error:
        st.error(f"No se pudo leer la comparación de políticas: {error}")

with alertas:
    try:
        mostrar_alertas(inventario)
    except (OSError, ValueError, KeyError) as error:
        st.error(f"No se pudieron leer las predicciones: {error}")