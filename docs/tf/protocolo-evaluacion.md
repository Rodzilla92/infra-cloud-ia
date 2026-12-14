# Protocolo de evaluación TEP — propuesta v1 del rol A

Estado: implementado para la PoC Braatz; evaluación final independiente pendiente.
Las decisiones propuestas deben revisarlas Juan y Santiago antes de congelarlas.

## 1. Fuentes, etiquetas y trazabilidad

- Fuente Braatz: https://github.com/camaramm/tennessee-eastman-profBraatz
- Revisión fijada: `0643318858ce7c87292bd59820b459e12a13d009`.
- Fuente Rieth propuesta: https://doi.org/10.7910/DVN/6C3JR1 .
- El notebook de Juan es un antecedente, no el script de producción ni nueva
  evidencia independiente. No se reejecutó como parte de este PR.

Braatz: 22 archivos de train y 22 de test. Normal train: 500 lecturas; cada falla
train: 480; cada archivo test: 960. Hay 52 variables. `d00.dat` viene transpuesto.
En test de falla, índices 0..159 son normales y desde 160 corresponde la falla.
En train de falla, las etiquetas comienzan en índice 0. Normal permanece clase 0.
La periodicidad es 3 minutos. Las formas y valores finitos se verifican al cargar.

Rieth **no se descargó ni evaluó** en esta contribución. Hay que verificar los
archivos originales, las clases disponibles (no asumir las 21 de Braatz), el
orden de columnas, el origen de índices y el inicio de falla de cada conjunto.
`load_rieth_csv` acepta un export CSV con los identificadores de corrida y muestra
y exige onset e indexación explícitos; no es una validación del formato RData.
El acceso automatizado a Dataverse devolvió 403/verificación de navegador durante
la preparación: queda documentado, no se sustituyó por datos inventados.

Registrar por dataset: versión de fuente, archivos y hashes, orden de variables,
muestreo, onset, transformaciones y corridas asignadas a cada partición.

## 2. Particiones

PoC implementada: 60/20/20 por tiempo en cada corrida de train, sin shuffle.
Purga de 9 lecturas al comienzo de calibración y validación; descartar las primeras
9 de fit. La ventana de la primera muestra usada de cada tramo solo incluye ese
tramo. Mismas filas para todos los candidatos, incluso los que usan lectura sola.

Evaluación final propuesta con múltiples corridas:

| Partición | Uso permitido |
|---|---|
| fit-v1 | Ajustar modelo y preprocesamiento |
| calibration | Fijar umbral de detección y persistencia |
| validation | Seleccionar arquitectura y comparar/promover versiones |
| new-training-v2 | Corridas nunca usadas por v1, incorporadas al reentrenar |
| final-test | Evaluación final congelada, no selección ni calibración |

Los IDs exactos se fijarán en un manifiesto después de inspeccionar Rieth. Debe
haber normal variado y varias corridas por falla en las particiones. Para ser
conservadores, mantener juntos los datos de un mismo `simulationRun` dentro de
cada origen train/test, aunque estén en archivos de fallas distintos. Identificar
una corrida con dataset+origen+faultNumber+simulationRun; los IDs de train/test
no deben confundirse. No dividir filas/ventanas vecinas aleatoriamente.

Una prueba nueva con las mismas corridas usadas para elegir el modelo no es una
prueba ciega. Tampoco entrenar v2 con más filas de una corrida de v1 cumple la
exigencia de datos nuevos: deben ser corridas reservadas explícitamente.

## 3. Ventanas y clases

Contrato de ventana: últimas 10 lecturas, de antigua a nueva, incluida la actual.
Se construyen 156 variables: 52 actuales, 52 medias y 52 desvíos de muestra
(`ddof=1`), en el orden de `tep_eval.data.FEATURES`. Nunca cruzar corridas ni
plantas. El cliente acumula 10 lecturas antes del primer pedido completo.

Las 10 lecturas a intervalos de 3 min cubren 27 min entre primera y última;
se mantiene la denominación de ventana de 30 min usada en el notebook.

Evaluar 0..21 en Braatz y las clases verificadas de Rieth. Separar en tablas las
fallas 3, 9 y 15; no cambiarlas a normal porque sean difíciles. Si se ensaya un
clasificador de 19 clases, documentar qué se excluye del ajuste y mantener el
diagnóstico de las clases no soportadas explícitamente fuera de catálogo.

## 4. Referencias y mediciones

- Siempre normal: sin falsas alarmas, pero no detecta ninguna falla.
- PCA normal: escalado y componentes ajustados solo con normales de fit;
  T² y SPE, límites empíricos en normales de calibration. Bonferroni marginal
  alpha/2 por estadístico es una convención empírica, no una garantía temporal.
- Regresión logística, Random Forest y LightGBM: hiperparámetros fijos de PoC.
- LightGBM con/sin ventana: evaluar igual conjunto de muestras y clases.

Por corrida y por falla: recall de detección binaria, recall de diagnóstico,
confusión de clases, exposición normal en horas, fracción de muestras normales
alarmadas, episodios de falsa alarma por 100 h y demora de aviso. Mostrar también
cuántas fallas no se detectaron. Reportar macro-F1 sobre un catálogo explícito.

Un episodio es una transición de alarma confirmada 0→1, no cada muestra positiva.
Una alarma es confirmada tras N lecturas únicas consecutivas que superen el umbral.
Para medir demora desde onset, reiniciar la racha al comienzo real de la falla:
una falsa alarma anterior no produce una detección artificial en minuto 0.

Tasa FA = episodios iniciados durante operación normal / horas normales × 100.
Demora = (índice de confirmación - onset) × 3 min. Si no se confirma, reportar
no detectada, no eliminarla silenciosamente del informe. La mediana incluye solo
detectadas y debe acompañarse del denominador.

Evaluar N=1..5 en calibration. La PoC fija N=3; no elige N usando test. Criterios
y umbral operativo final deben aprobarlos los responsables del caso, no el HPA.

## 5. Promoción y ruido

Propuesta: mejora de macro-F1 ≥0,01 y aumento de FA/100 h ≤0, usando el mismo
dataset, protocolo y corridas de validation. Este margen es una propuesta, no
un requisito textual del profesor. No alcanza con comparar dos números puntuales.

Comparar incertidumbre con bootstrap pareado por corrida completa, semilla y
número de iteraciones registrados; no bootstrap de ventanas correlacionadas.
Para evidencia favorable, límite inferior de diferencia de F1 >0 y límite
superior de aumento de FA ≤0. Revisión humana obligatoria del experimento.
La PoC Braatz no tiene suficientes corridas normales independientes: no autoriza
promoción automática, aunque alguna métrica mejore.

## 6. Evidencias para la entrega

- Manifiesto de datos/particiones y hashes.
- Referencias y resultados por corrida, incluida normal nunca vista.
- Tabla falla por falla: detectar no equivale a diagnosticar.
- Curva N vs falsas alarmas y demora; límites 3, 9, 15 documentados.
- Comparación v1/v2 con datos nuevos y decisión de promoción trazable.
- Costos operativos de falsas alarmas y límites de un simulador químico.
