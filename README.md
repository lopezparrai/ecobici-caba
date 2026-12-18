# Ecobici en CABA: cuándo, dónde y cómo se usa la bici pública

Análisis de los recorridos de 2025 del sistema de bicicletas públicas de la Ciudad de Buenos Aires con Python, pandas y GeoPandas.

## Pregunta de negocio

¿Cuándo y dónde se concentra el uso de Ecobici, y qué estaciones necesitan **rebalanceo** (mover bicicletas en camión) porque se vacían o se llenan?

Preguntas concretas:

1. ¿Cuántos viajes por día hay y cómo cambia el uso a lo largo del año?
2. ¿En qué horarios se usa? ¿El día hábil se parece al fin de semana?
3. ¿Qué estaciones y barrios concentran los viajes?
4. ¿Qué estaciones pierden más bicis de las que reciben?
5. ¿Qué tan confiables son los datos originales y qué hubo que descartar?

## Resultados

### Altas de usuarios 2025

Detalle en [`notebooks/usuarios_2025.ipynb`](notebooks/usuarios_2025.ipynb) y [`reports/resumen_usuarios.md`](reports/resumen_usuarios.md).

- En 2025 se registraron **192.674 personas**, unas 528 por día.
- El registro es estacional: **enero tuvo 2,5 veces más altas que junio** (22.896 contra 9.340).
- Los domingos se registra un 30 % más de gente que los lunes.
- La base es joven: la **edad mediana es 27 años**. Hasta los 34 años se registran más hombres; desde los 35, más mujeres.
- **Hallazgo de calidad:** el género "Otro" casi nunca tiene DNI (4,8 %, contra 97,9 % en femenino y masculino). Todo indica que "Otro" no es una respuesta sobre género sino un registro hecho con otro documento, y que conviene tratarlo aparte en cualquier análisis por género. Las altas sin DNI suben en diciembre y enero (15 %) y bajan en julio (9 %).
- Los datos de registro son de buena calidad: sin duplicados ni fechas inválidas, y solo 119 edades imposibles (negativas, de más de 90 años o escritas como `1,826`).

![Altas con DNI por género](reports/figuras/12_dni_por_genero.png)
![Altas por edad y género](reports/figuras/11_altas_edad_genero.png)

### Viajes 2025

Detalle en [`notebooks/ecobici_analisis.ipynb`](notebooks/ecobici_analisis.ipynb) y [`reports/resumen.md`](reports/resumen.md). Son **3.152.242 viajes** del 1 de enero al 31 de diciembre de 2025, hechos por 285.462 usuarios distintos.

- **Es un medio de transporte, no solo de paseo.** Un día hábil tiene 10.327 viajes y un día de fin de semana 4.393 (2,4 veces menos). El pico es a las 17 y 18 h, con casi 1.000 viajes por hora, el doble que el pico de la mañana (8 h, unos 480). El fin de semana no hay pico de mañana: el uso sube despacio hasta las 16 y 17 h.
- **Los viajes del fin de semana duran mucho más.** La mediana es de 15 minutos en día hábil y de 25,5 minutos el fin de semana; el 10 % más largo pasa de 36 y de 62 minutos.
- **El uso cae a la mitad en invierno.** Octubre fue el mes de más uso (11.099 viajes por día) y junio el de menos (5.015). Junio también es el mes con menos altas de usuarios nuevos. El frío y la lluvia son la explicación probable, pero falta cruzarlo con datos del clima para confirmarlo.
- **Palermo concentra el sistema.** Tiene 46 estaciones y el 16,5 % de las salidas. Solo los viajes que empiezan y terminan dentro de Palermo son el 9 % del total. Entre barrios distintos, el ida y vuelta más fuerte es Palermo y Recoleta (unos 117.000 viajes sumando los dos sentidos).
- **Rebalanceo: el centro-oeste se vacía y el sur se llena.** Villa Ortúzar (−6,6 %) y Chacarita (−5,2 %) pierden más bicis de las que reciben. Villa Riachuelo (+14,0 %), Nueva Pompeya (+8,3 %), Mataderos y Villa Lugano (+5 %) reciben más de las que salen. La estación Guzmán, en Chacarita, termina el año con 1.823 bicis menos: unas 5 por día que alguien tiene que reponer. Una hipótesis a validar con el balance por hora: viajes de ida en bici y vuelta en otro medio.
- **Los datos son de buena calidad:** queda el 99,9 % de las filas. El problema principal son 3.931 viajes de más de 6 horas (0,12 %), que se descartan porque suelen ser bicis devueltas tarde.
- **Para tener en cuenta:** el 61,6 % de los viajes los hacen usuarios de género masculino, bastante más que su peso en las altas de 2025 (46,2 %). No es la misma población (las altas son solo los usuarios nuevos del año), así que es una pista para investigar, no una conclusión.

