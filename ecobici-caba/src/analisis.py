"""Métricas y tablas del análisis de Ecobici.

Cada función responde una pregunta de negocio concreta y devuelve un
DataFrame chico, listo para graficar o para mostrar en el README.
"""

from __future__ import annotations

import geopandas as gpd
import pandas as pd

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def resumen_general(viajes: pd.DataFrame) -> pd.Series:
    """Los números que van arriba de todo en el informe."""
    dias_habiles = viajes["dia_semana"] < 5
    por_dia = viajes.groupby("fecha").size()
    datos = {
        "viajes": len(viajes),
        "primer_viaje": viajes["fecha_origen"].min(),
        "ultimo_viaje": viajes["fecha_origen"].max(),
        "estaciones_origen": viajes["id_estacion_origen"].nunique(),
        "viajes_por_dia_promedio": por_dia.mean(),
        "viajes_por_dia_habil": viajes[dias_habiles].groupby("fecha").size().mean(),
        "viajes_por_dia_fin_de_semana": viajes[~dias_habiles].groupby("fecha").size().mean(),
        "duracion_mediana_min": viajes["duracion_min"].median(),
        "proporcion_ida_y_vuelta": viajes["ida_y_vuelta"].mean(),
    }
    if "id_usuario" in viajes.columns:
        datos["usuarios_distintos"] = viajes["id_usuario"].nunique()
    return pd.Series(datos)


def viajes_por_mes(viajes: pd.DataFrame) -> pd.DataFrame:
    """¿Cómo cambia el uso a lo largo del año? Viajes por día promedio de cada mes."""
    diario = viajes.groupby("fecha").size().rename("viajes").reset_index()
    diario["mes"] = diario["fecha"].dt.to_period("M").dt.to_timestamp()
    return diario.groupby("mes")["viajes"].agg(viajes_totales="sum", viajes_por_dia="mean").reset_index()


def matriz_hora_dia(viajes: pd.DataFrame) -> pd.DataFrame:
    """¿Cuándo se usa? Viajes promedio por hora para cada día de la semana.

    Divide por la cantidad de días de cada tipo para que un mes con más
    lunes no parezca tener más uso los lunes.
    """
    cantidad_dias = viajes.groupby("dia_semana")["fecha"].nunique()
    conteo = viajes.groupby(["dia_semana", "hora"]).size().unstack(fill_value=0)
    matriz = conteo.div(cantidad_dias, axis=0).reindex(index=range(7), columns=range(24), fill_value=0)
    matriz.index = DIAS
    return matriz


def estaciones(viajes: pd.DataFrame) -> pd.DataFrame:
    """Una fila por estación: salidas, llegadas, balance neto y ubicación.

    El balance (llegadas - salidas) dice qué estaciones se vacían y cuáles se
    llenan: es la base del rebalanceo, el trabajo de mover bicicletas en camión.
    """
    salidas = viajes.groupby("id_estacion_origen").size().rename("salidas")
    llegadas = viajes.groupby("id_estacion_destino").size().rename("llegadas")
    tabla = pd.concat([salidas, llegadas], axis=1).fillna(0).astype(int)
    tabla.index.name = "id_estacion"
    tabla["balance"] = tabla["llegadas"] - tabla["salidas"]
    tabla["balance_pct"] = tabla["balance"] / (tabla["salidas"] + tabla["llegadas"])

    # Nombre y coordenadas: el valor más frecuente que tenga cada estación como origen o destino.
    partes = []
    for lado in ["origen", "destino"]:
        cols = {f"id_estacion_{lado}": "id_estacion", f"nombre_estacion_{lado}": "nombre",
                f"lat_estacion_{lado}": "lat", f"lon_estacion_{lado}": "lon"}
        presentes = {k: v for k, v in cols.items() if k in viajes.columns}
        partes.append(viajes[list(presentes)].rename(columns=presentes))
    info = pd.concat(partes, ignore_index=True)
    if len(info.columns) > 1:
        info = info.groupby("id_estacion").agg(lambda s: s.mode().iloc[0] if s.notna().any() else pd.NA)
        tabla = tabla.join(info)
    return tabla.reset_index().sort_values("salidas", ascending=False, ignore_index=True)


