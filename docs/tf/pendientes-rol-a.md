# Grupo 3 — estado inicial de la contribución del rol A

Rodrigo: datos, evaluación y observabilidad (opción A del cronograma).
No se asignan aquí tareas nominales a Juan o Santiago sin acuerdo del grupo.

| Tema del profesor | Aporte en esta rama | Falta para cerrar |
|---|---|---|
| Formas y etiquetas | Loader validado, d00 transpuesto, onset correcto en Braatz | Inspección original Rieth y varias corridas |
| Ventanas y fuga | Transformación compartida, purga y tests de no solapamiento | Manifiesto de IDs de corridas independientes |
| Operación normal | Horas y episodios FA/100 h, normales oficiales de prueba | Más normal variado y evaluación cruzada por corrida |
| Referencias | Siempre normal y PCA normal T²/SPE calibrado | Repetir en Rieth, comparación por falla y condiciones |
| Detección/diagnóstico | Métricas separadas y tabla por corrida, no detectadas explícitas | Análisis final sobre holdout congelado |
| Hipótesis 3/9/15 | Se conservan en verdad terreno y resultados | Contrastar con métricas e incertidumbre, no declarar imposible en general |
| Alarma | Persistencia y episodios testeados, contrato de estado durable | API/DB, deduplicación real y notificación verificada |
| Carga | Protocolo 12 combinaciones y ensayo HPA separado | Medir una réplica e integrar simulador/k6 |
| Reentrenamiento | Comparador y bootstrap por corridas, metadatos | Corridas nuevas, Job y registro/promoción por el rol correspondiente |
| Observabilidad | Emisor, dashboard y monitor/reglas como plantillas | API real, targets UP, prueba de alerta y capturas |

## Orden de integración sugerido

1. Revisar este PR y aprobar contrato de sensores/ventana/alarma.
2. Conseguir el export original de Rieth, validar esquema y fijar manifiesto de
   particiones por corrida; reservar final-test y datos nuevos de v2.
3. Ejecutar evaluación independiente y revisar umbral/N con el equipo.
4. El rol de API implementa contrato y PostgreSQL; comparar su salida con fixtures
   del evaluador antes de desplegar. El rol de entrenamiento exporta bundle real.
5. Integrar CI/CD/Helm en local; aplicar observabilidad solo con API instrumentada.
6. Levantar GKE para pruebas conjuntas y capturas, luego cleanup coordinado.
7. Informe: separar resultados reproducidos, experimentos exploratorios y pendientes.

No hace falta dejar un clúster encendido para revisar datos, ejecutar la PoC o
probar este código. No se cambió el workflow de deploy de los labs en esta rama.

## Evidencia del notebook a revisar

El notebook de Curso 1 reporta mejor F1 con ventanas, pero más falsa alarma
sostenida en su regla: en normal `d00_te`, aproximadamente 3,0 % sin ventana
y 5,9 % con ventana. El mejor clasificador no es automáticamente el mejor
detector. Esas cifras guardadas no son los nuevos resultados de esta PoC.
