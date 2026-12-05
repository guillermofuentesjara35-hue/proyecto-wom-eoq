import numpy as np
import pandas as pd


def probabilidad(x, modelo):
    """Probabilidad de la clase alta usando los parámetros de GaussianNB."""
    media, var = np.array(modelo["medias"]), np.array(modelo["varianzas"])
    logp = np.log(modelo["prior"]) - 0.5 * (np.log(2*np.pi*var) + (np.asarray(x)[..., None, :] - media)**2 / var).sum(axis=-1)
    return np.exp(logp[..., 1] - np.logaddexp(logp[..., 0], logp[..., 1]))


def puntuar(serie, fecha, limite, modelo):
    dias = pd.bdate_range(end=fecha, periods=20)
    ventana = serie.reindex(dias)
    if ventana.isna().any() or not np.isfinite(ventana).all() or ventana.lt(0).any():
        raise ValueError("Se necesitan cantidades válidas en los 20 días de lunes a viernes hasta la fecha seleccionada.")
    ritmos = np.array([ventana.tail(5).mean(), ventana.mean()]) / (1 + limite/5)
    return float(probabilidad(ritmos, modelo)), ritmos


def explicar(ritmos, modelo):
    fondo = np.asarray(modelo["referencia"])
    base = probabilidad(fondo, modelo).mean()
    parciales = []
    for indice in range(2):
        copia = fondo.copy()
        copia[:, indice] = ritmos[indice]
        parciales.append(probabilidad(copia, modelo).mean())
    total = probabilidad(ritmos, modelo)
    aporte = (parciales[0]-base+total-parciales[1])/2
    return base, aporte, total-base-aporte
