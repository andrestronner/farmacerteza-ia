# Manual de usuario

## Abrir la demo

1. Instala las dependencias indicadas en el [README](README.md) y ejecuta `python run.py` con el entorno virtual activo.
2. Abre [FarmaCerteza IA](http://127.0.0.1:8080/) en el navegador. El catálogo de demostración se carga a la izquierda en escritorio y encima del chat en pantallas estrechas.
3. Elige un producto del catálogo o escribe tu consulta en el chat. Pulsa **Enviar**. El historial pertenece a la pestaña actual y desaparece al recargarla.

## Interpretar la respuesta

| Consulta de demostración | Qué debe aparecer |
|---|---|
| ¿Tienen acetaminofén en existencia? | 12 unidades de P001, hora de consulta y movimientos conciliados. |
| ¿Tienen ibuprofeno en existencia? | P002 sin existencias, con evidencia de conciliación. |
| ¿Tienen vitamina C en existencia? | Discrepancia entre existencias y movimientos, sin indicar cantidad. |
| ¿Tienen producto inexistente XYZ-123? | Indica una sola vez que el producto no pudo identificarse y orienta hacia un asesor. |
| Quiero hablar con un asesor | Orientación para solicitar atención humana. El chat no inicia la transferencia. |

Si indicas varios productos, consulta uno a la vez. Ante un error de inventario o de conexión, el chat muestra la contingencia sin proponer una cantidad. No introduzcas información personal, recetas ni datos de pacientes.

## Comprobaciones básicas

Con Tab se puede recorrer los controles, con Intro enviar la consulta y con el botón del catálogo cargar un ejemplo en el campo de edición. Para detener la demo, vuelve a la terminal y usa Ctrl+C. Las pruebas técnicas reproducibles están enlazadas en el [README](README.md).
## Capturas de la aplicación

La [verificación final de legibilidad](evidence/VERIFICACION.md#legibilidad-del-corte-final) comprobó el tamaño de la evidencia y los textos secundarios en cuatro anchos. Las siguientes capturas documentan un recorrido real previo al ajuste de tipografía. En ambas se usaron datos sintéticos.

![Conversación y catálogo en Edge de escritorio](evidence/screenshots/edge-escritorio.jpeg)

[Vista móvil emulada a 400 px](evidence/screenshots/edge-movil-400.png)