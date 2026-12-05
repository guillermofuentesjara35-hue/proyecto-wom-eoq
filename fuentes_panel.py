from pathlib import Path

BASE = Path(__file__).resolve().parent
DEMANDA_DEMO = BASE / "resultados_eoq_wom" / "demanda_SIMULADA.csv"

def archivo_mensual():
    local = BASE / "datos_locales" / "entregas_2026.csv"
    if local.is_file():
        return local, "Entregas de bodega"
    return BASE / "datos_demo" / "entregas_2026.csv", "Demostración con cantidades ficticias"
