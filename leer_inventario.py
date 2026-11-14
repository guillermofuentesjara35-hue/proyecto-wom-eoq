import csv
from datetime import datetime
from pathlib import Path

import pandas as pd


def pedir_cantidad(mensaje):
    """Solicitar una cantidad entera mayor o igual a cero."""
    while True:
        try:
            cantidad = int(input(mensaje).strip())

            if cantidad < 0:
                print("La cantidad no puede ser negativa.")
                continue

            return cantidad

        except ValueError:
            print("Ingresa un número entero, por ejemplo: 10.")


def cargar_inventario(carpeta_resultados):
    """Leer el catálogo y unirlo con los resultados EOQ."""
    archivo_catalogo = (
        carpeta_resultados / "catalogo_precios_referenciales.csv"
    )
    archivo_eoq = (
        carpeta_resultados / "comparacion_politicas_SIMULADA.csv"
    )

    for archivo in [archivo_catalogo, archivo_eoq]:
        if not archivo.exists():
            raise FileNotFoundError(
                f"No se encontró: {archivo}\n"
                "Ejecuta la celda de exportación del notebook."
            )

    inventario = pd.read_csv(
        archivo_catalogo,
        encoding="utf-8-sig",
        dtype={"sku": "string"},
    )

    politicas = pd.read_csv(
        archivo_eoq,
        encoding="utf-8-sig",
    )

    eoq = politicas.loc[
        politicas["politica"].eq("EOQ sin descuento"),
        [
            "id",
            "q",
            "stock_seguridad",
            "punto_reorden",
            "costo_total",
        ],
    ].rename(
        columns={
            "q": "cantidad_optima",
            "costo_total": "costo_anual_modelado_clp",
        }
    )

    return inventario.merge(
        eoq,
        on="id",
        how="left",
        validate="one_to_one",
    )


def mostrar_articulo(articulo):
    """Mostrar la ficha de un artículo."""
    print("\n" + "-" * 50)
    print(f"ID: {articulo['id']}")
    print(f"Artículo: {articulo['articulo']}")

    sku = articulo["sku"]
    print(f"SKU: {sku if pd.notna(sku) else 'Sin SKU'}")

    print(f"Unidad: {articulo['unidad']}")
    print(
        "Precio unitario referencial: "
        f"{articulo['precio_referencia_clp']:,.2f} CLP"
    )

    if pd.isna(articulo["cantidad_optima"]):
        print("EOQ: Sin cálculo; fuera del piloto.")
        return

    print("\nEOQ SIN DESCUENTO — SIMULACIÓN")
    print(
        "Cantidad óptima por pedido: "
        f"{int(articulo['cantidad_optima'])}"
    )
    print(
        "Stock de seguridad: "
        f"{int(articulo['stock_seguridad'])}"
    )
    print(
        "Punto de reorden: "
        f"{int(articulo['punto_reorden'])}"
    )
    print(
        "Costo anual modelado: "
        f"{articulo['costo_anual_modelado_clp']:,.2f} CLP"
    )


def buscar_articulos(inventario):
    """Buscar por nombre, SKU o ID."""
    while True:
        busqueda = input(
            "\nBusca por nombre, SKU o ID "
            "(o escribe 'volver'): "
        ).strip()

        if busqueda.lower() == "volver":
            return

        if not busqueda:
            print("Escribe un nombre, SKU o ID.")
            continue

        coincide_nombre = inventario["articulo"].str.contains(
            busqueda,
            case=False,
            na=False,
            regex=False,
        )

        coincide_sku = inventario["sku"].str.contains(
            busqueda,
            case=False,
            na=False,
            regex=False,
        )

        coincide_id = inventario["id"].astype(str).eq(busqueda)

        resultados = inventario[
            coincide_nombre | coincide_sku | coincide_id
        ]

        if resultados.empty:
            print("No se encontraron artículos.")
            continue

        print(f"\nCoincidencias: {len(resultados)}")

        for _, articulo in resultados.iterrows():
            mostrar_articulo(articulo)


