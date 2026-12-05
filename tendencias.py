from fuentes_panel import DEMANDA_DEMO, archivo_mensual
import pandas as pd
import streamlit as st

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov"]
COLOR = "#59dac3"


def datos_mensuales():
    base = pd.read_csv(archivo_mensual()[0], dtype={"SKU":str})
    tabla = base.melt(id_vars=["SKU","Material"],var_name="Periodo",value_name="Entregado")
    tabla["Mes"] = pd.to_datetime(tabla.Periodo,format="%m-%Y").dt.month
    tabla["Mes de entrega"] = tabla.Mes.map(dict(enumerate(MESES,1)))
    return tabla.sort_values(["SKU","Mes"])


def dibujar(tabla, spec):
    spec.update({"background":"#151b28","height":270,"padding":{"top":12,"right":12,"bottom":12,"left":12},
                 "config":{"view":{"stroke":None},
                           "axis":{"labelColor":"#ccd8e9","titleColor":"#e8f2ff","gridColor":"#30394b","domainColor":"#546279"},
                           "legend":{"labelColor":"#e8f2ff","titleColor":"#e8f2ff"}}})
    st.vega_lite_chart(tabla,spec=spec,use_container_width=True,theme=None)


def mostrar():
    st.title("Tendencias de bodega")
    fuente=st.radio("Análisis",["Entregas mensuales","Velas semanales · solicitudes simuladas"],horizontal=True)
    if fuente.startswith("Velas"):
        mostrar_velas()
        return
    st.caption(f"{archivo_mensual()[1]} · enero a noviembre de 2026. El registro de noviembre puede ser parcial.")
    datos = datos_mensuales()
    nombres = datos.drop_duplicates("SKU").set_index("SKU").Material.to_dict()
    izq,der = st.columns([2,1])
    sku = izq.selectbox("Material",list(nombres),format_func=lambda k:f"{k} · {nombres[k]}")
    inicio,fin = der.slider("Meses de 2026",1,11,(1,10))
    serie = datos.loc[datos.SKU.eq(sku) & datos.Mes.between(inicio,fin)].copy()
    ultimo = serie.iloc[-1]
    previo = datos.loc[datos.SKU.eq(sku) & datos.Mes.eq(fin-1),"Entregado"]
    diferencia = int(ultimo.Entregado-previo.iloc[0]) if len(previo) else None
    c1,c2,c3=st.columns(3)
    c1.metric(f"Entregado en {MESES[fin-1]}",f"{int(ultimo.Entregado):,}".replace(",","."))
    c2.metric("Cambio frente al mes anterior",f"{diferencia:+,}".replace(",",".") if diferencia is not None else "Sin referencia")
    c3.metric("Mes de mayor entrega",serie.loc[serie.Entregado.idxmax(),"Mes de entrega"] if serie.Entregado.max()>0 else "Sin entregas")
    st.subheader("¿Cuánto se entregó cada mes?")
    forma=st.radio("Vista",["Tendencia","Barras"],horizontal=True)
    eje={"field":"Mes de entrega","type":"ordinal","sort":MESES[inicio-1:fin],"title":None}
    dibujar(serie,{"mark":{"type":"line","point":True,"color":COLOR} if forma=="Tendencia" else {"type":"bar","color":COLOR},
                   "encoding":{"x":eje,"y":{"field":"Entregado","type":"quantitative","title":"Cantidad del material"},
                               "tooltip":[{"field":"Mes de entrega"},{"field":"SKU"},{"field":"Entregado","type":"quantitative"}]}})
    st.subheader("¿En qué meses se concentraron las entregas?")
    elegidos=st.multiselect("Materiales del mapa de calor (hasta 12)",list(nombres),default=list(dict.fromkeys([sku]+list(nombres)[:4])),max_selections=12,format_func=lambda k:f"{k} · {nombres[k]}",key="mapa_"+sku)
    if elegidos:
        if fin==inicio:
            st.caption("Amplía el intervalo para comparar meses.")
        mapa=datos[datos.SKU.isin(elegidos)&datos.Mes.between(inicio,fin)].copy()
        maximo=mapa.groupby("SKU").Entregado.transform("max")
        mapa["Nivel"]=mapa.Entregado.div(maximo.where(maximo>0,1))
        st.caption("Cada fila es un SKU. Un tono más intenso significa mayor entrega frente al máximo del mismo material en el intervalo. Pasa el cursor para ver la cantidad.")
        dibujar(mapa,{"mark":"rect","encoding":{"x":eje,"y":{"field":"SKU","type":"nominal","title":None},
            "color":{"field":"Nivel","type":"quantitative","scale":{"domain":[0,1],"range":["#273345","#31d4ad"]},"legend":{"format":".0%","title":"Nivel"}},
            "tooltip":[{"field":"Material"},{"field":"Mes de entrega"},{"field":"Entregado","type":"quantitative"}]}})
    with st.expander("Ver cifras del gráfico"):
        st.dataframe(serie[["SKU","Material","Periodo","Entregado"]],hide_index=True)


def semanas_completas(serie):
    serie = serie.sort_values("fecha").copy()
    serie["lunes"] = serie.fecha - pd.to_timedelta(serie.fecha.dt.weekday,unit="D")
    velas=serie.groupby("lunes").solicitudes.agg(Inicio="first",Fin="last",Minimo="min",Maximo="max",Dias="count").reset_index()
    velas=velas.loc[velas.Dias.eq(5)].copy()
    velas["Semana"]=velas.lunes.dt.strftime("%d-%m-%Y")
    return velas


def mostrar_velas():
    st.subheader("Variación dentro de la semana")
    st.caption("Solicitudes diarias simuladas del experimento. Cada vela resume una semana completa de lunes a viernes.")
    diarios=pd.read_csv(DEMANDA_DEMO,parse_dates=["fecha"])
    ids=sorted(diarios.id.unique().tolist())
    articulo=st.selectbox("Artículo del experimento",ids,index=ids.index(6))
    semanas=st.slider("Últimas semanas completas",4,26,12)
    velas=semanas_completas(diarios.loc[diarios.id.eq(articulo)]).tail(semanas)
    st.write("La línea va del mínimo al máximo. El cuerpo une lunes y viernes. Verde indica que el viernes cerró igual o por encima del lunes; naranja indica una bajada.")
    color={"condition":{"test":"datum.Fin >= datum.Inicio","value":COLOR},"value":"#ffad71"}
    eje={"field":"Semana","type":"ordinal","sort":velas.Semana.tolist(),"title":"Semana que comienza el"}
    tooltip=[{"field":"Semana","type":"nominal"}]+[{"field":k,"type":"quantitative"} for k in ["Inicio","Fin","Minimo","Maximo"]]
    dibujar(velas,{"encoding":{"x":eje,"color":color,"tooltip":tooltip},
        "layer":[{"mark":"rule","encoding":{"y":{"field":"Minimo","type":"quantitative","title":"Solicitudes diarias"},"y2":{"field":"Maximo"}}},
                 {"mark":{"type":"bar","size":10},"encoding":{"y":{"field":"Inicio","type":"quantitative"},"y2":{"field":"Fin"}}},
                 {"transform":[{"filter":"datum.Inicio === datum.Fin"}],"mark":{"type":"tick","size":10,"orient":"horizontal"},"encoding":{"y":{"field":"Inicio","type":"quantitative"}}}]})
