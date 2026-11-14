import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from leer_inventario import cargar_inventario


# CONFIGURACIÓN
st.set_page_config(
    page_title="Inventario WOM",
    page_icon="📦",
    layout="wide",
)

carpeta_proyecto = Path(__file__).resolve().parent
carpeta_resultados = carpeta_proyecto / "resultados_eoq_wom"

archivo_historial = (
    carpeta_resultados / "historial_reposicion.csv"
)

archivo_politicas = (
    carpeta_resultados / "comparacion_politicas_SIMULADA.csv"
)


def guardar_registro(ruta, registro):
    """Agregar una consulta sin borrar las anteriores."""
    necesita_encabezado = (
        not ruta.exists()
        or ruta.stat().st_size == 0
    )

    if not necesita_encabezado:
        with ruta.open(
            mode="r",
            newline="",
            encoding="utf-8-sig",
        ) as archivo:
            encabezado = next(
                csv.reader(archivo, delimiter=";"),
                [],
            )

        if encabezado != list(registro.keys()):
            raise ValueError(
                "El historial existente tiene columnas diferentes. "
                "No se agregó la consulta para evitar mezclar formatos."
            )

    with ruta.open(
        mode="a",
        newline="",
        encoding="utf-8-sig",
    ) as archivo:
        escritor = csv.DictWriter(
            archivo,
            fieldnames=list(registro.keys()),
            delimiter=";",
        )

        if necesita_encabezado:
            escritor.writeheader()

        escritor.writerow(registro)


# ENCABEZADO
st.title("📦 Inventario WOM")
st.caption(
    "Prototipo académico de consulta y planificación de inventario."
)

st.info(
    "Precios referenciales en CLP y demanda simulada. "
    "Los resultados no representan órdenes de compra "
    "ni ahorros reales comprobados."
)


# CARGAR DATOS
try:
    inventario = cargar_inventario(carpeta_resultados)

except (OSError, ValueError, KeyError) as error:
    st.error(f"No se pudieron cargar los datos: {error}")
    st.stop()


# INDICADORES GENERALES
columna1, columna2 = st.columns(2)

columna1.metric(
    "Registros del catálogo",
    len(inventario),
)

columna2.metric(
    "Artículos con EOQ simulado",
    int(inventario["cantidad_optima"].notna().sum()),
)


# PESTAÑAS
(
    pestana_catalogo,
    pestana_reposicion,
    pestana_historial,
    pestana_comparacion,
) = st.tabs(
    [
        "Catálogo y EOQ",
        "Evaluar reposición",
        "Historial de consultas",
        "Comparar políticas",
    ]
)


