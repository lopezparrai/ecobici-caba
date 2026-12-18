"""Corre el análisis completo de Ecobici de punta a punta.

Uso:
    python run_all.py --recorridos data/raw/recorridos_2025.zip --barrios data/raw/barrios.geojson
    python run_all.py --usuarios data/raw/usuarios_ecobici_2025.csv

Se puede pasar cualquiera de las dos partes, o las dos juntas.

Genera:
    reports/figuras/*.png        gráficos y mapas
    reports/tablas/*.csv         tablas de resultados
    reports/resumen.md           resumen de los viajes, con su informe de calidad
    reports/resumen_usuarios.md  resumen de las altas de usuarios, con su informe de calidad
    data/processed/viajes.parquet  recorridos limpios, para el notebook
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from src import analisis, graficos, usuarios  # noqa: E402
from src.limpieza import leer_recorridos, limpiar  # noqa: E402


def _num(x: float, dec: int = 0) -> str:
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def escribir_resumen(ruta, resumen, calidad, por_mes, tabla_est, flujos, dur, genero, origen):
    est_vacian = tabla_est[tabla_est["salidas"] >= 500].nsmallest(5, "balance_pct")
    est_llenan = tabla_est[tabla_est["salidas"] >= 500].nlargest(5, "balance_pct")
    mes_max = por_mes.loc[por_mes["viajes_por_dia"].idxmax()]
    mes_min = por_mes.loc[por_mes["viajes_por_dia"].idxmin()]

    def nombre(fila):
        return f"{fila.get('nombre', '')} ({fila['id_estacion']})".strip()

    lineas = [
        "# Resumen generado por run_all.py",
        "",
        f"Archivo analizado: `{origen}`",
        "",
        "## Cifras principales",
        "",
        f"- Viajes válidos: **{_num(resumen['viajes'])}**, del {resumen['primer_viaje']:%d/%m/%Y} "
        f"al {resumen['ultimo_viaje']:%d/%m/%Y}.",
        f"- Viajes por día: {_num(resumen['viajes_por_dia_habil'])} en días hábiles y "
        f"{_num(resumen['viajes_por_dia_fin_de_semana'])} los fines de semana.",
        f"- Estaciones con salidas: {_num(resumen['estaciones_origen'])}.",
        f"- Duración mediana: {_num(resumen['duracion_mediana_min'], 1)} minutos.",
        f"- Viajes que vuelven a la misma estación: {_num(resumen['proporcion_ida_y_vuelta'] * 100, 1)} %.",
        f"- Mes con más uso: {mes_max['mes']:%m/%Y} ({_num(mes_max['viajes_por_dia'])} viajes por día); "
        f"con menos: {mes_min['mes']:%m/%Y} ({_num(mes_min['viajes_por_dia'])}).",
    ]
    if "usuarios_distintos" in resumen:
        lineas.append(f"- Usuarios distintos: {_num(resumen['usuarios_distintos'])}.")

    lineas += ["", "## Estaciones que más se vacían (más salidas que llegadas, mínimo 500 salidas)", ""]
    lineas += [f"- {nombre(f)}: balance {_num(f['balance'])} ({_num(f['balance_pct'] * 100, 1)} %)"
               for _, f in est_vacian.iterrows()]
    lineas += ["", "## Estaciones que más se llenan", ""]
    lineas += [f"- {nombre(f)}: balance +{_num(f['balance'])} ({_num(f['balance_pct'] * 100, 1)} %)"
               for _, f in est_llenan.iterrows()]

    if flujos is not None:
        lineas += ["", "## Flujos entre barrios más frecuentes", "", flujos.to_markdown(index=False)]
    lineas += ["", "## Duración por tipo de día (minutos)", "", dur.to_markdown()]
    if genero is not None:
        lineas += ["", "## Viajes por género informado", "", genero.to_markdown()]

    lineas += [
        "",
        "## Informe de calidad de datos",
        "",
        f"Filas leídas: {_num(calidad.filas_leidas)}. Filas válidas: {_num(calidad.filas_finales)} "
        f"({_num(calidad.filas_finales / calidad.filas_leidas * 100, 1)} %).",
        "",
        calidad.como_tabla().assign(proporcion=lambda t: (t["proporcion"] * 100).round(2))
        .rename(columns={"proporcion": "% de filas"}).to_markdown(index=False),
        "",
    ]
    Path(ruta).write_text("\n".join(lineas), encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--recorridos", help="CSV (o .zip) de recorridos de BA Data")
    p.add_argument("--usuarios", help="CSV de altas de usuarios de BA Data")
    p.add_argument("--barrios", help="GeoJSON de barrios de BA Data (opcional, para los mapas por barrio)")
    p.add_argument("--salida", default=str(RAIZ / "reports"), help="Carpeta de salida")
    p.add_argument("--muestra", type=int, help="Leer solo las primeras N filas (para probar rápido)")
    args = p.parse_args(argv)
    if not (args.recorridos or args.usuarios):
        p.error("Pasá al menos --recorridos o --usuarios")

    salida = Path(args.salida)
    (salida / "tablas").mkdir(parents=True, exist_ok=True)
    if args.recorridos:
        correr_recorridos(args, salida)
    if args.usuarios:
        correr_usuarios(args.usuarios, salida)
    print(f"Listo. Resultados en {salida}")


def correr_recorridos(args, salida: Path) -> None:
    figuras, tablas = salida / "figuras", salida / "tablas"
    print("Leyendo recorridos...")
    crudo = leer_recorridos(args.recorridos, nrows=args.muestra)
    viajes, calidad = limpiar(crudo)
    del crudo
    print(f"  {calidad.filas_leidas:,} filas leídas, {calidad.filas_finales:,} viajes válidos")

    procesados = RAIZ / "data" / "processed"
    procesados.mkdir(parents=True, exist_ok=True)
    viajes.to_parquet(procesados / "viajes.parquet", index=False)

    print("Calculando métricas...")
    resumen = analisis.resumen_general(viajes)
    por_mes = analisis.viajes_por_mes(viajes)
    matriz = analisis.matriz_hora_dia(viajes)
    tabla_est = analisis.estaciones(viajes)
    dur = analisis.duraciones(viajes)
    genero = analisis.proporcion_genero(viajes)

    calidad.como_tabla().to_csv(tablas / "calidad_de_datos.csv", index=False)
    por_mes.to_csv(tablas / "viajes_por_mes.csv", index=False)
    matriz.round(2).to_csv(tablas / "matriz_hora_dia.csv")
    tabla_est.to_csv(tablas / "estaciones.csv", index=False)

    print("Graficando...")
    graficos.grafico_calidad(calidad.como_tabla(), figuras)
    graficos.grafico_mensual(por_mes, figuras)
    graficos.mapa_calor_hora_dia(matriz, figuras)
    graficos.curva_habil_vs_finde(matriz, figuras)
    graficos.top_estaciones(tabla_est, figuras)
    graficos.histograma_duracion(viajes, figuras)

    barrios, flujos = None, None
    if {"lat", "lon"} <= set(tabla_est.columns):
        est_gdf = analisis.estaciones_gdf(tabla_est)
        if args.barrios:
            barrios = analisis.leer_barrios(args.barrios)
            est_gdf = analisis.asignar_barrio(est_gdf, barrios)
            uso = analisis.uso_por_barrio(est_gdf, barrios)
            uso.drop(columns="geometry").to_csv(tablas / "uso_por_barrio.csv", index=False)
            flujos = analisis.flujos_entre_barrios(viajes, est_gdf)
            flujos.to_csv(tablas / "flujos_entre_barrios.csv", index=False)
            graficos.mapa_barrios(uso, figuras)
        graficos.mapa_balance(est_gdf, barrios, figuras)
    else:
        print("  El archivo no trae coordenadas de estaciones: se omiten los mapas.")

    escribir_resumen(salida / "resumen.md", resumen, calidad, por_mes, tabla_est, flujos, dur, genero,
                     Path(args.recorridos).name)


def correr_usuarios(ruta: str, salida: Path) -> None:
    figuras, tablas = salida / "figuras", salida / "tablas"
    print("Leyendo usuarios...")
    u, calidad = usuarios.limpiar_usuarios(usuarios.leer_usuarios(ruta))
    print(f"  {calidad.filas_leidas:,} altas leídas, {calidad.filas_finales:,} válidas")

    resumen = usuarios.resumen_usuarios(u)
    por_mes = usuarios.altas_por_mes(u)
    edad_genero = usuarios.altas_genero_edad(u)
    dni = usuarios.dni_por_genero(u)
    genero = u["genero"].value_counts()

    por_mes.to_csv(tablas / "usuarios_altas_por_mes.csv", index=False)
    edad_genero.to_csv(tablas / "usuarios_edad_genero.csv")
    dni.to_csv(tablas / "usuarios_dni_por_genero.csv")
    calidad.como_tabla().to_csv(tablas / "usuarios_calidad_de_datos.csv", index=False)

    graficos.altas_mensuales(por_mes, figuras)
    graficos.altas_por_edad_genero(edad_genero, figuras)
    graficos.dni_por_genero(dni, figuras)

    mes_max = por_mes.loc[por_mes["altas"].idxmax()]
    mes_min = por_mes.loc[por_mes["altas"].idxmin()]
    lineas = [
        "# Resumen de altas de usuarios (generado por run_all.py)",
        "",
        f"Archivo analizado: `{Path(ruta).name}`",
        "",
        "## Cifras principales",
        "",
        f"- Altas válidas: **{_num(resumen['altas'])}**, del {resumen['primer_alta']:%d/%m/%Y} "
        f"al {resumen['ultima_alta']:%d/%m/%Y} ({_num(resumen['altas_por_dia'])} por día).",
        f"- Mes con más altas: {mes_max['mes']:%m/%Y} ({_num(mes_max['altas'])}); "
        f"con menos: {mes_min['mes']:%m/%Y} ({_num(mes_min['altas'])}).",
        f"- Edad mediana: {_num(resumen['edad_mediana'])} años.",
        f"- Registradas con DNI: {_num(resumen['proporcion_con_dni'] * 100, 1)} %.",
        "",
        "## Género informado",
        "",
        pd.DataFrame({"altas": genero, "%": (genero / genero.sum() * 100).round(1)}).to_markdown(),
        "",
        "## Altas con DNI por género",
        "",
        dni.assign(con_dni=lambda t: (t["con_dni"] * 100).round(1)).rename(columns={"con_dni": "% con DNI"}).to_markdown(),
        "",
        "## Altas por grupo de edad y género",
        "",
        edad_genero.to_markdown(),
        "",
        "## Informe de calidad de datos",
        "",
        f"Filas leídas: {_num(calidad.filas_leidas)}. Filas válidas: {_num(calidad.filas_finales)}.",
        "",
        calidad.como_tabla().assign(proporcion=lambda t: (t["proporcion"] * 100).round(2))
        .rename(columns={"proporcion": "% de filas"}).to_markdown(index=False),
        "",
    ]
    (salida / "resumen_usuarios.md").write_text("\n".join(lineas), encoding="utf-8")


if __name__ == "__main__":
    main()
