# Primera PoC reproducida: Braatz

Experimento exploratorio del rol A ejecutado localmente el 13/12/2026. No se
reejecutó el notebook de Juan: se usó el evaluador nuevo, con 22 clases,
hiperparámetros fijos y partición temporal 60/20/20 purgada. Los valores no son
directamente comparables a sus modelos principales de 19 clases.

**No es evidencia suficiente para aprobar una versión final.** Braatz tiene una
corrida normal de entrenamiento y su test ya se exploró en el Curso 1. Falta Rieth.

## Resultados globales (N=3)

| Modelo | F1 validación | FA/100 h validación | F1 test exploratorio | FA/100 h test exploratorio |
|---|---:|---:|---:|---:|
| Siempre normal | 0.004 | 0.000 | 0.015 | 0.000 |
| PCA T²/SPE | N/A | 0.000 | N/A | 25.716 |
| Regresión logística | 0.354 | 21.978 | 0.393 | 11.645 |
| Random Forest | 0.596 | 21.978 | 0.581 | 41.727 |
| LightGBM (52) | 0.710 | 65.934 | 0.646 | 22.804 |
| LightGBM ventana (156) | 0.651 | 21.978 | 0.649 | 20.378 |

PCA no diagnostica las clases: el F1 multiclase no es aplicable.

## Exposición y lectura crítica

- Validación: **4.55 horas normales**, provenientes de un tramo de `d00`. Un solo episodio equivale a 21.98 FA/100 h. La estimación es muy inestable.
- Test exploratorio: **206.10 horas normales** sumando `d00_te` y prefijos normales. No son cientos de corridas independientes.
- Las referencias y el clasificador se evalúan con los mismos índices; la primera ventana incompleta se descarta.
- Mejor F1 de diagnóstico no implica menos episodios de falsa alarma. La frecuencia de eventos también depende de cuánto se fragmenta una racha: comparar junto con fracción de muestras alarmadas y demora.
- Las ventanas no mejoran el F1 de validación en esta configuración, aunque en el notebook mejoraban otra evaluación. No se ajustaron parámetros para forzar ese resultado.
- El buen resultado temporal de PCA en normal no garantiza generalización: su tasa de falsa alarma aumenta en el test exploratorio.
- Un detector siempre normal tiene cero falsas alarmas y cero detección: por eso ninguna métrica aislada decide la calidad.
- No se eligió N usando el test ni se promovió una versión. Los bundles son referencias experimentales locales.

## Detección frente a diagnóstico, falla por falla

LightGBM con ventana, test exploratorio. Detección es fracción de muestras
con falla activa alarmadas; diagnóstico es fracción con clase correcta.
La demora usa la primera racha de N=3 posterior al onset; cualquier
detección aislada cuenta aquí, sin el criterio de cobertura mínima del notebook.

| Falla | Detección cruda | Detección confirmada | Diagnóstico | Demora (min) |
|---|---:|---:|---:|---:|
| 1 | 0.975 | 0.973 | 0.980 | 66.000 |
| 2 | 0.968 | 0.963 | 0.983 | 81.000 |
| 3 | 0.122 | 0.049 | 0.280 | 45.000 |
| 4 | 0.999 | 0.994 | 0.989 | 6.000 |
| 5 | 0.984 | 0.966 | 0.979 | 9.000 |
| 6 | 0.983 | 0.980 | 0.383 | 48.000 |
| 7 | 0.958 | 0.934 | 0.989 | 33.000 |
| 8 | 0.706 | 0.611 | 0.749 | 72.000 |
| 9 | 0.085 | 0.030 | 0.149 | 219.000 |
| 10 | 0.226 | 0.142 | 0.404 | 171.000 |
| 11 | 0.766 | 0.682 | 0.864 | 24.000 |
| 12 | 0.956 | 0.925 | 0.935 | 12.000 |
| 13 | 0.472 | 0.321 | 0.120 | 27.000 |
| 14 | 0.991 | 0.988 | 0.991 | 30.000 |
| 15 | 0.074 | 0.029 | 0.168 | 45.000 |
| 16 | 0.463 | 0.349 | 0.547 | 75.000 |
| 17 | 0.948 | 0.929 | 0.973 | 75.000 |
| 18 | 0.889 | 0.879 | 0.235 | 6.000 |
| 19 | 0.985 | 0.980 | 0.984 | 39.000 |
| 20 | 0.512 | 0.422 | 0.688 | 258.000 |
| 21 | 0.990 | 0.988 | 0.988 | 30.000 |

**3, 9 y 15:** que aparezca alguna alarma o una demora finita no demuestra
detección útil; comparar con falsas alarmas, cobertura y repetición por corrida.

## Reproducibilidad

- Comandos: `tep/README.md`.
- Protocolo: `docs/tf/protocolo-evaluacion.md`.
- Metadatos, versiones, hashes y tablas completas: `docs/tf/evidence/`.
- Predicciones fila por fila y modelos: `tep/results/braatz-poc/` (ignorados en Git; regenerables).
- No se desplegaron recursos de GCP, ni API TEP, ni alarmas externas.
