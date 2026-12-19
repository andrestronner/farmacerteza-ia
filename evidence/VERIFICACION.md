# Verificación final de FarmaCerteza IA

Corte funcional verificado `bba31acbcc942bfb716eda0f5837dbfca72eccac`. El commit de entrega incorpora este expediente y el manual sobre el mismo código. La línea base del historial original permanece en `4f0be3d5e3080a73f37cc45dd2760293cd7e47d0`.

## Matriz de requisitos

| # | Requisito | Estado y evidencia |
|---|---|---|
| 1 | Atención conversacional sintética, consulta verificable y derivación | **Verificado.** Web y HTTP local. El catálogo contiene 12 productos. Se observaron disponibilidad con cantidad, hora y conciliación, agotado, discrepancia, producto inexistente con una sola indicación de asesor, ambigüedad y asesor sin transferencia. [Manual](../MANUAL.md) y [pruebas HTTP](../tests/test_http.py). |
| 2 | Corpus independiente, comparación y controles adversariales | **Verificado.** 30 casos ordinarios, 5 fuera de alcance y 10 defensivos, incluidos dos indirectos. El evaluador excluye coincidencias con el entrenamiento. Línea base 43/45, candidato previo 45/45 y cierre 45/45. O02 y O04 se corrigieron frente al original. Sin regresiones en el corpus, escrituras ni texto de notas expuesto en los casos verificados. [Casos](../evaluation/cases.json) y [resultados](evaluation.json). |
| 3 | Esquema, reintentos, timeout y contingencia | **Verificado.** 19/19 pruebas de servicio y HTTP. Incluyen salida inválida, error temporal y permanente, timeout real, SQLite ausente o dañada y cantidades inválidas. Los resultados no verificables omiten la cantidad. [Pruebas](../tests/). |
| 4 | Tokens, costo y latencia medidos | **Verificado.** 406 tokens léxicos de entrada y 630 de salida en el candidato, 0 facturables y 0 USD de API por 1.000 peticiones. p50 123,929 ms y p95 155,190 ms. Medición local del servicio y su subproceso, sin red, navegador ni costos de infraestructura. [Resultados por caso](evaluation.json). |
| 5 | Reproducción, historial, documentación y declaración de IA | **Verificado.** Inicio con `python run.py` tras instalar dependencias fijadas, configuración de ejemplo sin credenciales, tres commits iniciales preservados y declaración de uso de Codex. El manual distingue las capturas de referencia de la prueba renovada de legibilidad. [README](../README.md), [manual](../MANUAL.md) y [manifiesto](SHA256SUMS). |
| 6 | Revisión técnica y funcional independientes | **Verificado en el alcance local sintético.** ÁXEL emitió GO técnico y reprodujo 19/19. PRISMA emitió dictamen funcional favorable, reprodujo 45/45 y verificó rutas de disponibilidad, asesor y contingencia SQL por HTTP. La comprobación visual final corresponde a Ingeniería. |
| 7 | Preparación para la defensa | **Material verificado.** [Guía](../docs/GUIA-DEFENSA.md), [resumen de una página](../docs/DEFENSA-RESUMEN.md), seis ejercicios, simulación de cambio de 20–25 minutos y guion de demostración de 60 minutos. El ensayo personal y la defensa en vivo siguen pendientes. |
| 8 | Seguimiento y aceptación | **Seguimiento registrado por los responsables.** El expediente de trabajo conserva rama, SHA, evidencias, revisiones y puntos pendientes. La aceptación final y el envío externo pertenecen al responsable de la entrega. |

## Legibilidad del corte final

En el navegador se verificó el texto de apoyo, el aviso, el subtítulo del chat, el contador del catálogo y la evidencia renderizada a **17 px** con la raíz predeterminada de 16 px. Las respuestas midieron de 18 a 20 px. Se comprobó el campo de consulta y la distribución sin desbordamiento horizontal a **320, 400, 768 y 1440 px CSS**. Las inspecciones renderizadas mostraron la disposición de dos columnas en escritorio y de una columna a 400 px. El recorrido de Ingeniería reprodujo disponibilidad, discrepancia y consulta de producto inexistente.

ÁXEL calculó el contraste de las combinaciones declaradas de texto de apoyo y fondo entre **7,00:1 y 10,52:1**. La evidencia sobre el fondo de respuesta alcanzó **8,15:1**. Estas comprobaciones son focalizadas. No constituyen una auditoría integral de accesibilidad ni una prueba en teléfono físico.

## Integridad y alcance de los dictámenes

- **ÁXEL.** En `b46ee7b42d3d06235cabc383ad3858eb85ea1cdf` consultó SQLite directamente en solo lectura antes y después de los 10 casos defensivos. El SHA-256 permaneció en `8a82e4d18180c72d7b67cc9b164305fadc7828b62a21e9b847dabaf0e1193092`. Se conservaron los 12 productos, los 24 movimientos y la discrepancia sintética P006 de 10 unidades registradas frente a 2 en el libro. `integrity_check` devolvió `ok` y `foreign_key_check` no encontró infracciones. En el corte final verificó por Git que el cambio sobre ese corte solo afecta CSS y volvió a ejecutar las 19 pruebas.
- **PRISMA.** En el corte funcional final ejecutó por separado los 45 casos. También abrió un servidor de prueba en loopback con su propia base sintética. Verificó respuestas HTTP disponibles y de derivación, y una contingencia SQL controlada que devolvió `unavailable_service` sin cantidad. La huella de la base se mantuvo durante las consultas. Cotejó los pasos del manual con el recorrido. Su dictamen no atribuye a PRISMA las mediciones visuales de Ingeniería.
- **Capturas de referencia del flujo.** [Escritorio en Edge](screenshots/edge-escritorio.jpeg) y [móvil emulado en Edge](screenshots/edge-movil-400.png) fueron obtenidas en el corte funcional anterior `a663b297`. Las medidas tipográficas de arriba corresponden al corte final.

La demostración usa un clasificador supervisado local. Los casos defensivos acreditan su comportamiento observado y la separación de datos en este MVP.