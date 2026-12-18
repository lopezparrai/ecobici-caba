"""Altas de usuarios de Ecobici (archivo "usuarios_ecobici_<año>.csv" de BA Data).

Cada fila es una persona que se registró en el sistema: género, edad, fecha y
hora del alta, y si se registró con DNI argentino.
"""

from __future__ import annotations

import pandas as pd

from .limpieza import ReporteCalidad, _normalizar_nombre

EDAD_MIN, EDAD_MAX = 16, 90  # rango plausible; fuera de él la edad se toma como no válida

ALIAS = {
    "id_usuario": ["id_cliente", "id_usuario", "idusuario"],
    "genero": ["genero_usuario", "genero", "sexo"],
    "edad": ["edad_usuario", "edad"],
    "fecha_alta": ["fecha_alta"],
    "hora_alta": ["hora_alta"],
    "tiene_dni": ["customer_has_dni_yes_no", "tiene_dni"],
}
GENEROS = {"FEMALE": "Femenino", "MALE": "Masculino", "OTHER": "Otro"}
DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def leer_usuarios(ruta) -> pd.DataFrame:
    df = pd.read_csv(ruta, dtype="string")
    inverso = {a: final for final, aliases in ALIAS.items() for a in aliases}
    df = df.rename(columns={c: inverso[_normalizar_nombre(c)] for c in df.columns if _normalizar_nombre(c) in inverso})
    return df[[c for c in ALIAS if c in df.columns]]


def limpiar_usuarios(df: pd.DataFrame) -> tuple[pd.DataFrame, ReporteCalidad]:
    """Tipa los campos y marca edades imposibles sin descartar la persona.

    Las edades fuera de rango se dejan vacías: el alta cuenta para las
    métricas por fecha y género, pero no para las de edad.
    """
    rep = ReporteCalidad(filas_leidas=len(df))
    df = df.copy()

    texto_edad = df["edad"].str.strip()
    edad = pd.to_numeric(texto_edad, errors="coerce")
    rep.anotar("edad escrita con separador de miles (por ejemplo '1,826')", texto_edad.str.contains(",", na=False).sum())
    rep.anotar("edad negativa", (edad < 0).sum())
    rep.anotar(f"edad entre 0 y {EDAD_MIN - 1}", edad.between(0, EDAD_MIN - 1).sum())
    rep.anotar(f"edad mayor a {EDAD_MAX}", (edad > EDAD_MAX).sum())
    df["edad"] = edad.where(edad.between(EDAD_MIN, EDAD_MAX)).astype("Float64")
    rep.anotar("edad no válida en total (se deja vacía, no se descarta)", df["edad"].isna().sum())

    df["alta"] = pd.to_datetime(df["fecha_alta"] + " " + df["hora_alta"].fillna("00:00:00"), errors="coerce")
    sin_fecha = df["alta"].isna()
    rep.anotar("fecha de alta ilegible (se descarta)", sin_fecha.sum())
    duplicado = df["id_usuario"].duplicated() & df["id_usuario"].notna()
    rep.anotar("id de usuario duplicado (se descarta)", duplicado.sum())
    df = df.loc[~sin_fecha & ~duplicado].reset_index(drop=True)

    df["genero"] = df["genero"].str.upper().str.strip().map(GENEROS).fillna("Sin dato")
    df["tiene_dni"] = df["tiene_dni"].str.strip().str.lower().map({"yes": True, "no": False})
    df["mes"] = df["alta"].dt.to_period("M").dt.to_timestamp()
    df["dia_semana"] = df["alta"].dt.dayofweek
    df["hora"] = df["alta"].dt.hour
    df["grupo_edad"] = pd.cut(df["edad"], [15, 24, 34, 44, 54, 64, 90],
                              labels=["16-24", "25-34", "35-44", "45-54", "55-64", "65-90"])
    rep.filas_finales = len(df)
    return df.drop(columns=["fecha_alta", "hora_alta"]), rep


def resumen_usuarios(u: pd.DataFrame) -> pd.Series:
    return pd.Series({
        "altas": len(u),
        "primer_alta": u["alta"].min(),
        "ultima_alta": u["alta"].max(),
        "altas_por_dia": len(u) / u["alta"].dt.normalize().nunique(),
        "edad_mediana": u["edad"].median(),
        "proporcion_con_dni": u["tiene_dni"].mean(),
        "proporcion_genero_otro": (u["genero"] == "Otro").mean(),
    })


def altas_por_mes(u: pd.DataFrame) -> pd.DataFrame:
    return u.groupby("mes").size().rename("altas").reset_index()


def altas_genero_edad(u: pd.DataFrame) -> pd.DataFrame:
    return pd.crosstab(u["grupo_edad"], u["genero"])


def dni_por_genero(u: pd.DataFrame) -> pd.DataFrame:
    """Proporción de altas con DNI dentro de cada género informado."""
    tabla = u.groupby("genero").agg(altas=("tiene_dni", "size"), con_dni=("tiene_dni", "mean"))
    tabla["con_dni"] = tabla["con_dni"].round(3)
    return tabla


def altas_hora_dia(u: pd.DataFrame) -> pd.DataFrame:
    tabla = u.groupby(["dia_semana", "hora"]).size().unstack(fill_value=0)
    tabla = tabla.reindex(index=range(7), columns=range(24), fill_value=0)
    tabla.index = DIAS
    return tabla
