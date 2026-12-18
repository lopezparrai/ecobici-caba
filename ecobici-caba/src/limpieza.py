"""Carga y limpieza de los recorridos de Ecobici (BA Data, GCBA).

Los archivos anuales de BA Data cambiaron de formato con los años: nombres de
columnas con y sin mayúsculas o tildes, ids de estación con sufijos como
"BAEcobici" y duraciones escritas como texto ("1,234"). Este módulo lleva
cualquiera de esas variantes a un esquema único y deja registro de cada fila
descartada, para que el informe de calidad de datos pueda contarlas.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

# Límites aproximados de la Ciudad de Buenos Aires, con un margen chico.
CABA_LAT = (-34.71, -34.52)
CABA_LON = (-58.54, -58.33)

# Duración razonable de un viaje (segundos). Fuera de este rango se marca.
DURACION_MIN_S = 60          # menos de 1 minuto: probable retiro y devolución inmediata
DURACION_MAX_S = 6 * 3600    # más de 6 horas: probable bicicleta no devuelta a tiempo

# Esquema final: nombre normalizado -> variantes posibles en los CSV originales.
ALIAS_COLUMNAS: dict[str, list[str]] = {
    "id_recorrido": ["id_recorrido", "id", "idrecorrido"],
    "duracion_recorrido": ["duracion_recorrido", "duracion", "tiempo_uso"],
    "fecha_origen": ["fecha_origen_recorrido", "fecha_origen", "origen_fecha"],
    "id_estacion_origen": ["id_estacion_origen", "idestacionorigen"],
    "nombre_estacion_origen": ["nombre_estacion_origen", "nombreestacionorigen"],
    "lat_estacion_origen": ["lat_estacion_origen", "lat_origen"],
    "lon_estacion_origen": ["long_estacion_origen", "lon_estacion_origen", "lng_estacion_origen"],
    "fecha_destino": ["fecha_destino_recorrido", "fecha_destino", "destino_fecha"],
    "id_estacion_destino": ["id_estacion_destino", "idestaciondestino"],
    "nombre_estacion_destino": ["nombre_estacion_destino", "nombreestaciondestino"],
    "lat_estacion_destino": ["lat_estacion_destino", "lat_destino"],
    "lon_estacion_destino": ["long_estacion_destino", "lon_estacion_destino", "lng_estacion_destino"],
    "id_usuario": ["id_usuario", "idusuario"],
    "modelo_bicicleta": ["modelo_bicicleta", "modelo"],
    "genero": ["genero", "genero_usuario", "sexo"],
}

COLUMNAS_OBLIGATORIAS = [
    "fecha_origen",
    "fecha_destino",
    "id_estacion_origen",
    "id_estacion_destino",
]


def _normalizar_nombre(col: str) -> str:
    """'Género ' -> 'genero', 'Id_Recorrido' -> 'id_recorrido'."""
    sin_tildes = unicodedata.normalize("NFKD", str(col)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sin_tildes.strip().lower()).strip("_")


def renombrar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    """Lleva las columnas de cualquier año al esquema único de ALIAS_COLUMNAS."""
    normalizadas = {c: _normalizar_nombre(c) for c in df.columns}
    inverso = {alias: final for final, aliases in ALIAS_COLUMNAS.items() for alias in aliases}
    mapeo = {orig: inverso[norm] for orig, norm in normalizadas.items() if norm in inverso}
    df = df.rename(columns=mapeo)
    faltantes = [c for c in COLUMNAS_OBLIGATORIAS if c not in df.columns]
    if faltantes:
        raise ValueError(
            f"Faltan columnas obligatorias {faltantes}. Columnas encontradas: {list(df.columns)}"
        )
    columnas_conocidas = [c for c in ALIAS_COLUMNAS if c in df.columns]
    return df[columnas_conocidas]


def _id_estacion(serie: pd.Series) -> pd.Series:
    """'2BAEcobici' -> 2 ; '2.0' -> 2 ; vacío -> <NA>."""
    numeros = serie.astype("string").str.extract(r"(\d+)", expand=False)
    return pd.to_numeric(numeros, errors="coerce").astype("Int64")


def _numero(serie: pd.Series) -> pd.Series:
    """Convierte textos como '1,234' o '-34,60' a número."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie.astype(float)
    texto = serie.astype("string").str.strip()
    # Si tiene coma y no punto, la coma es decimal (lat/lon); si tiene ambos, la coma es de miles.
    texto = texto.where(~(texto.str.contains(",") & texto.str.contains(r"\.")), texto.str.replace(",", ""))
    texto = texto.str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce")


def _duracion_informada(serie: pd.Series) -> pd.Series:
    """Duración en segundos tal como viene en el CSV.

    Según el año viene como número, como texto con separador de miles ("1,234")
    o como período ("0 days 00:20:34"). Devuelve NaN si no se puede leer.
    """
    if pd.api.types.is_numeric_dtype(serie):
        return serie.astype(float)
    texto = serie.astype("string").str.strip()
    es_periodo = texto.str.contains(":", na=False)
    segundos = pd.to_numeric(texto.str.replace(r"[.,](?=\d{3}\b)", "", regex=True), errors="coerce")
    if es_periodo.any():
        segundos = segundos.astype(float)
        segundos[es_periodo] = pd.to_timedelta(texto[es_periodo], errors="coerce").dt.total_seconds()
    return segundos.astype(float)


