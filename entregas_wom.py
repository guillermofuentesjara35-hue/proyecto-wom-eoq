from fuentes_panel import archivo_mensual

import pandas as pd
import streamlit as st

MESES = {9: "Septiembre", 10: "Octubre", 11: "Noviembre"}


def evaluar(fila, mes):
    referencia = fila[[f"{i:02}-2026" for i in range(1, 7)]].astype(float)
    umbral = referencia.quantile(0.75)
    anterior = fila[f"{mes-1:02}-2026"]
    return umbral, anterior, anterior > umbral


def mostrar_entregas():
    st.subheader("Entregas mensuales por material")
    ruta, fuente = archivo_mensual()
    st.caption(f"{fuente} · 2026 · Regla de persistencia")
    tabla = pd.read_csv(ruta, dtype={"SKU": str}).set_index("SKU")
    sku = st.selectbox("Material de bodega", tabla.index, index=tabla.index.get_loc("113.154.0108") if "113.154.0108" in tabla.index else 0,
                       format_func=lambda k: f"{k} · {tabla.at[k, 'Material']}", key="entrega_sku")
    mes = st.selectbox("Mes a evaluar", list(MESES), format_func=MESES.get, key="entrega_mes")
    fila = tabla.loc[sku]
    umbral, anterior, alerta = evaluar(fila, mes)
    previo = {9: "agosto", 10: "septiembre", 11: "octubre"}[mes]
    st.metric("Decisión al cierre de " + previo, "Alerta de entrega alta" if alerta else "Sin alerta")
    relacion = "superó" if alerta else "no superó"
    st.write(f"La entrega de {previo} ({anterior:g}) {relacion} el percentil 75 de enero a junio ({umbral:g}).")
    if st.checkbox("Ver qué ocurrió en el mes pronosticado", key="entrega_revelar"):
        observado = fila[f"{mes:02}-2026"]
        st.metric("Entrega observada", f"{observado:g}")
        if mes == 11:
            st.info("Cierre de noviembre pendiente de confirmar.")
        else:
            resultados = {(True, True): "Alerta acertada", (True, False): "Falsa alerta",
                          (False, True): "Entrega alta omitida", (False, False): "Sin alerta, decisión correcta"}
            st.write(resultados[bool(alerta), bool(observado > umbral)])
