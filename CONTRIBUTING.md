# Guía de contribución — Trabajo Final, Grupo 3

Repositorio: https://github.com/Rodzilla92/infra-cloud-ia

Cada tarea se desarrolla en una rama y se incorpora a `main` mediante
un Pull Request (PR). Todo PR requiere al menos una aprobación de otro
integrante y los checks obligatorios de CI en verde.

## 1. Preparar el repositorio

Si todavía no lo clonaste:

```bash
git clone https://github.com/Rodzilla92/infra-cloud-ia.git
cd infra-cloud-ia
```

Antes de comenzar cada tarea, actualizá `main` y creá una rama:

```bash
git switch main
git pull --ff-only origin main
git switch -c feat/nombre-de-la-tarea
```

Usamos nombres descriptivos:

- `feat/...`: funcionalidad nueva.
- `fix/...`: corrección de errores.
- `docs/...`: documentación.
- `infra/...`: infraestructura y despliegue.
- `test/...`: pruebas y evaluación.

## 2. Guardar y subir los cambios

Revisá los archivos modificados y ejecutá las pruebas correspondientes:

```bash
git status
git diff
```

Agregá únicamente los archivos de la tarea:

```bash
git add ruta/archivo1 ruta/archivo2
git commit -m "Descripción breve del cambio"
git push -u origin feat/nombre-de-la-tarea
```

Evitá incluir cambios ajenos a la tarea en el mismo PR.

## 3. Crear el Pull Request

En GitHub:

1. Seleccioná **Compare & pull request**.
2. Confirmá que la rama de destino sea `main`.
3. Escribí un título que describa el cambio.
4. Completá la descripción con:
   - Qué problema resuelve.
   - Qué se modificó.
   - Cómo se probó y qué resultados se obtuvieron.
   - Dependencias o limitaciones pendientes.
5. Solicitá revisión a otro integrante desde **Reviewers**.

Si el trabajo está incompleto, abrí un **Draft Pull Request**.

## 4. Revisar un Pull Request

El revisor debe:

1. Leer la descripción y revisar **Files changed**.
2. Comprobar las pruebas y los checks de CI.
3. Ejecutar verificaciones adicionales cuando corresponda.
4. Usar **Review changes**:
   - **Approve**: el cambio está listo.
   - **Request changes**: requiere correcciones.
   - **Comment**: observaciones sin aprobar ni bloquear.

La aprobación debe realizarla otro integrante, distinto del autor.

## 5. Corregir observaciones

Las correcciones se suben a la misma rama:

```bash
git add ruta/archivo
git commit -m "Corregir observaciones de la revisión"
git push
```

El PR se actualiza automáticamente. Al agregar commits, las aprobaciones
anteriores se invalidan según la protección configurada y se requiere
una nueva revisión.

## 6. Incorporar el cambio a main

El PR se puede mergear cuando:

- Tiene al menos una aprobación válida de otro integrante.
- Los checks obligatorios de CI finalizaron correctamente.
- Las conversaciones de revisión están resueltas.
- No tiene conflictos con `main`.

Los jobs `publish` pueden aparecer omitidos en el PR: la publicación
se ejecuta después del merge mediante el push a `main`.

Después del merge, actualizá tu copia:

```bash
git switch main
git pull --ff-only origin main
```

Revisá también el resultado del pipeline ejecutado sobre `main`.
Si falla, avisá al equipo y coordiná la corrección.

## 7. Archivos y datos que no se deben subir

No incluir en Git:

- Contraseñas, tokens, API keys o claves privadas.
- Archivos `.env` con credenciales.
- Claves JSON de cuentas de servicio.
- Archivos temporales de autenticación `gha-creds-*.json`.
- Estados y planes de Terraform/OpenTofu.
- Datos completos, modelos entrenados o archivos grandes.

Los datos y modelos se almacenan en las ubicaciones acordadas por el
equipo, con su versión y metadata. En el repositorio se mantienen el
código, las configuraciones de ejemplo y las instrucciones reproducibles.

## 8. Evaluación y cambios del modelo

Todo cambio que afecte datos, preprocesamiento, entrenamiento o predicción
debe documentar:

- Dataset y corridas utilizadas.
- Separación entre entrenamiento, validación y prueba.
- Versión del modelo y configuración.
- Métricas de detección y diagnóstico afectadas.
- Comparación con la versión anterior.

No mezclar lecturas o ventanas de una misma corrida entre conjuntos
cuando eso produzca fuga de información. No ajustar umbrales ni
hiperparámetros utilizando el conjunto de prueba final.

## 9. Infraestructura y costos

Antes de aplicar cambios de infraestructura:

- Revisar el plan de Terraform/OpenTofu.
- Coordinar con el equipo para evitar operaciones simultáneas.
- Comprobar el proyecto y el entorno de destino.
- Documentar los recursos creados y cómo eliminarlos.
- Apagar o eliminar los recursos que ya no se utilicen.

Una aprobación del PR valida el cambio de código; no implica por sí
sola autorización para ejecutar cualquier despliegue o crear recursos
adicionales fuera de lo acordado.

## Regla de trabajo

No se suben cambios directamente a `main` ni se omiten sus protecciones.
Ante dudas, se consulta en el PR antes de mergear.