def guardar_consulta(ruta, registro):
    """Agregar una consulta al historial."""
    try:
        necesita_encabezado = (
            not ruta.exists()
            or ruta.stat().st_size == 0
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

        print(f"\nConsulta guardada en: {ruta.name}")

    except OSError as error:
        print(f"\nNo se pudo guardar la consulta: {error}")
        print(
            "Si el historial está abierto en Excel, "
            "ciérralo antes de volver a intentarlo."
        )


def evaluar_reposicion(inventario, archivo_historial):
    """Evaluar reposición usando el punto de reorden simulado."""
    print("\nCONSULTA DE REPOSICIÓN")
    print("Evaluación orientativa basada en el EOQ simulado.")

    while True:
        entrada = input(
            "\nID del artículo (o escribe 'volver'): "
        ).strip()

        if entrada.lower() == "volver":
            return

        encontrados = inventario[
            inventario["id"].astype(str).eq(entrada)
        ]

        if encontrados.empty:
            print("No existe un artículo con ese ID.")
            continue

        articulo = encontrados.iloc[0]

        if pd.isna(articulo["cantidad_optima"]):
            print("Este artículo no tiene cálculo EOQ en el piloto.")
            continue

        print(f"\nArtículo: {articulo['articulo']}")
        print(f"Unidad del catálogo: {articulo['unidad']}")
        print("Ingresa todas las cantidades en esa misma unidad.")
        print(
            "\nDisponible: stock utilizable ANTES de descontar "
            "las cantidades comprometidas."
        )
        print(
            "Excluye unidades vencidas, dañadas "
            "o pendientes de revisión."
        )
        print("En tránsito: pedidos pendientes de recibir.")
        print(
            "Comprometido: cantidades reservadas "
            "o pendientes de entregar."
        )

        disponible = pedir_cantidad("\nCantidad disponible: ")
        en_transito = pedir_cantidad("Cantidad en tránsito: ")
        comprometido = pedir_cantidad("Cantidad comprometida: ")

        posicion = disponible + en_transito - comprometido
        punto_reorden = int(articulo["punto_reorden"])
        cantidad_eoq = int(articulo["cantidad_optima"])

        estado = (
            "REVISAR REPOSICIÓN"
            if posicion <= punto_reorden
            else "SOBRE EL PUNTO DE REORDEN"
        )

        print("\n" + "-" * 50)
        print("RESULTADO")
        print(
            f"Posición de inventario: {disponible} + "
            f"{en_transito} - {comprometido} = {posicion}"
        )
        print(f"Punto de reorden simulado: {punto_reorden}")
        print(f"Estado: {estado}")

        if posicion <= punto_reorden:
            print(
                "Cantidad EOQ simulada por pedido: "
                f"{cantidad_eoq}"
            )
        else:
            print(
                "El modelo no activa una reposición "
                "por este criterio."
            )

        registro = {
            "fecha_hora": datetime.now().astimezone().isoformat(
                timespec="seconds"
            ),
            "id": int(articulo["id"]),
            "articulo": articulo["articulo"],
            "unidad": articulo["unidad"],
            "disponible": disponible,
            "en_transito": en_transito,
            "comprometido": comprometido,
            "posicion_inventario": posicion,
            "punto_reorden_simulado": punto_reorden,
            "cantidad_eoq_simulada": cantidad_eoq,
            "estado": estado,
            "origen_cantidades": "Ingreso manual sin verificar",
            "base_evaluacion": (
                "EOQ sin descuento con demanda simulada"
            ),
        }

        guardar_consulta(archivo_historial, registro)

        print(
            "Esta consulta no modifica el inventario "
            "ni genera una orden de compra."
        )


def consultar_historial(archivo_historial):
    """Mostrar las últimas diez consultas registradas."""
    if not archivo_historial.exists():
        print("\nTodavía no hay historial. Realiza una consulta.")
        return

    try:
        historial = pd.read_csv(
            archivo_historial,
            sep=";",
            encoding="utf-8-sig",
        )

        if historial.empty:
            print("\nEl historial no contiene consultas.")
            return

        columnas = [
            "fecha_hora",
            "id",
            "articulo",
            "posicion_inventario",
            "punto_reorden_simulado",
            "estado",
        ]

        faltantes = [
            columna
            for columna in columnas
            if columna not in historial.columns
        ]

        if faltantes:
            print("\nEl historial tiene un formato inesperado.")
            print("Columnas faltantes:", ", ".join(faltantes))
            return

        print(f"\nConsultas registradas: {len(historial)}")
        print("Últimas diez consultas, de más reciente a más antigua:")

        recientes = historial.tail(10).iloc[::-1]

        for _, consulta in recientes.iterrows():
            print("\n" + "-" * 50)
            print(f"Fecha: {consulta['fecha_hora']}")
            print(
                f"Artículo: {consulta['id']} — "
                f"{consulta['articulo']}"
            )
            print(
                "Posición de inventario: "
                f"{consulta['posicion_inventario']}"
            )
            print(
                "Punto de reorden simulado: "
                f"{consulta['punto_reorden_simulado']}"
            )
            print(f"Estado: {consulta['estado']}")

    except pd.errors.EmptyDataError:
        print("\nEl archivo del historial está vacío.")

    except (OSError, pd.errors.ParserError, UnicodeError) as error:
        print(f"\nNo se pudo leer el historial: {error}")


def main():
    """Cargar los datos y presentar el menú principal."""
    carpeta_proyecto = Path(__file__).resolve().parent
    carpeta_resultados = carpeta_proyecto / "resultados_eoq_wom"
    archivo_historial = carpeta_resultados / "historial_reposicion.csv"

    try:
        inventario = cargar_inventario(carpeta_resultados)

    except (OSError, ValueError, KeyError) as error:
        print(f"\nNo se pudo cargar el inventario: {error}")
        return

    print("\nINVENTARIO WOM")
    print(f"Registros del catálogo: {len(inventario)}")
    print(
        "Artículos con cálculo EOQ: "
        f"{inventario['cantidad_optima'].notna().sum()}"
    )
    print("Precios referenciales en CLP y demanda simulada.")

    while True:
        print("\n" + "=" * 50)
        print("MENÚ PRINCIPAL")
        print("1. Buscar artículos")
        print("2. Evaluar reposición")
        print("3. Consultar historial")
        print("4. Salir")

        opcion = input("\nSelecciona una opción: ").strip()

        if opcion == "1":
            buscar_articulos(inventario)

        elif opcion == "2":
            evaluar_reposicion(inventario, archivo_historial)

        elif opcion == "3":
            consultar_historial(archivo_historial)

        elif opcion == "4":
            print("\nPrograma finalizado.")
            break

        else:
            print("Opción inválida. Escribe 1, 2, 3 o 4.")


if __name__ == "__main__":
    main()