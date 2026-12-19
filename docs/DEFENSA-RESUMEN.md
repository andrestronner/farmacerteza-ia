# Defensa en una página

**Problema.** Un usuario necesita saber si una farmacia ficticia tiene un producto. El sistema solo confirma una cantidad cuando la lectura del inventario coincide con sus movimientos.

**Cómo explicarlo.** La interfaz envía una pregunta a FastAPI. El clasificador local etiqueta la intención. Una regla verifica si corresponde consultar el inventario. SQLite se abre en modo de lectura, se identifica un producto y se comprueban sus movimientos. La respuesta se valida y se muestra con evidencia o indica por qué hace falta un asesor.

**Qué mostrar.** Acetaminofén con 12 unidades, ibuprofeno agotado, vitamina C con discrepancia, una consulta fuera de alcance y la recuperación de un error temporal en la suite.

**Qué cambiar.** Crea una rama de ensayo. Reproduce primero la prueba. Ubica el punto responsable, modifica lo mínimo, verifica un caso positivo y uno negativo, revisa el diff y explica por qué mantiene la consulta en solo lectura.

**Qué declarar.** El navegador no habla con WhatsApp. Naive Bayes funciona localmente y no genera cantidades. Codex asistió en el desarrollo. Señala qué trabajo hiciste y verificaste personalmente. Usa IA durante el cambio en vivo únicamente si el evaluador lo permite.

[Guía detallada y ejercicios](GUIA-DEFENSA.md).