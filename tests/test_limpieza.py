"""Pruebas de la limpieza con un CSV chico inventado (no son datos reales).

Cubren los formatos que cambian entre años de BA Data y cada regla de descarte.
"""

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.limpieza import leer_recorridos, limpiar  # noqa: E402

CSV = """Id_recorrido,duracion_recorrido,fecha_origen_recorrido,id_estacion_origen,nombre_estacion_origen,long_estacion_origen,lat_estacion_origen,fecha_destino_recorrido,id_estacion_destino,nombre_estacion_destino,long_estacion_destino,lat_estacion_destino,id_usuario,modelo_bicicleta,Género
1BAEcobici,"1,200",2024-03-04 08:00:00,2BAEcobici,Retiro,-58.3747,-34.5922,2024-03-04 08:20:00,14BAEcobici,Pacifico,-58.4262,-34.5776,100BAEcobici,ICONIC,FEMALE
2BAEcobici,600,2024-03-04 09:00:00,14BAEcobici,Pacifico,-58.4262,-34.5776,2024-03-04 09:10:00,2BAEcobici,Retiro,-58.3747,-34.5922,101BAEcobici,FIT,MALE
2BAEcobici,600,2024-03-04 09:00:00,14BAEcobici,Pacifico,-58.4262,-34.5776,2024-03-04 09:10:00,2BAEcobici,Retiro,-58.3747,-34.5922,101BAEcobici,FIT,MALE
3BAEcobici,30,2024-03-04 10:00:00,2BAEcobici,Retiro,-58.3747,-34.5922,2024-03-04 10:00:30,2BAEcobici,Retiro,-58.3747,-34.5922,102BAEcobici,FIT,OTHER
4BAEcobici,0,2024-03-05 10:00:00,2BAEcobici,Retiro,-58.3747,-34.5922,2024-03-05 09:00:00,14BAEcobici,Pacifico,-58.4262,-34.5776,103BAEcobici,FIT,MALE
5BAEcobici,90000,2024-03-05 10:00:00,2BAEcobici,Retiro,-58.3747,-34.5922,2024-03-06 11:00:00,14BAEcobici,Pacifico,-58.4262,-34.5776,104BAEcobici,FIT,MALE
6BAEcobici,900,no-es-fecha,2BAEcobici,Retiro,-58.3747,-34.5922,2024-03-05 10:15:00,14BAEcobici,Pacifico,-58.4262,-34.5776,105BAEcobici,FIT,MALE
7BAEcobici,900,2024-03-09 18:00:00,,Sin estación,,,2024-03-09 18:15:00,14BAEcobici,Pacifico,-58.4262,-34.5776,106BAEcobici,FIT,FEMALE
8BAEcobici,900,2024-03-09 18:00:00,99BAEcobici,Estación rara,0,0,2024-03-09 18:15:00,2BAEcobici,Retiro,-58.3747,-34.5922,107BAEcobici,FIT,FEMALE
"""


@pytest.fixture
def limpio_y_reporte(tmp_path):
    ruta = tmp_path / "recorridos.csv"
    ruta.write_text(CSV, encoding="utf-8")
    return limpiar(leer_recorridos(ruta))


def test_columnas_normalizadas(tmp_path):
    ruta = tmp_path / "r.csv"
    ruta.write_text(CSV, encoding="utf-8")
    df = leer_recorridos(ruta)
    assert {"fecha_origen", "id_estacion_origen", "lon_estacion_origen", "genero"} <= set(df.columns)


def test_filas_validas(limpio_y_reporte):
    limpio, rep = limpio_y_reporte
    assert rep.filas_leidas == 9
    # Quedan: 1, 2 (sin su duplicado) y 8 (coordenadas malas no descartan).
    assert sorted(limpio["id_estacion_origen"].tolist()) == [2, 14, 99]
    assert rep.filas_finales == 3


def test_cada_problema_contado(limpio_y_reporte):
    _, rep = limpio_y_reporte
    p = rep.problemas
    assert p["id de recorrido duplicado"] == 1
    assert p["viaje de menos de 1 minuto"] == 1
    assert p["duración cero o negativa (destino antes que origen)"] == 1
    assert p["viaje de más de 6 horas"] == 1
    assert p["fecha de origen o destino ilegible"] == 1
    assert p["estación de origen o destino vacía"] == 1


def test_ids_y_tipos(limpio_y_reporte):
    limpio, _ = limpio_y_reporte
    assert limpio["id_estacion_origen"].dtype == "Int64"
    assert limpio.loc[limpio["id_estacion_origen"] == 2, "duracion_min"].iloc[0] == pytest.approx(20)
    assert set(limpio["genero"]) <= {"FEMENINO", "MASCULINO", "OTRO"}


def test_coordenadas_fuera_de_caba_quedan_vacias(limpio_y_reporte):
    limpio, _ = limpio_y_reporte
    rara = limpio[limpio["id_estacion_origen"] == 99].iloc[0]
    assert pd.isna(rara["lat_estacion_origen"])