# PESTAÑA 1: CATÁLOGO Y BUSCADOR
with pestana_catalogo:
    st.subheader("Buscar artículos")

    busqueda = st.text_input(
        "Nombre, SKU o ID",
        placeholder="Ejemplo: guante, alicate o 58",
    ).strip()

    solo_eoq = st.checkbox(
        "Mostrar únicamente artículos con cálculo EOQ"
    )

    resultados = inventario.copy()

    if busqueda:
        coincide_nombre = resultados["articulo"].str.contains(
            busqueda,
            case=False,
            na=False,
            regex=False,
        )

        coincide_sku = resultados["sku"].str.contains(
            busqueda,
            case=False,
            na=False,
            regex=False,
        )

        coincide_id = resultados["id"].astype(str).eq(busqueda)

        resultados = resultados[
            coincide_nombre | coincide_sku | coincide_id
        ]

    if solo_eoq:
        resultados = resultados[
            resultados["cantidad_optima"].notna()
        ]

    st.write(f"Artículos encontrados: **{len(resultados)}**")

    if resultados.empty:
        st.warning(
            "No hay artículos que coincidan con los filtros."
        )

    else:
        columnas = [
            "id",
            "sku",
            "articulo",
            "unidad",
            "precio_referencia_clp",
            "cantidad_optima",
            "stock_seguridad",
            "punto_reorden",
            "costo_anual_modelado_clp",
        ]

        tabla = resultados[columnas].copy()

        for columna in [
            "cantidad_optima",
            "stock_seguridad",
            "punto_reorden",
        ]:
            tabla[columna] = tabla[columna].astype("Int64")

        tabla = tabla.rename(
            columns={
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
        )

        st.dataframe(
            tabla,
            hide_index=True,
            width="stretch",
        )

        st.caption(
            "Los campos EOQ vacíos indican que el artículo "
            "no pertenece al piloto de 10 artículos."
        )


# PESTAÑA 2: EVALUACIÓN DE REPOSICIÓN
with pestana_reposicion:
    st.subheader("Evaluar reposición")

    st.caption(
        "Evaluación basada en demanda simulada. "
        "No modifica existencias ni genera órdenes de compra."
    )

    articulos_eoq = inventario[
        inventario["cantidad_optima"].notna()
    ].copy()

    if articulos_eoq.empty:
        st.info("No hay artículos con cálculo EOQ.")

    else:
        nombres = {
            int(fila["id"]): str(fila["articulo"])
            for _, fila in articulos_eoq.iterrows()
        }

        id_seleccionado = st.selectbox(
            "Selecciona un artículo",
            options=list(nombres),
            format_func=lambda identificador: (
                f"{identificador} — {nombres[identificador]}"
            ),
            key="articulo_reposicion",
        )

        articulo = articulos_eoq.loc[
            articulos_eoq["id"].eq(id_seleccionado)
        ].iloc[0]

        punto_reorden = int(articulo["punto_reorden"])
        cantidad_eoq = int(articulo["cantidad_optima"])

        st.write(
            f"**Unidad del catálogo:** {articulo['unidad']}"
        )

        indicador1, indicador2 = st.columns(2)

        indicador1.metric(
            "Punto de reorden simulado",
            punto_reorden,
        )

        indicador2.metric(
            "Cantidad EOQ simulada",
            cantidad_eoq,
        )

        st.info(
            "Disponible: stock utilizable antes de descontar "
            "lo comprometido. Excluye unidades vencidas, dañadas "
            "o pendientes de revisión. Ingresa todas las cantidades "
            "en la unidad del catálogo."
        )

        with st.form(f"reposicion_{id_seleccionado}"):
            disponible = st.number_input(
                "Cantidad disponible",
                min_value=0,
                value=0,
                step=1,
            )

            en_transito = st.number_input(
                "Cantidad en tránsito",
                min_value=0,
                value=0,
                step=1,
                help="Pedidos pendientes de recibir.",
            )

            comprometido = st.number_input(
                "Cantidad comprometida",
                min_value=0,
                value=0,
                step=1,
                help=(
                    "Cantidades reservadas "
                    "o pendientes de entregar."
                ),
            )

            enviar = st.form_submit_button(
                "Evaluar y guardar consulta"
            )

        if enviar:
            posicion = disponible + en_transito - comprometido

            estado = (
                "REVISAR REPOSICIÓN"
                if posicion <= punto_reorden
                else "SOBRE EL PUNTO DE REORDEN"
            )

            registro = {
                "fecha_hora": datetime.now().astimezone().isoformat(
                    timespec="seconds"
                ),
                "id": int(articulo["id"]),
                "articulo": articulo["articulo"],
                "unidad": articulo["unidad"],
                "disponible": int(disponible),
                "en_transito": int(en_transito),
                "comprometido": int(comprometido),
                "posicion_inventario": int(posicion),
                "punto_reorden_simulado": punto_reorden,
                "cantidad_eoq_simulada": cantidad_eoq,
                "estado": estado,
                "origen_cantidades": "Ingreso manual sin verificar",
                "base_evaluacion": (
                    "EOQ sin descuento con demanda simulada"
                ),
            }

            st.session_state["ultima_evaluacion"] = registro

            try:
                guardar_registro(
                    archivo_historial,
                    registro,
                )

                st.session_state["resultado_guardado"] = True
                st.session_state["error_guardado"] = ""

            except (OSError, ValueError, csv.Error) as error:
                st.session_state["resultado_guardado"] = False
                st.session_state["error_guardado"] = str(error)

        ultima = st.session_state.get("ultima_evaluacion")

        if (
            ultima is not None
            and ultima["id"] == id_seleccionado
        ):
            st.subheader("Última evaluación enviada")
            st.caption(f"Fecha: {ultima['fecha_hora']}")

            st.metric(
                "Posición de inventario",
                ultima["posicion_inventario"],
            )

            st.write(
                f"Cálculo: {ultima['disponible']} + "
                f"{ultima['en_transito']} − "
                f"{ultima['comprometido']} = "
                f"**{ultima['posicion_inventario']}**"
            )

            if ultima["estado"] == "REVISAR REPOSICIÓN":
                st.warning(
                    "REVISAR REPOSICIÓN. "
                    "Cantidad EOQ simulada por pedido: "
                    f"{ultima['cantidad_eoq_simulada']}."
                )

            else:
                st.success(
                    "SOBRE EL PUNTO DE REORDEN. "
                    "El modelo no activa una reposición "
                    "por este criterio."
                )

            if st.session_state.get("resultado_guardado"):
                st.success(
                    "Consulta guardada en el historial."
                )

            else:
                st.error(
                    "La evaluación se realizó, "
                    "pero no se pudo guardar: "
                    f"{st.session_state.get('error_guardado', '')}"
                )

                st.info(
                    "Si el historial está abierto en Excel, "
                    "ciérralo antes de intentar guardar nuevamente."
                )

            st.caption(
                "Este resultado corresponde a las cantidades enviadas. "
                "Si cambias el formulario, vuelve a evaluar."
            )

        st.caption(
            "Cada clic en «Evaluar y guardar consulta» agrega "
            "un registro al historial."
        )


# PESTAÑA 3: HISTORIAL Y DESCARGA
with pestana_historial:
    st.subheader("Consultas de reposición registradas")

    st.caption(
        "Cantidades ingresadas manualmente y evaluadas "
        "con el punto de reorden simulado."
    )

    st.button(
        "Actualizar historial",
        key="actualizar_historial",
    )

    if not archivo_historial.exists():
        st.info(
            "Todavía no hay historial. Registra una consulta "
            "en la pestaña «Evaluar reposición»."
        )

    else:
        try:
            historial = pd.read_csv(
                archivo_historial,
                sep=";",
                encoding="utf-8-sig",
            )

            if historial.empty:
                st.info(
                    "El historial no contiene consultas."
                )

            else:
                st.write(
                    f"Consultas registradas: **{len(historial)}**"
                )

                st.dataframe(
                    historial.iloc[::-1],
                    hide_index=True,
                    width="stretch",
                )

                st.caption(
                    "Se muestran primero las últimas "
                    "consultas guardadas."
                )

                st.download_button(
                    label="Descargar historial CSV",
                    data=historial.to_csv(
                        index=False,
                        sep=";",
                        decimal=",",
                    ).encode("utf-8-sig"),
                    file_name="historial_reposicion_WOM.csv",
                    mime="text/csv",
                    key="descargar_historial",
                )

                st.caption(
                    "La descarga genera una copia para abrir en Excel. "
                    "El historial original permanece en el proyecto."
                )

        except pd.errors.EmptyDataError:
            st.info(
                "El archivo del historial está vacío."
            )

        except (OSError, ValueError, UnicodeError) as error:
            st.error(
                f"No se pudo leer el historial: {error}"
            )


# PESTAÑA 4: COMPARACIÓN DE POLÍTICAS
with pestana_comparacion:
    st.subheader("Comparación de costos anuales")

    st.info(
        "Comparación con demanda simulada y precios referenciales. "
        "Los descuentos son hipotéticos y no están confirmados "
        "con proveedores."
    )

    try:
        comparacion = pd.read_csv(
            archivo_politicas,
            encoding="utf-8-sig",
        )

        columnas_requeridas = {
            "id",
            "articulo",
            "politica",
            "q",
            "stock_seguridad",
            "punto_reorden",
            "costo_total",
        }

        faltantes = columnas_requeridas - set(
            comparacion.columns
        )

        if faltantes:
            st.error(
                "Faltan columnas en el archivo de comparación: "
                + ", ".join(sorted(faltantes))
            )

        elif comparacion.empty:
            st.info(
                "No hay políticas para comparar."
            )

        else:
            productos = (
                comparacion[["id", "articulo"]]
                .drop_duplicates(subset="id")
                .set_index("id")["articulo"]
                .to_dict()
            )

            id_comparar = st.selectbox(
                "Artículo para comparar",
                options=list(productos),
                format_func=lambda identificador: (
                    f"{identificador} — {productos[identificador]}"
                ),
                key="articulo_comparacion",
            )

            detalle = comparacion.loc[
                comparacion["id"].eq(id_comparar)
            ].copy()

            grafico = detalle[
                ["politica", "costo_total"]
            ].rename(
                columns={
                    "politica": "Política",
                    "costo_total": "Costo anual modelado (CLP)",
                }
            )

            st.bar_chart(
                grafico.set_index("Política")
            )

            st.caption(
                "Cada barra representa el costo anual modelado: "
                "compras, pedidos y mantenimiento del inventario. "
                "Una barra más baja indica menor costo "
                "bajo los supuestos del escenario."
            )

            tabla_comparacion = detalle[
                [
                    "politica",
                    "q",
                    "stock_seguridad",
                    "punto_reorden",
                    "costo_total",
                ]
            ].rename(
                columns={
                    "politica": "Política",
                    "q": "Cantidad por pedido",
                    "stock_seguridad": "Stock de seguridad",
                    "punto_reorden": "Punto de reorden",
                    "costo_total": "Costo anual modelado CLP",
                }
            )

            st.dataframe(
                tabla_comparacion,
                hide_index=True,
                width="stretch",
            )

            referencia = detalle.loc[
                detalle["politica"].eq("Referencia 20 días"),
                "costo_total",
            ]

            sin_descuento = detalle.loc[
                detalle["politica"].eq("EOQ sin descuento"),
                "costo_total",
            ]

            if (
                not referencia.empty
                and not sin_descuento.empty
            ):
                costo_referencia = float(
                    referencia.iloc[0]
                )

                costo_eoq = float(
                    sin_descuento.iloc[0]
                )

                diferencia = costo_referencia - costo_eoq

                st.metric(
                    "Reducción modelada con EOQ sin descuento",
                    f"{diferencia:,.2f} CLP",
                )

                if costo_referencia > 0:
                    porcentaje = (
                        diferencia / costo_referencia * 100
                    )

                    st.write(
                        f"Equivale a **{porcentaje:.2f}%** "
                        "del costo de la política de referencia."
                    )

                st.caption(
                    "Esta diferencia es un resultado de la simulación; "
                    "no representa un ahorro real comprobado en WOM."
                )

    except (OSError, ValueError, KeyError) as error:
        st.error(
            f"No se pudo cargar la comparación: {error}"
        )