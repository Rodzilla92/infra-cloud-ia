# Contrato propuesto para integrar rol A con API, simulador y entrenamiento

Esta es una propuesta revisable; los endpoints y persistencia NO están
implementados por este PR. Iris sigue siendo el ejemplo de los labs.

## Petición y respuesta

`POST /predict` recibe `plant_id`, `run_id`, `sample_index` (base cero),
`sample_timestamp` del proceso y `readings`, matriz 10×52 ordenada de antigua a
nueva. El orden de sensores es `tep_eval.data.FEATURES`. La última lectura es
la que se clasifica. El servidor deriva las 156 variables con `window_features`.

No aceptar NaN/infinito, dimensiones incorrectas, huecos temporales implícitos ni
ventanas de plantas distintas. La política de datos faltantes debe definirse antes
de imputar silenciosamente. Para warm-up, el cliente espera a tener 10 lecturas.

Respuesta propuesta: `prediction_id`, versión de modelo y transformación,
`fault_detected`, `fault_class` (diagnóstico), `p_normal`, umbral, N y
`alarm_confirmed`. Separar detección y diagnóstico: un score es la probabilidad
del modelo, no una probabilidad calibrada de seguridad industrial.

`POST /predict/batch` acepta varias ventanas completas y mantiene el mismo
contrato por ítem; limitar tamaño del lote. Acordar si devuelve errores por ítem
o rechaza el lote. Registrar throughput HTTP y ventanas/s por separado.

## Estado y repetición

El cliente manda la ventana para que el HPA pueda repartir pedidos. El estado de
alarma, en cambio, se mantiene en PostgreSQL (o un componente compartido acordado),
no en un diccionario Python de cada Pod ni en la regla temporal de Prometheus.

Clave idempotente propuesta: `(plant_id, run_id, sample_index, model_version)`.
Reintentos no incrementan la racha ni generan un nuevo episodio. Serializar por
planta/corrida, validar orden, definir política de lecturas atrasadas/huecos y
persistir transición+predicción de forma transaccional. Un cambio de corrida o
versión reinicia la racha. El simulador debe producir IDs nuevos para un replay.

`N lecturas consecutivas` no equivale a `for: 9m` en Prometheus, especialmente
cuando el simulador acelera el tiempo. Medir dos demoras: minutos del proceso
(índice ×3) y segundos de pared desde envío hasta notificación.

## Modelo y reentrenamiento

Exportar el estimador/preprocesador junto con: catálogo y orden de clases,
feature_names, window, ddof, versiones de librerías, dataset/particiones/hash,
umbral de detección, N, evaluación y procedencia. Cargar al iniciar; `/healthz`
no debe dar Ready si falta el artefacto requerido. No entrenar dentro de `/predict`.

`model_version` identifica el modelo y su configuración de alarma; el SHA de
imagen identifica el servicio. No reemplazar un artefacto publicado en su ruta.
Guardar candidato y comparación aunque no se promueva; registrar por qué se
rechazó. El Job consume corridas reservadas nuevas, nunca el final-test.

## Observabilidad

El emisor opcional `tep_eval.telemetry.Telemetry` no es un detector ni mantiene
rachas. El dueño de la API integra el registro HTTP, las inferencias y errores.
La fuente de `tep_plant_alarm_active` es el estado durable: todos los exportadores
deben refrescarlo en cada scrape; no publicar un valor 1 que quede obsoleto en un
Pod. Puede usarse un exportador dedicado en lugar de emitirlo desde cada API.

`tep_alarm_events_total` se incrementa solo ante un evento nuevo confirmado,
después de deduplicación; no permite deducir falsas alarmas sin etiquetas reales.
Los contadores de Prometheus son operativos y se reinician con los Pods: el
historial para evaluación vive en PostgreSQL.

Usar labels acotadas: versión, decisión normal/falla y rutas plantilla. No IDs de
petición, timestamps ni mensajes libres como labels. Limitar plantas expuestas
por gauge y retirar las que ya no estén activas. No exponer lecturas en logs.

El stack de los labs tiene Alertmanager deshabilitado. Cargar una PrometheusRule
permite evaluar estados pero NO entrega notificaciones por sí solo: acordar una
regla gestionada por Grafana y un contact point, o habilitar Alertmanager y ruta.
No se enviarán mensajes externos desde este código.

## Carga

10 plantas a una lectura/180 s ≈0,0556 pedidos/s; 1.000 plantas ≈5,56 pedidos/s.
Medir capacidad real de una réplica antes de decidir cuántas plantas aceleradas
simular. No inventar la capacidad ni los costos a partir del notebook.

Prueba fija: 1, 3 y 5 réplicas × concurrencias 1, 2, 5 y 10 =12 combinaciones.
Deshabilitar HPA durante esa matriz, esperar rollout y usar igual versión,
datos, calentamiento y duración. Después hacer un ensayo separado con HPA.
Registrar CPU, memoria, latencia HTTP, latencia de features/inferencia, errores,
ventanas/s, pedidos/s, persistencia, nodos, configuración y entorno local/nube.

Enviar carga dentro del clúster al Service; no usar port-forward para demostrar
balanceo entre réplicas. El lote puede aumentar CPU, pero tiene que hacer
inferencia real y representar un reprocesamiento válido, no un sleep artificial.
