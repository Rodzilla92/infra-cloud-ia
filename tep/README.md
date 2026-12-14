# TEP: datos, evaluación y observabilidad (rol A)

Primera contribución al TF del Grupo 3. Esta carpeta no cambia el servidor Iris
de `model/` ni implementa todavía la API, PostgreSQL, el simulador o el Job del
equipo. Proporciona piezas comprobables y un contrato para integrarlos.

## Ejecutar localmente

Desde la raíz del repositorio:

```bash
cd tep
uv run --python 3.12 --with-requirements requirements-dev.txt pytest -q

# 44 archivos públicos, revisión de origen fijada; sin credenciales ni GCP.
uv run --python 3.12 --with-requirements requirements.txt python -m tep_eval download

# Referencias + modelos, hiperparámetros fijos, N=3 por defecto.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 uv run --python 3.12 \
  --with-requirements requirements.txt python -m tep_eval evaluate
```

`data/` y `results/` se ignoran en Git. No se suben datos completos ni modelos.
La descarga registra URL, revisión, dimensiones y SHA256 por archivo. Al evaluar,
se comprueba que los hashes coincidan con el manifiesto local.

En Linux LightGBM puede requerir `libgomp1` del sistema. La suite de CI usa
Ubuntu y datos sintéticos; no descarga el dataset ni accede a GCP.

## Qué produce la PoC

- `results/braatz-poc/summary.json`: métricas globales, particiones, tiempos y hashes.
- `per_run.csv`: detección, diagnóstico, exposición normal, falsas alarmas y demora por corrida.
- `persistence_calibration.csv`: compromiso N=1..5 sobre calibración, no sobre test.
- `predictions.csv`: predicciones alineadas con corrida y muestra, para auditoría.
- `metadata.json` y `source_manifest.json`: versiones y trazabilidad.
- Un bundle `.joblib` por referencia/modelo: estimador, clases, variables,
  tamaño de ventana, umbral y N. Son artefactos experimentales; no se promueven.

Se comparan siempre-normal, PCA T²/SPE, regresión logística, Random Forest,
LightGBM sin ventanas y LightGBM con ventanas. PCA detecta anomalías pero no
diagnostica clases: su F1 multiclase es **no aplicable**, no cero.

## Límites que deben acompañar los resultados

La partición exploratoria dentro de cada archivo de entrenamiento es 60 % para
ajustar, 20 % para calibrar y 20 % para validar, con purga de 9 lecturas en los
límites y descarte del calentamiento inicial. Ninguna ventana comparte lecturas
crudas entre particiones. Aun así, los tramos pertenecen a la **misma corrida**.
No es una validación por corridas independientes ni equivale a una planta nueva.

El test oficial de Braatz ya se exploró en el Curso 1: se reporta como
`exploratory_test`. No se usan sus resultados para elegir parámetros, N o umbral,
pero tampoco se lo presenta como un nuevo holdout ciego.

Esta PoC usa las **22 clases**, incluidas 3, 9 y 15. No modifica la verdad terreno
ni declara normales las fallas difíciles. El notebook también compara una
configuración de 19 clases; por eso sus métricas no son directamente equivalentes.

La mediana de demora se calcula solo para corridas detectadas y se acompaña de
cuántas no fueron detectadas. No demuestra por sí sola buena cobertura.

La calibración de falsas alarmas dispone de pocas horas normales de una sola
corrida. Cero episodios observados no prueba que la tasa real sea cero. Hace falta
evaluar normales de corridas independientes (Rieth) antes de promover una versión.

## Integración con los otros roles

- Compartir `rolling_features`/`window_features` con la API y el entrenamiento.
  El contrato inicial recibe 10 lecturas × 52 variables, en orden temporal.
- La regla usa `1 - P(normal) > umbral` y N lecturas únicas consecutivas.
  Esto es distinto de diagnosticar la clase más probable y de la confianza máxima.
- `promotion_decision` requiere mejora de F1 de al menos 0,01, sin aumento de
  falsas alarmas por 100 h en la misma validación, y evidencia favorable del
  bootstrap por corridas. Sin esa evidencia devuelve `promote: false`.
- `paired_run_bootstrap` compara versiones con las mismas muestras, remuestreando
  corridas completas. Rechaza evidencia con menos de 2 corridas completamente
  normales o menos de 2 con falla; dos son un mínimo técnico, no un tamaño adecuado
  para una conclusión robusta. Se necesitan más corridas por condición.
- La promoción efectiva requiere compuerta numérica, evidencia por corrida y
  revisión del equipo. Los umbrales de aceptación son propuestas a acordar.
- El contrato de métricas y las plantillas están en `../observability/tep/`.

Detalles: [protocolo](../docs/tf/protocolo-evaluacion.md),
[contrato de integración](../docs/tf/contrato-integracion.md),
[pendientes y reparto](../docs/tf/pendientes-rol-a.md).