![Día hábil contra fin de semana](reports/figuras/03_habil_vs_finde.png)
![Balance de bicis por estación](reports/figuras/05_mapa_balance_estaciones.png)

### Qué le recomendaría a quien opera el sistema

1. Priorizar en el rebalanceo las estaciones que más bicis pierden en el año: Guzmán, Federico Lacroze y Fitz Roy (Chacarita) y José Artigas (Villa Ortúzar). Medir el balance por franja horaria para decidir a qué hora mandar los camiones.
2. Usar el invierno, cuando el uso cae a la mitad, para mantenimiento de bicis y estaciones.
3. Revisar el registro de género "Otro", que casi nunca tiene DNI, antes de usar el género en cualquier análisis.

## Datos

Fuente: [Buenos Aires Data](https://data.buenosaires.gob.ar/dataset/bicicletas-publicas/resource/juqdkmgo-222-resource), Gobierno de la Ciudad de Buenos Aires. Datos abiertos.

| Archivo | Dónde ponerlo |
|---|---|
| Recorridos realizados 2025 (el .zip, sin descomprimir) | `data/raw/recorridos_2025.zip` |
| Usuarios Ecobici 2025 (CSV) | `data/raw/usuarios_ecobici_2025.csv` |
| Barrios (GeoJSON) | `data/raw/barrios.geojson` |

Los datos originales no se suben al repositorio (ver `.gitignore`): se descargan de la fuente.

## Cómo correrlo

```bash
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

python run_all.py --recorridos data/raw/recorridos_2025.zip --barrios data/raw/barrios.geojson \
                  --usuarios data/raw/usuarios_ecobici_2025.csv
jupyter notebook notebooks/ecobici_analisis.ipynb
```

El script lee solo las columnas que usa, así el archivo de viajes entra en la memoria de una computadora común. Para probar rápido con una parte: `python run_all.py --recorridos ... --muestra 200000`. Cada parte se puede correr sola, por ejemplo solo `--usuarios`.

Pruebas de la limpieza: `pytest -q`.

## Estructura

```
ecobici-caba/
├── run_all.py                  # corre todo: limpieza, métricas, gráficos y resumen
├── src/
│   ├── limpieza.py             # lectura, normalización de columnas y reglas de calidad
│   ├── analisis.py             # métricas de viajes por mes, hora, estación y barrio
│   ├── usuarios.py             # limpieza y métricas de las altas de usuarios
│   └── graficos.py             # gráficos y mapas
├── notebooks/
│   ├── ecobici_analisis.ipynb  # viajes: el análisis contado paso a paso
│   └── usuarios_2025.ipynb     # altas de usuarios 2025, con resultados
├── tests/test_limpieza.py      # pruebas de cada regla de limpieza
├── data/raw/                   # archivos originales (no se versionan)
└── reports/                    # figuras, tablas y resumen.md
```

## Decisiones de limpieza de los viajes

| Regla | Por qué |
|---|---|
| Columnas renombradas a un esquema único | Cada año de BA Data trae nombres distintos (mayúsculas, tildes, sufijos). |
| Ids de estación como número (`2BAEcobici` → `2`) | Para cruzar origen y destino sin errores de texto. |
| Duración recalculada desde las fechas | La columna original viene como texto y en distintos formatos; se informa cuántas filas no coinciden. |
| Se descartan viajes de menos de 1 minuto | Suelen ser retiros y devoluciones inmediatas, no viajes. |
| Se descartan viajes de más de 6 horas | Suelen ser bicis devueltas tarde y distorsionan las duraciones. |
| Se descartan duplicados, fechas ilegibles y estaciones vacías | No se pueden ubicar ni en el tiempo ni en el mapa. |
| Coordenadas fuera de CABA se dejan vacías | El viaje cuenta para las métricas, pero la estación no se dibuja mal en el mapa. |

Cada regla queda contada en el informe de calidad de `reports/resumen.md`.

## Herramientas

Python, pandas, GeoPandas (unión espacial de estaciones y barrios), matplotlib, seaborn, pytest.

## Autor

Ignacio Lopez Parra, Data Analyst.
