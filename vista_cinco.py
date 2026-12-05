import json
from fuentes_panel import DEMANDA_DEMO
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from motor_cinco import puntuar, explicar

CARPETA = Path(__file__).resolve().parent


def mostrar():
    st.title("Predicción de consumo a cinco días hábiles")
    st.caption("Naive Bayes gaussiano entrenado con solicitudes simuladas. Calendario del experimento: lunes a viernes.")
    modelo = json.loads((CARPETA / "modelo_cinco.json").read_text(encoding="utf-8"))
    archivo = st.file_uploader("Historial diario actualizado (CSV opcional)", type="csv")
    st.caption("Columnas: fecha (AAAA-MM-DD), id del catálogo experimental y solicitudes. Una fila por artículo y día; registra cero si confirmaste que no hubo solicitudes.")
    try:
        datos = pd.read_csv(archivo if archivo is not None else DEMANDA_DEMO, dtype={"id":str})
        datos["fecha"] = pd.to_datetime(datos["fecha"],format="%Y-%m-%d",errors="raise")
        datos["solicitudes"] = pd.to_numeric(datos["solicitudes"],errors="raise")
        if datos[["id","fecha","solicitudes"]].isna().any().any() or datos.duplicated(["id","fecha"]).any():
            raise ValueError("Revisa campos vacíos o pares artículo-fecha duplicados.")
        ids = sorted(set(datos.id) & set(modelo["limites"]),key=int)
        if not ids:
            raise ValueError("El archivo no contiene IDs de artículos conocidos por el modelo.")
        articulo = st.selectbox("ID de artículo",ids,index=ids.index("6") if "6" in ids else 0)
        serie = datos.loc[datos.id.eq(articulo)].set_index("fecha").solicitudes.sort_index()
        fechas = serie.index[(serie.index >= pd.Timestamp(modelo["inicio_prueba"])) & (serie.index.dayofweek < 5)]
        if fechas.empty:
            raise ValueError("Faltan fechas de decisión posteriores al periodo de ajuste y validación.")
        fecha = st.selectbox("Fecha de decisión",list(fechas),format_func=lambda d:d.strftime("%d-%m-%Y"))
        limite = modelo["limites"][articulo]
        p, ritmos = puntuar(serie,fecha,limite,modelo)
    except (ValueError,KeyError,UnicodeError) as error:
        st.warning(str(error)); return
    corte = modelo["corte"]
    dias = pd.bdate_range(start=fecha+pd.offsets.BDay(),periods=5)
    st.write(f"Periodo pronosticado: {dias[0]:%d-%m-%Y} al {dias[-1]:%d-%m-%Y}. Consumo alto si las solicitudes superan {limite:g} unidades.")
    a,b,c = st.columns(3)
    a.metric("Puntaje",f"{p:.2%}"); b.metric("Umbral de alerta",f"{corte:.2%}"); c.metric("Decisión","Alerta" if p>=corte else "Sin alerta")
    base,a5,a20 = explicar(ritmos,modelo)
    st.write(f"Desde una referencia de {base:.2%}, el ritmo reciente de 5 días aporta {a5*100:+.2f} puntos porcentuales y el de 20 días aporta {a20*100:+.2f}.")
    if st.checkbox("Comparar con lo observado después"):
        futuro = serie.reindex(dias)
        if futuro.isna().any() or not np.isfinite(futuro).all() or futuro.lt(0).any():
            st.info("Aún faltan datos válidos para evaluar los cinco días siguientes.")
        else:
            total = futuro.sum()
            resultado = {(True,True):"Alerta acertada",(True,False):"Falsa alerta",(False,True):"Consumo alto omitido",(False,False):"Sin alerta, decisión correcta"}
            st.write(f"Solicitudes posteriores: {total:g} unidades. {resultado[p>=corte,total>limite]}.")
