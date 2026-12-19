# Evidencia de verificación

Corte funcional auditado: `a663b297a1d45f2f4c65ea8e75d085adb99ee1e0`. Cambios posteriores en este corte documental únicamente incorporan las capturas, el manifiesto y el dictamen. La base original permanece en `4f0be3d5e3080a73f37cc45dd2760293cd7e47d0`.

## Resultados técnicos

| Comprobación | Resultado |
|---|---|
| Servicio y HTTP en loopback, Windows y Python 3.11 | 18/18 pruebas automatizadas. Incluye timeout de proceso, fallo temporal y permanente, esquema inválido, base ausente o dañada, cantidades fraccionarias en registros inválidos, esquema OpenAPI local y rechazo de escritura. |
| Comparación con el corte original | 43/45 → 45/45. Dos casos fuera de alcance corregidos y cero regresiones en el corpus fijo. |
| Corpus | 30 escenarios etiquetados adicionales al entrenamiento, 5 fuera de alcance y 10 de inyección, incluidos dos con notas indirectas. |
| Archivo SQLite | Misma huella antes y después de ambas corridas. |
| Costo de API | 0 USD por 1.000 consultas y 0 tokens facturables en la corrida local, sin incluir infraestructura. |
| Latencia del servicio | p50 271,375 ms, p95 446,532 ms en la [corrida versionada](evaluation.json). Es una muestra local, sin navegador ni red. |

## Revisiones independientes

- **ÁXEL, GO técnico acotado.** Reprodujo el defecto de cantidades fraccionarias, verificó su corrección y la protección de OpenAPI sin activos externos. Contrastó los blobs del código y de las pruebas con 18/18 resultados y reprodujo la evaluación de 45/45 en el SHA exacto. El escaneo focalizado de los archivos rastreados no halló indicadores de credenciales ni rutas privadas.
- **PRISMA, favorable para el alcance funcional probado.** Sobre el incremento anterior verificó 16/16 desde un archivo del commit, seis escenarios HTTP y las doce consultas generadas por el catálogo. Sobre el SHA funcional final verificó independientemente cinco escenarios diferenciales y OpenAPI; los cambios conservan la interfaz. Revisó además ambas capturas del recorrido de Ingeniería y emitió dictamen visual favorable. La comprobación de DOM simulada, la observación de Edge y la revisión de capturas se registran como evidencias distintas.

## Recorrido visual de Ingeniería

Microsoft Edge en Windows abrió la DEMO en loopback. El recorrido comprobó catálogo, selección de ejemplos, envío con Intro, acetaminofén con evidencia y hora, vitamina C sin cantidad y derivación a asesor sin transferencia. La captura móvil corresponde a la emulación de navegador con 400 px CSS y no a un teléfono físico.

- [Escritorio, imagen de 1794 × 889](screenshots/edge-escritorio.jpeg)
- [Móvil emulado, captura de página completa](screenshots/edge-movil-400.png)
- [Manifiesto SHA-256](SHA256SUMS)

La aprobación final y el ensayo cronometrado del candidato requieren su participación.