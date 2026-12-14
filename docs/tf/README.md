# Trabajo Final Grupo 3: TEP

Esta rama contiene la primera contribución de Rodrigo en el rol A: datos,
evaluación y observabilidad. La consigna final es servir un modelo propio en GKE
con ciclo de versiones y evaluación; los ejemplos Iris y agentic-rag son de los
labs, no el servicio TEP final.

1. [Código y ejecución local](../../tep/README.md).
2. [Protocolo propuesto](protocolo-evaluacion.md).
3. [Resultados exploratorios reproducidos](resultados-braatz-poc.md).
4. [Contrato con API, entrenamiento y simulador](contrato-integracion.md).
5. [Pendientes por observación del profesor](pendientes-rol-a.md).
6. [Plantillas de observabilidad](../../observability/tep/README.md).

Comandos desde la raíz: `make test-tep`, `make tep-data`, `make tep-evaluate`.
No crean infraestructura ni consumen APIs de pago. Los datos se descargan de
la fuente pública y se guardan localmente fuera de Git.

## Criterio para revisar este PR

- Acordar semántica de ventanas, etiquetas y métricas.
- Revisar que la partición exploratoria no se confunda con validación final.
- Aceptar o corregir el contrato de entrada/salida antes de implementar la API.
- Asignar quién consigue Rieth y quién exporta el modelo real para integración.
- No marcar entrenamiento, API, reentrenamiento, alertas o despliegue como
  completados por tener herramientas o plantillas en esta rama.

El deploy de los labs sigue siendo manual. Su adaptación a despliegue de TEP
después del merge pertenece a la integración de los otros roles. No ejecutar
ese deploy para probar esta contribución.
