# Guía de defensa y práctica

## Explicación en dos o tres minutos

> FarmaCerteza es una demostración de consulta de inventario. Imagina que el clasificador es la persona que recibe la pregunta y decide si debe pasarla al mostrador. La cantidad viene del inventario, igual que si el encargado abre el registro y coteja los movimientos. Si aparece una diferencia, el sistema responde que no pudo verificar el resultado y orienta al usuario hacia un asesor.

Completa la explicación con una prueba que hayas ejecutado y el cambio que sepas hacer y revertir. Puedes usar el [resumen de una página](DEFENSA-RESUMEN.md).

## Mapa del código

| Archivo y símbolo | Responsabilidad |
|---|---|
| [app/static/chat.js](../app/static/chat.js), controlador `submit` | Envía JSON y muestra resultados como texto. |
| [app/main.py](../app/main.py), `Query` y `create_app` | Valida el formulario, monta la web y expone la API. |
| [app/model.py](../app/model.py), `Model.predict` | Clasifica intención y estima confianza. |
| [app/service.py](../app/service.py), `Decision`, `LocalProvider`, `Assistant.answer` | Valida la respuesta del proceso, acota reintentos, decide cuándo abstenerse y construye la respuesta. |
| [app/inventory.py](../app/inventory.py), `snapshot`, `lookup_row` | Abre SQLite en solo lectura y consulta existencias y movimientos. |
| [evaluation/evaluate.py](../evaluation/evaluate.py), `run_comparison` | Evalúa el original y el candidato con las mismas consultas. |

## Ejercicios

Comienza con `git switch -c entrenamiento/defensa dev/mvp` si esa rama de entrenamiento no existe. Usa exclusivamente una base sintética nueva para los ejercicios con datos. Arranca con el procedimiento del [README](../README.md). Ejecuta `git diff` antes de revertir. Las reversiones propuestas por archivo presuponen que solo cambiaste ese archivo en el ejercicio y que el cambio es desechable.

| Ejercicio | Cambio breve antes → después | Comprobación y reversión |
|---|---|---|
| 1. Agregar un producto | En `app/inventory.py`, `PRODUCTS`, añade al final `("P013", "Cepillo demo", "cepillo demo", 7, 7),`. La semilla crea sus movimientos. | En PowerShell fija `$env:FARMA_DB = Join-Path $env:TEMP ('farma-defensa-' + [guid]::NewGuid().ToString('N') + '.sqlite')` en una sesión de práctica. Arranca, comprueba P013 en el catálogo y consulta «¿Tienen cepillo demo en inventario?». Debe devolver 7. Si ves 12 productos, estás usando un archivo ya inicializado. Detén el servidor, ejecuta `Remove-Item Env:FARMA_DB` y usa `git restore -- app/inventory.py`. |
| 2. Ajustar la abstención | En `app/service.py`, `Assistant.answer`, cambia temporalmente `decision.margin < 0.08` a `decision.margin < 0.95`. | Ejecuta `python evaluation/evaluate.py --report evidencia-entrenamiento.json` con el entorno virtual activo. Examina qué consultas se abstienen. Revierte con `git restore -- app/service.py`. |
| 3. Ajustar timeout | En `.env.example`, valor de referencia `1.5`. Fija `$env:FARMA_PROVIDER_TIMEOUT = '0.00001'` para la sesión de ensayo. | Arranca e intenta una consulta de stock. Debe informar indisponibilidad con dos intentos. Si los pasos no la reproducen, comprueba que la variable está en la misma terminal que el servidor. Cierra y quita la variable con `Remove-Item Env:FARMA_PROVIDER_TIMEOUT`. |
| 4. Añadir un caso de evaluación | En `evaluation/cases.json`, añade un caso con `id: "PT01"`, `group: "stock"` y, como `query`, la frase «¿Tienen stock de algodón para recoger en la farmacia?», con `status: "available"` y `quantity: 5`. | Ejecuta `python evaluation/evaluate.py --report evidencia-entrenamiento.json`. Espera un caso adicional y compara esperado con observado. Un error de comas producirá un fallo de JSON. Revierte con `git restore -- evaluation/cases.json`. |
| 5. Ajustar el título accesible | En `app/static/index.html`, el encabezado `Chat de disponibilidad` pasa a `Consulta de existencias`. Mantén su ID. | Recarga la página. Ejecuta `python -m unittest discover -s tests -k web_assets_are_served -v`. La prueba HTTP del texto anterior debe fallar hasta que se alinee su expectativa con el nuevo rótulo. Revierte los archivos de este ejercicio con `git restore -- app/static/index.html tests/test_http.py`. |
| 6. Simular caída de SQLite | En `tests/test_service.py`, revisa `test_db_unavailable_does_not_create_a_file`. Sigue el camino desde `missing.sqlite` hasta `unavailable_service` y cambia el nombre de esa ruta de prueba a `sin-inventario-demo.sqlite`. | Ejecuta `python -m unittest discover -s tests -p test_service.py -v`. Espera que la ruta faltante siga sin existir y que no se publique una cantidad. Si aparece un archivo, revisa el modo de apertura. Revierte con `git restore -- tests/test_service.py`. |