def leer_recorridos(ruta: str | Path, nrows: int | None = None) -> pd.DataFrame:
    """Lee el CSV original de BA Data, o directamente el .zip que trae un único CSV."""
    ruta = Path(ruta)
    # Primero solo el encabezado, para leer únicamente las columnas que se usan:
    # el archivo anual descomprimido pesa cerca de 800 MB y así entra en memoria.
    encabezado = pd.read_csv(ruta, nrows=0).columns
    conocidas = {alias for aliases in ALIAS_COLUMNAS.values() for alias in aliases}
    usar = [c for c in encabezado if _normalizar_nombre(c) in conocidas]
    df = pd.read_csv(ruta, usecols=usar, dtype="string[pyarrow]", nrows=nrows, encoding_errors="replace")
    return renombrar_columnas(df)


@dataclass
class ReporteCalidad:
    """Registro de qué pasó con cada fila, para el informe de calidad."""

    filas_leidas: int = 0
    problemas: dict[str, int] = field(default_factory=dict)
    filas_finales: int = 0

    def anotar(self, problema: str, cantidad: int) -> None:
        self.problemas[problema] = self.problemas.get(problema, 0) + int(cantidad)

    def como_tabla(self) -> pd.DataFrame:
        tabla = pd.DataFrame(
            [(k, v, v / self.filas_leidas if self.filas_leidas else np.nan) for k, v in self.problemas.items()],
            columns=["problema", "filas", "proporcion"],
        )
        return tabla.sort_values("filas", ascending=False, ignore_index=True)


def limpiar(df: pd.DataFrame) -> tuple[pd.DataFrame, ReporteCalidad]:
    """Tipa, valida y filtra los recorridos.

    Devuelve los viajes válidos y un ReporteCalidad con cuántas filas tuvo
    cada problema. Las filas se marcan con todos sus problemas y se descartan
    al final, así una fila con dos problemas cuenta en los dos.
    """
    rep = ReporteCalidad(filas_leidas=len(df))
    df = df.copy()

    df["fecha_origen"] = pd.to_datetime(df["fecha_origen"], errors="coerce")
    df["fecha_destino"] = pd.to_datetime(df["fecha_destino"], errors="coerce")
    for col in ["id_estacion_origen", "id_estacion_destino"]:
        df[col] = _id_estacion(df[col])
    for col in ["lat_estacion_origen", "lon_estacion_origen", "lat_estacion_destino", "lon_estacion_destino"]:
        if col in df.columns:
            df[col] = _numero(df[col])
    if "id_usuario" in df.columns:
        df["id_usuario"] = _id_estacion(df["id_usuario"])

    # La duración se recalcula desde las fechas: es más confiable que la columna de texto.
    df["duracion_s"] = (df["fecha_destino"] - df["fecha_origen"]).dt.total_seconds()
    if "duracion_recorrido" in df.columns:
        informada = _duracion_informada(df["duracion_recorrido"])
        difiere = (informada - df["duracion_s"]).abs() > 120
        rep.anotar("duración informada difiere en más de 2 min de la calculada (no se descarta)", difiere.sum())
        df = df.drop(columns="duracion_recorrido")

    if "genero" in df.columns:
        df["genero"] = (
            df["genero"].astype("string").str.upper().str.strip()
            .replace({"FEMALE": "FEMENINO", "MALE": "MASCULINO", "OTHER": "OTRO"})
        )

    descartar = pd.Series(False, index=df.index)

    def marcar(mascara: pd.Series, problema: str) -> None:
        nonlocal descartar
        mascara = mascara.fillna(False)
        rep.anotar(problema, mascara.sum())
        descartar |= mascara

    marcar(df["fecha_origen"].isna() | df["fecha_destino"].isna(), "fecha de origen o destino ilegible")
    marcar(df["id_estacion_origen"].isna() | df["id_estacion_destino"].isna(), "estación de origen o destino vacía")
    marcar(df["duracion_s"] <= 0, "duración cero o negativa (destino antes que origen)")
    marcar((df["duracion_s"] > 0) & (df["duracion_s"] < DURACION_MIN_S), "viaje de menos de 1 minuto")
    marcar(df["duracion_s"] > DURACION_MAX_S, "viaje de más de 6 horas")

    if "id_recorrido" in df.columns:
        marcar(df.duplicated(subset="id_recorrido", keep="first") & df["id_recorrido"].notna(), "id de recorrido duplicado")
    else:
        marcar(df.duplicated(keep="first"), "fila duplicada")

    for lado in ["origen", "destino"]:
        lat, lon = f"lat_estacion_{lado}", f"lon_estacion_{lado}"
        if lat in df.columns:
            fuera = ~df[lat].between(*CABA_LAT) | ~df[lon].between(*CABA_LON)
            rep.anotar(f"coordenadas de la estación de {lado} fuera de CABA o vacías (no se descarta)", fuera.sum())
            df.loc[fuera, [lat, lon]] = np.nan

    limpio = df.loc[~descartar].reset_index(drop=True)
    limpio["duracion_min"] = limpio["duracion_s"] / 60
    limpio["hora"] = limpio["fecha_origen"].dt.hour
    limpio["dia_semana"] = limpio["fecha_origen"].dt.dayofweek  # 0 = lunes
    limpio["fecha"] = limpio["fecha_origen"].dt.normalize()
    limpio["mes"] = limpio["fecha_origen"].dt.to_period("M").dt.to_timestamp()
    limpio["ida_y_vuelta"] = limpio["id_estacion_origen"] == limpio["id_estacion_destino"]

    rep.filas_finales = len(limpio)
    return limpio, rep
