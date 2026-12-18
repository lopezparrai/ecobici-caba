# Resumen generado por run_all.py

Archivo analizado: `recorridos_2025.zip`

## Cifras principales

- Viajes válidos: **3.152.242**, del 01/01/2025 al 31/12/2025.
- Viajes por día: 10.327 en días hábiles y 4.393 los fines de semana.
- Estaciones con salidas: 403.
- Duración mediana: 16,1 minutos.
- Viajes que vuelven a la misma estación: 8,7 %.
- Mes con más uso: 10/2025 (11.099 viajes por día); con menos: 06/2025 (5.015).
- Usuarios distintos: 285.462.

## Estaciones que más se vacían (más salidas que llegadas, mínimo 500 salidas)

- 114 - TORRE MACRO (114): balance -789 (-14,3 %)
- 300 - Jose Artigas (393): balance -1.396 (-12,7 %)
- 232 - Sucre y Martinez (349): balance -443 (-10,3 %)
- 094 - GÚZMAN (94): balance -1.823 (-9,0 %)
- 313 - De Los Incas (400): balance -877 (-8,9 %)

## Estaciones que más se llenan

- 051 - PLAZA SUDAMERICA (548): balance +1.386 (14,0 %)
- 340 - PLAZA NUEVA POMPEYA (302): balance +1.269 (12,0 %)
- 361 - Plaza Don Segundo Sombra (265): balance +673 (11,0 %)
- 123 - BASUALDO Y RODO (207): balance +448 (10,3 %)
- 309 - UTN II (301): balance +773 (7,7 %)

## Flujos entre barrios más frecuentes

| barrio_origen   | barrio_destino   |   viajes | mismo_barrio   |   proporcion |
|:----------------|:-----------------|---------:|:---------------|-------------:|
| Palermo         | Palermo          |   282209 | True           |   0.0901917  |
| Caballito       | Caballito        |    75581 | True           |   0.0241551  |
| Belgrano        | Belgrano         |    61733 | True           |   0.0197294  |
| Palermo         | Recoleta         |    60778 | False          |   0.0194242  |
| Recoleta        | Recoleta         |    59320 | True           |   0.0189582  |
| Recoleta        | Palermo          |    56313 | False          |   0.0179972  |
| Puerto Madero   | Puerto Madero    |    42031 | True           |   0.0134328  |
| Balvanera       | Balvanera        |    41557 | True           |   0.0132813  |
| Palermo         | Belgrano         |    37332 | False          |   0.011931   |
| Belgrano        | Palermo          |    36638 | False          |   0.0117092  |
| Nuñez           | Nuñez            |    32679 | True           |   0.0104439  |
| Villa Crespo    | Villa Crespo     |    30001 | True           |   0.00958808 |
| Almagro         | Almagro          |    25988 | True           |   0.00830556 |
| Saavedra        | Saavedra         |    25938 | True           |   0.00828958 |
| Villa Crespo    | Caballito        |    24555 | False          |   0.00784758 |

## Duración por tipo de día (minutos)

| tipo_de_dia   |           count |   mean |   std |   min |   25% |   50% |   75% |   90% |   max |
|:--------------|----------------:|-------:|------:|------:|------:|------:|------:|------:|------:|
| Día hábil     |      2.6954e+06 |   19.7 |  19.3 |     1 |   9.3 |  15.1 |  24.3 |  35.8 |   360 |
| Fin de semana | 456840          |   32.9 |  30   |     1 |  14.5 |  25.5 |  42.1 |  62   |   360 |

## Viajes por género informado

| genero    |   viajes |   proporcion |
|:----------|---------:|-------------:|
| MASCULINO |  1942716 |        0.616 |
| FEMENINO  |  1019053 |        0.323 |
| OTRO      |   181873 |        0.058 |
| SIN DATO  |     8600 |        0.003 |

## Informe de calidad de datos

Filas leídas: 3.156.182. Filas válidas: 3.152.242 (99,9 %).

| problema                                                                      |   filas |   % de filas |
|:------------------------------------------------------------------------------|--------:|-------------:|
| viaje de más de 6 horas                                                       |    3931 |         0.12 |
| coordenadas de la estación de destino fuera de CABA o vacías (no se descarta) |     176 |         0.01 |
| duración informada difiere en más de 2 min de la calculada (no se descarta)   |       8 |         0    |
| duración cero o negativa (destino antes que origen)                           |       8 |         0    |
| estación de origen o destino vacía                                            |       1 |         0    |
| viaje de menos de 1 minuto                                                    |       0 |         0    |
| fecha de origen o destino ilegible                                            |       0 |         0    |
| id de recorrido duplicado                                                     |       0 |         0    |
| coordenadas de la estación de origen fuera de CABA o vacías (no se descarta)  |       0 |         0    |