def estaciones_gdf(tabla_estaciones: pd.DataFrame) -> gpd.GeoDataFrame:
    """Pasa la tabla de estaciones a GeoDataFrame (WGS84)."""
    con_coords = tabla_estaciones.dropna(subset=["lat", "lon"])
    return gpd.GeoDataFrame(
        con_coords,
        geometry=gpd.points_from_xy(con_coords["lon"].astype(float), con_coords["lat"].astype(float)),
        crs="EPSG:4326",
    )


def leer_barrios(ruta) -> gpd.GeoDataFrame:
    """Lee el GeoJSON de barrios de BA Data y deja columnas 'barrio' y 'comuna'."""
    barrios = gpd.read_file(ruta).to_crs("EPSG:4326")
    columnas = {c.lower(): c for c in barrios.columns}
    nombre = columnas.get("barrio") or columnas.get("nombre")
    if nombre is None:
        raise ValueError(f"No encuentro la columna del nombre del barrio en {list(barrios.columns)}")
    barrios = barrios.rename(columns={nombre: "barrio"})
    if "comuna" in columnas:
        barrios = barrios.rename(columns={columnas["comuna"]: "comuna"})
    barrios["barrio"] = barrios["barrio"].str.title()
    keep = [c for c in ["barrio", "comuna", "geometry"] if c in barrios.columns]
    return barrios[keep]


def asignar_barrio(est_gdf: gpd.GeoDataFrame, barrios: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Une espacialmente cada estación con el barrio que la contiene."""
    return gpd.sjoin(est_gdf, barrios[["barrio", "geometry"]], how="left", predicate="within").drop(
        columns="index_right"
    )


def uso_por_barrio(est_con_barrio: gpd.GeoDataFrame, barrios: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Salidas, estaciones y salidas por estación en cada barrio."""
    agregado = est_con_barrio.groupby("barrio").agg(
        estaciones=("id_estacion", "nunique"), salidas=("salidas", "sum"), llegadas=("llegadas", "sum")
    )
    agregado["salidas_por_estacion"] = agregado["salidas"] / agregado["estaciones"]
    resultado = barrios.merge(agregado, on="barrio", how="left")
    resultado[["estaciones", "salidas", "llegadas"]] = resultado[["estaciones", "salidas", "llegadas"]].fillna(0)
    return resultado


def flujos_entre_barrios(viajes: pd.DataFrame, est_con_barrio: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    """Los pares barrio de origen -> barrio de destino con más viajes."""
    barrio_de = est_con_barrio.set_index("id_estacion")["barrio"]
    od = pd.DataFrame({
        "barrio_origen": viajes["id_estacion_origen"].map(barrio_de),
        "barrio_destino": viajes["id_estacion_destino"].map(barrio_de),
    }).dropna()
    tabla = od.value_counts().rename("viajes").reset_index()
    tabla["mismo_barrio"] = tabla["barrio_origen"] == tabla["barrio_destino"]
    tabla["proporcion"] = tabla["viajes"] / len(od)
    return tabla.head(top)


def duraciones(viajes: pd.DataFrame) -> pd.DataFrame:
    """Percentiles de duración, separando días hábiles y fin de semana."""
    tipo = viajes["dia_semana"].map(lambda d: "Fin de semana" if d >= 5 else "Día hábil")
    return (
        viajes.groupby(tipo)["duracion_min"]
        .describe(percentiles=[0.25, 0.5, 0.75, 0.9])
        .rename_axis("tipo_de_dia")
        .round(1)
    )


def proporcion_genero(viajes: pd.DataFrame) -> pd.DataFrame | None:
    """Viajes por género del usuario, si el año lo informa."""
    if "genero" not in viajes.columns:
        return None
    conteo = viajes["genero"].fillna("SIN DATO").value_counts()
    return pd.DataFrame({"viajes": conteo, "proporcion": (conteo / conteo.sum()).round(3)})
