# Resumen de altas de usuarios (generado por run_all.py)

Archivo analizado: `usuarios_ecobici_2025.csv`

## Cifras principales

- Altas válidas: **192.674**, del 01/01/2025 al 31/12/2025 (528 por día).
- Mes con más altas: 01/2025 (22.896); con menos: 06/2025 (9.340).
- Edad mediana: 27 años.
- Registradas con DNI: 87,3 %.

## Género informado

| genero    |   altas |    % |
|:----------|--------:|-----:|
| Masculino |   88966 | 46.2 |
| Femenino  |   81724 | 42.4 |
| Otro      |   21984 | 11.4 |

## Altas con DNI por género

| genero    |   altas |   % con DNI |
|:----------|--------:|------------:|
| Femenino  |   81724 |        97.9 |
| Masculino |   88966 |        97.9 |
| Otro      |   21984 |         4.8 |

## Altas por grupo de edad y género

| grupo_edad   |   Femenino |   Masculino |   Otro |
|:-------------|-----------:|------------:|-------:|
| 16-24        |      31345 |       38681 |   4391 |
| 25-34        |      23417 |       25955 |  10094 |
| 35-44        |      12842 |       12392 |   4507 |
| 45-54        |       9297 |        7504 |   1857 |
| 55-64        |       3569 |        3332 |    852 |
| 65-90        |       1209 |        1057 |    254 |

## Informe de calidad de datos

Filas leídas: 192.674. Filas válidas: 192.674.

| problema                                                  |   filas |   % de filas |
|:----------------------------------------------------------|--------:|-------------:|
| edad no válida en total (se deja vacía, no se descarta)   |     119 |         0.06 |
| edad mayor a 90                                           |      97 |         0.05 |
| edad escrita con separador de miles (por ejemplo '1,826') |      17 |         0.01 |
| edad entre 0 y 15                                         |       4 |         0    |
| edad negativa                                             |       1 |         0    |
| fecha de alta ilegible (se descarta)                      |       0 |         0    |
| id de usuario duplicado (se descarta)                     |       0 |         0    |
