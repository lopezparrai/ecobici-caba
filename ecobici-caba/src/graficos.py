"""Gráficos y mapas del informe. Cada función guarda un PNG y devuelve la ruta."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

AZUL = "#2a6f97"
GRIS = "#8d99ae"

plt.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "font.size": 10,
})

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def _miles(x, _pos=None) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _guardar(fig, carpeta: Path, nombre: str) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    fig.savefig(ruta)
    plt.close(fig)
    return ruta


def grafico_mensual(por_mes: pd.DataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4))
    etiquetas = [f"{MESES[m.month - 1]}\n{m.year}" if m.month == 1 or i == 0 else MESES[m.month - 1]
                 for i, m in enumerate(por_mes["mes"])]
    ax.bar(etiquetas, por_mes["viajes_por_dia"], color=AZUL)
    ax.set_title("Viajes por día promedio, mes a mes")
    ax.set_ylabel("Viajes por día")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_miles))
    return _guardar(fig, carpeta, "01_viajes_por_mes.png")


def mapa_calor_hora_dia(matriz: pd.DataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(11, 3.8))
    sns.heatmap(matriz, cmap="Blues", ax=ax, cbar_kws={"label": "Viajes promedio"}, linewidths=0.3)
    ax.set_title("¿Cuándo se usa Ecobici? Viajes promedio por hora de salida")
    ax.set_xlabel("Hora de salida")
    ax.set_ylabel("")
    return _guardar(fig, carpeta, "02_hora_por_dia.png")


def curva_habil_vs_finde(matriz: pd.DataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(matriz.columns, matriz.iloc[:5].mean(), color=AZUL, lw=2.5, label="Día hábil")
    ax.plot(matriz.columns, matriz.iloc[5:].mean(), color=GRIS, lw=2.5, label="Fin de semana")
    ax.set_title("Día hábil y fin de semana tienen perfiles distintos")
    ax.set_xlabel("Hora de salida")
    ax.set_ylabel("Viajes promedio por hora")
    ax.set_xticks(range(0, 24, 2))
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_miles))
    ax.legend(frameon=False)
    return _guardar(fig, carpeta, "03_habil_vs_finde.png")


def top_estaciones(tabla: pd.DataFrame, carpeta: Path, n: int = 15) -> Path:
    top = tabla.nlargest(n, "salidas").iloc[::-1]
    etiquetas = top["nombre"].fillna(top["id_estacion"].astype(str)) if "nombre" in top else top["id_estacion"].astype(str)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(etiquetas.astype(str), top["salidas"], color=AZUL)
    ax.set_title(f"Las {n} estaciones con más salidas")
    ax.set_xlabel("Viajes que salen de la estación")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_miles))
    return _guardar(fig, carpeta, "04_top_estaciones.png")


def mapa_balance(est_gdf: gpd.GeoDataFrame, barrios: gpd.GeoDataFrame | None, carpeta: Path) -> Path:
    """Estaciones coloreadas por balance: rojo se vacía, azul se llena."""
    fig, ax = plt.subplots(figsize=(8, 8))
    if barrios is not None:
        barrios.plot(ax=ax, color="#f4f4f4", edgecolor="#bdbdbd", linewidth=0.6)
    limite = est_gdf["balance_pct"].abs().quantile(0.95)
    est_gdf.sort_values("salidas").plot(
        ax=ax, column="balance_pct", cmap="RdBu", vmin=-limite, vmax=limite,
        markersize=(est_gdf.sort_values("salidas")["salidas"] / est_gdf["salidas"].max() * 120 + 6),
        edgecolor="white", linewidth=0.3, legend=True,
        legend_kwds={"label": "Balance: (llegadas - salidas) / movimientos", "shrink": 0.6,
                     "format": mticker.PercentFormatter(1.0, decimals=0)},
    )
    ax.set_title("¿Qué estaciones se vacían y cuáles se llenan?\nRojo: salen más bicis de las que llegan. Tamaño: salidas.")
    ax.set_axis_off()
    return _guardar(fig, carpeta, "05_mapa_balance_estaciones.png")


def mapa_barrios(uso_barrios: gpd.GeoDataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 8))
    uso_barrios.plot(ax=ax, column="salidas", cmap="Blues", edgecolor="white", linewidth=0.6, legend=True,
                     legend_kwds={"label": "Viajes que salen del barrio", "shrink": 0.6,
                                  "format": mticker.FuncFormatter(_miles)},
                     missing_kwds={"color": "#eeeeee"})
    for _, fila in uso_barrios.nlargest(6, "salidas").iterrows():
        punto = fila.geometry.representative_point()
        ax.annotate(fila["barrio"], (punto.x, punto.y), ha="center", fontsize=8, color="#1b1b1b")
    ax.set_title("Salidas de Ecobici por barrio")
    ax.set_axis_off()
    return _guardar(fig, carpeta, "06_mapa_barrios.png")


def histograma_duracion(viajes: pd.DataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4))
    finde = viajes["dia_semana"] >= 5
    bins = range(0, 91, 2)
    ax.hist(viajes.loc[~finde, "duracion_min"].clip(upper=90), bins=bins, density=True, alpha=0.75,
            color=AZUL, label="Día hábil")
    ax.hist(viajes.loc[finde, "duracion_min"].clip(upper=90), bins=bins, density=True, alpha=0.55,
            color=GRIS, label="Fin de semana")
    ax.set_title("Duración de los viajes (90 min o más, agrupados al final)")
    ax.set_xlabel("Minutos")
    ax.set_ylabel("Proporción de viajes")
    ax.legend(frameon=False)
    return _guardar(fig, carpeta, "07_duracion.png")


def grafico_calidad(tabla_calidad: pd.DataFrame, carpeta: Path) -> Path:
    datos = tabla_calidad[tabla_calidad["filas"] > 0].iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, max(2.5, 0.45 * len(datos))))
    ax.barh(datos["problema"], datos["proporcion"] * 100, color="#c8553d")
    ax.set_title("Problemas de calidad encontrados en el archivo original")
    ax.set_xlabel("% de las filas leídas")
    return _guardar(fig, carpeta, "00_calidad_de_datos.png")


# ---------- Usuarios ----------

COLORES_GENERO = {"Femenino": "#c8553d", "Masculino": AZUL, "Otro": GRIS, "Sin dato": "#cccccc"}


def altas_mensuales(por_mes: pd.DataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar([MESES[m.month - 1] for m in por_mes["mes"]], por_mes["altas"], color=AZUL)
    ax.set_title("Nuevos usuarios registrados por mes")
    ax.set_ylabel("Altas")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_miles))
    return _guardar(fig, carpeta, "10_altas_por_mes.png")


def altas_por_edad_genero(tabla: pd.DataFrame, carpeta: Path) -> Path:
    columnas = [c for c in ["Femenino", "Masculino", "Otro"] if c in tabla.columns]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    tabla[columnas].plot.bar(ax=ax, color=[COLORES_GENERO[c] for c in columnas], width=0.8, rot=0)
    ax.set_title("Altas por grupo de edad y género informado")
    ax.set_xlabel("Edad")
    ax.set_ylabel("Altas")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_miles))
    ax.legend(frameon=False, title=None)
    return _guardar(fig, carpeta, "11_altas_edad_genero.png")


def dni_por_genero(tabla: pd.DataFrame, carpeta: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.barh(tabla.index, tabla["con_dni"] * 100, color=[COLORES_GENERO.get(g, GRIS) for g in tabla.index])
    for i, v in enumerate(tabla["con_dni"]):
        ax.text(v * 100 + 1, i, f"{v * 100:.0f} %", va="center")
    ax.set_xlim(0, 110)
    ax.set_title("Altas registradas con DNI, por género informado")
    ax.set_xlabel("% con DNI")
    return _guardar(fig, carpeta, "12_dni_por_genero.png")