### Qué comprobar en cada ensayo

1. En **Python**, sigue una pregunta desde `consultar` hasta `Assistant.answer`. Explica qué datos entrega el modelo y de dónde sale la cifra.
2. En **SQL**, localiza el signo `?` de `lookup_row`. Explica por qué se enlaza el SKU como argumento y cómo se contrasta `stock` con `SUM(delta)`. Usa únicamente el inventario sintético de práctica.
3. En **Git**, confirma la rama y los archivos con `git status --short --branch`, `git log -1 --oneline` y `git diff`. Indica cómo volver al punto de partida del ejercicio.
4. Registra el resultado que observaste tú. Usa el comando de la fila y anota el caso, el resultado esperado y el resultado real.

### Resultado del ensayo técnico reproducido

Ingeniería ejecutó los seis ejercicios en una copia desechable. P013 devolvió 7 unidades, el umbral de prueba redujo el resultado a 40/45, el timeout acabó tras dos intentos sin cantidad, el caso adicional de algodón produjo 46/46, el cambio de título produjo el fallo esperado y pasó al alinear su prueba, y SQLite ausente conservó la derivación y no creó el archivo. El ensayo personal queda pendiente.

**Reto sin pasos.** Haz que una consulta con dos productos indique al usuario que puede copiar el nombre de uno desde el catálogo. Demuestra que sigue sin mostrar una cantidad, y que una consulta de un solo producto conserva su resultado.

## Preguntas frecuentes

- **¿Qué predice el modelo?** Una etiqueta de intención y señales de confianza. La cantidad la obtiene SQLite.
- **¿Por qué no RAG?** Las existencias y movimientos son registros estructurados de consulta. Una lectura parametrizada ofrece evidencia más directa.
- **¿Qué impide una escritura?** El aplicativo abre la base en modo de solo lectura y activando `query_only`. La API no define operaciones de inventario que escriban. La semilla se ejecuta antes de consultar.
- **¿Qué expresa p95?** En la muestra evaluada, al menos el 95 % de las consultas terminaron dentro de ese tiempo medido. La prueba no estima capacidad bajo carga.
- **¿Qué cuesta?** Cero USD de API en el modelo local. Tokenización léxica y facturación son métricas distintas.
- **¿Qué no garantiza?** Las pruebas cubren los casos sintéticos y el entorno ejecutado. No acreditan una conexión con una farmacia real ni protección universal contra inyección.

## Ensayos

**Cambio cronometrado de 20–25 minutos.** Usa 3 minutos para entender el requisito, 4 para localizar el flujo, 8 para implementar, 6 para probar, y 4 para revisar y explicar el diff. Registra fecha, rama, prueba y tiempo real cuando lo practiques.

**Demostración de 60 minutos.** Introducción y alcance 5 min, recorrido web 10 min, arquitectura y persistencia 10 min, pruebas y comparativa 10 min, cambio en vivo y revisión 20 min, cierre y preguntas 5 min. Verifica antes de la videollamada la ventana de Edge, los casos sintéticos y que el puerto local esté libre.

**Con o sin Codex.** Si el evaluador autoriza IA, delimita el cambio, pide una propuesta acotada, inspecciona el diff y ejecuta y explica tú las pruebas. Sin IA o conexión, usa la venv ya instalada, Git y los archivos versionados. Evita depender de servicios remotos o de alguien que resuelva el cambio durante la defensa.