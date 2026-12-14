# Observabilidad TEP — plantillas para integrar, no desplegadas

El dashboard de Iris queda intacto. Estos archivos requieren una API TEP real
instrumentada según `docs/tf/contrato-integracion.md`.

| Métrica | Significado |
|---|---|
| `tep_http_requests_total{route,status_class}` | Pedidos HTTP terminados; rutas plantilla, estados 2xx/3xx/4xx/5xx |
| `tep_http_request_duration_seconds` | Histograma HTTP incluyendo procesamiento/persistencia |
| `tep_predictions_total{model_version,decision}` | Ventanas clasificadas, normal/falla; un lote contiene varias |
| `tep_prediction_duration_seconds` | Features + inferencia por ventana |
| `tep_prediction_errors_total{reason}` | Errores con razones de catálogo acotado |
| `tep_alarm_events_total{model_version}` | Episodios nuevos de alarma confirmada, después de deduplicar |
| `tep_plant_alarm_active{plant_id}` | Estado 0/1 leído de almacenamiento compartido, refrescado en cada scrape |

No hay métrica de precisión o falsas alarmas online sin conocer la verdad terreno.
Para eso se unen offline predicciones y etiquetas del simulador, conservando IDs y
timestamps. Tiempo de proceso simulado no equivale a tiempo de pared del test.

## Instalación futura (a coordinar con infraestructura y API)

1. Acordar namespace `tep`, Service y HPA `tep-api`; port del Service con nombre
   `http`, label `app.kubernetes.io/name=tep-api`. Si el equipo cambia los nombres,
   actualizar monitor y dashboard antes de aplicar.
2. Confirmar `/metrics` con nombres de este contrato y target UP en Prometheus.
3. Aplicar `servicemonitor.yaml` y cargar `dashboard.json`. Grafana usa un
   selector de datasource Prometheus, no una URL de un equipo particular.
4. Revisar `alerts.yaml` y elegir ruta de notificación. El stack de clase 8 no
   tiene Alertmanager habilitado; importar estas reglas no configura un contacto.
5. Generar normales, inyectar una falla, observar transición de N lecturas y
   registrar emisión/recepción de la alerta. Reiniciar un Pod y repetir con varias
   réplicas para demostrar que la racha no depende de memoria local.

`TEPConfirmedFault` no cuenta N evaluaciones de Prometheus: consume un estado de
alarma ya confirmado por la aplicación. `for: 0m` evita sumar otro retraso lógico;
scrape/evaluación y notificación sí introducen demora y deben medirse.

El gauge debe provenir de DB, no conservar un 1 obsoleto en una réplica sin tráfico.
La expresión filtra targets caídos y agrupa por planta para evitar notificaciones
duplicadas por réplica. Mantener cardinalidad acotada y borrar series de plantas
retiradas. La entrega necesita evidencia real de funcionamiento; estos JSON/YAML
son preparación, no una captura de métricas ni de una alerta ejecutada.
