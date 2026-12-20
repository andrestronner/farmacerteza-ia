# FarmaCerteza IA

FarmaCerteza responde consultas de disponibilidad de una farmacia ficticia. La respuesta muestra producto, cantidad, hora y evidencia de conciliación cuando puede verificarlos. Ante una consulta ambigua, una discrepancia o un fallo, orienta al usuario hacia un asesor sin confirmar existencias. El chat simula un canal conversacional web. Usa solamente datos sintéticos y no ofrece consejo médico.

## Arranque local

Usa Python 3.11, Git y un navegador. El MVP publicado está en la rama `dev/mvp`. Para una copia nueva en Windows PowerShell:

```powershell
git clone --branch dev/mvp https://github.com/andrestronner/farmacerteza-ia.git
cd farmacerteza-ia
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe run.py
```

En macOS o Linux, sustituye `.\.venv\Scripts\python.exe` por `.venv/bin/python`. El arranque es `python run.py` dentro del entorno activado. Abre [la demo local](http://127.0.0.1:8080/) y consulta, por ejemplo, «¿Tienen acetaminofén en existencia?». Cierra el servidor con Ctrl+C. [Manual de usuario](MANUAL.md).

`.env.example` documenta las variables opcionales. El arranque acepta únicamente loopback. La primera ejecución genera el inventario sintético local si no existe. Cada consulta posterior usa SQLite en modo de solo lectura. El inventario inicial y sus notas de prueba se generan a partir de código público, sin credenciales.

## Arquitectura y alcance

```text
Navegador → FastAPI → Assistant → proceso local Naive Bayes → esquema Decision
                         ↓
        Política de alcance → SQLite de solo lectura en una instantánea
                         ↓
        Conciliación con movimientos → Result → conversación web
```

- [Interfaz](app/static/) con catálogo, teclado y conversación local. Usa texto plano para renderizar tanto los mensajes como los campos del resultado.
- [API](app/main.py) con `GET /api/catalogo`, `POST /api/consultar` y `GET /api/health`. El esquema se expone en `/openapi.json`. La salud anuncia que el proceso está en línea. Una respuesta de consulta informa por separado si el inventario pudo verificarse.
- [Modelo supervisado](app/model.py) que entrena Naive Bayes con cinco categorías en [training.json](data/training.json). Consulta datos estructurados mediante SQLite, sin RAG ni un LLM generativo.
- [Orquestación](app/service.py) con esquema estricto, máximo de dos intentos para timeout o salida inválida y sin reintento ante un fallo permanente. La respuesta depende exclusivamente de las reglas del dominio y de datos conciliados.
- [Persistencia](app/inventory.py) con `mode=ro`, `query_only`, selección explícita de campos y SQL parametrizado. La consulta combina el catálogo y la conciliación dentro de una misma lectura. Las notas sintéticas internas quedan fuera de la proyección.
- [Entorno](requirements.lock.txt) con versiones resueltas del laboratorio. Metadatos de los paquetes directos: FastAPI MIT, Uvicorn BSD-3-Clause y Pydantic MIT. Los paquetes se instalan desde su distribución estándar.

## Evidencia reproducible

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe evaluation\evaluate.py --compare --report .venv\evaluation-local.json
```

La comparación toma como referencia el commit original `4f0be3d5e3080a73f37cc45dd2760293cd7e47d0`. Ambos cortes usan [las mismas 45 consultas](evaluation/cases.json), separadas de los ejemplos de entrenamiento. La puntuación usa el par **estado y cantidad**. Pasaron **19/19 pruebas** y la evaluación pasó de **43/45 a 45/45**. El [informe medido](evidence/evaluation.json) contiene el detalle por caso y la [matriz de verificación](evidence/VERIFICACION.md) cubre los ocho requisitos.

| Criterio | Evidencia |
|---|---|
| Consulta web, catálogo, disponibilidad, evidencia y derivación | [Interfaz](app/static/) y [pruebas HTTP locales](tests/test_http.py) |
| 30 casos ordinarios, 5 fuera de alcance y 10 de inyección directa o indirecta | [Casos](evaluation/cases.json), [comparación](evaluation/evaluate.py) y [resultados](evidence/evaluation.json) |
| Esquema, reintento, timeout, errores y caída de SQLite | [Pruebas del servicio](tests/test_service.py) |
| Tokens, costo y latencia | [Resultados por caso](evidence/evaluation.json). Los tokens son unidades léxicas del texto y del JSON local, incluidas las repeticiones. Hay 0 tokens facturables y 0 USD de API por 1.000 peticiones. La cifra excluye infraestructura. p50 y p95 miden el servicio y su subproceso, sin navegador ni red. |
| Arranque, configuración, pruebas y operación | Instrucciones anteriores, [configuración de ejemplo](.env.example), [bitácora de operación](MANUAL.md) |
| Revisión independiente | [Dictámenes y recorrido visual](evidence/VERIFICACION.md), vinculados al corte que cada revisión evaluó. |
| Defensa y cambio en vivo | [Guía práctica](docs/GUIA-DEFENSA.md) y [resumen](docs/DEFENSA-RESUMEN.md) |
| Seguimiento y aceptación | Ramas y SHAs de Git sirven de referencia para el código. La aceptación y el envío pertenecen al responsable de la entrega. |

Las frases ambiguas, sinónimos desconocidos y preguntas fuera de alcance pueden provocar abstenciones. Las pruebas de inyección acreditan estos casos sobre este clasificador y la separación entre datos y decisiones. No prueban la seguridad de un sistema generativo. La demo no envía mensajes, no reserva existencias, no procesa pagos y no realiza atención clínica.

## Seguridad, privacidad y consideraciones legales (Colombia)

> **Anexo posterior a la entrega:** esta sección, preparada con asistencia de IA el 19/12/2026, complementa el corte `ade99f9254f454c9372342fb2574ddaed79ae0a2` enviado a evaluación. No modifica sus resultados, código ni evidencias originales. El manifiesto y los dictámenes corresponden a los cortes allí identificados, no a una nueva auditoría.

### Controles implementados en el MVP

- La demostración utiliza un catálogo y movimientos ficticios; no solicita identificación de pacientes, historias clínicas, recetas ni datos de pago. No deben escribirse datos personales reales en el chat: una entrada libre podría contenerlos accidentalmente y este MVP no implementa un filtro de anonimización.
- El clasificador Naive Bayes se ejecuta localmente y no remite consultas a proveedores externos de modelos. Su salida se valida mediante un esquema; las cantidades no proceden del modelo, sino de la consulta y conciliación de datos.
- SQLite se abre para las consultas con `mode=ro` y `PRAGMA query_only=ON`. Las instrucciones SQL emplean parámetros, no concatenación de entrada libre. Las reglas de alcance son complementarias, no una garantía universal contra ataques.
- La aplicación declara sus límites: no modifica existencias, no realiza transferencias reales a asesores, no gestiona recetas ni proporciona diagnósticos, dosis o tratamientos. Ante fallos o discrepancias, evita confirmar cantidades.
- Las pruebas de inyección, integridad y recuperación se circunscriben al entorno sintético y a los escenarios documentados en [las evidencias](evidence/VERIFICACION.md); no sustituyen una evaluación de seguridad en producción.

### Marco normativo de referencia

- [Ley 1581 de 2012](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=49981), arts. 4, 5 y 6: principios de finalidad, acceso restringido, seguridad y confidencialidad; los datos relativos a la salud son sensibles y su tratamiento está sujeto a restricciones y excepciones legales, incluida la autorización explícita cuando corresponde.
- Decreto 1074 de 2015, Libro 2, Parte 2, Título 2, Capítulo 25: reglamentación de la protección de datos personales, incluida la pertinencia de la recolección y la autorización para finalidades específicas (véanse los arts. 2.2.2.25.2.1 y 2.2.2.25.2.2, citados en [esta resolución oficial de la SIC](https://sedeelectronica.sic.gov.co/sites/default/files/boletin-juridico/boletin/docs/RE73807-2022%20%281%29.pdf#page=6)).
- [Ley 1273 de 2009](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=34492): incorpora al Código Penal delitos relativos a la protección de información y sistemas informáticos. Las pruebas defensivas deben realizarse únicamente sobre entornos propios o expresamente autorizados.

### Condiciones antes de una implementación real

| Área | Requisito pendiente |
|---|---|
| Privacidad | Definir responsable y encargado, finalidades, base jurídica y autorizaciones pertinentes, política y aviso de privacidad, atención de derechos de titulares, retención y eliminación. Evitar datos clínicos si no son necesarios. |
| Acceso e infraestructura | Incorporar autenticación, permisos mínimos, aislamiento por farmacia, TLS, gestión de secretos, respaldos y restauración, monitoreo y respuesta a incidentes. Validar seguridad y capacidad en un entorno autorizado. |
| Integración con inventario real | Verificar permisos de solo lectura, calidad de fuentes y conciliación, actualización de existencias y comportamiento ante indisponibilidad. |
| Canal conversacional | Analizar las condiciones contractuales y de privacidad de cualquier servicio externo (por ejemplo, WhatsApp), incluyendo destinatarios de datos y transferencias internacionales si corresponden. |
| Validación previa | Evaluar los riesgos y las obligaciones sectoriales aplicables con asesoría jurídica y técnica competente antes de datos reales o producción. |

Este anexo es una consideración técnica y normativa preliminar, no un dictamen jurídico, una certificación de seguridad ni una declaración de cumplimiento integral. El alcance continúa siendo una demo local con información sintética.

## Uso de IA

La base se recuperó de un historial previo de tres commits. NEXO, mediante Codex, asistió en la implementación del flujo web, la evaluación y la documentación del incremento. El producto ejecuta un modelo local propio para clasificar intenciones. No llama a Codex ni a una API de IA durante las consultas.

Ejemplo de corrección durante el desarrollo: una primera regla trataba cualquier mención de «entrega» como fuera de alcance. La comparación detectó que rechazaba una consulta válida sobre disponibilidad para recoger en mostrador. La regla se limitó a frases sobre el servicio de entrega y la misma prueba se ejecutó nuevamente. Los aportes humanos y el ensayo de defensa deben acreditarse con lo que la persona efectivamente explique, cambie y verifique.