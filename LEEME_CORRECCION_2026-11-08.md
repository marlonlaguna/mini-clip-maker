# Corrección de Mini Clip Maker

Preparada sobre `main`, commit `9ab2c86` (`feat proyecto mal`).

## Aplicar en Windows

1. Haz un respaldo o commit de tus cambios locales.
2. Extrae este ZIP **dentro de la raíz de mini-clip-maker**, donde está `main.py`.
   Reemplaza los archivos y conserva las carpetas `stick_engine/` y `tests/`.
3. Comprueba el arranque:

   ```bat
   py -3.12 main.py --help
   ```

4. Ejecuta tu guion:

   ```bat
   py -3.12 main.py --guion "advance-english" "advance-english.txt"
   ```

El paquete contiene archivos completos. No requiere descargar de nuevo los
modelos, las voces ni los recursos gráficos.

## Problemas encontrados y cambios

| Origen | Problema | Corrección |
| --- | --- | --- |
| `9ab2c86` | `guion_escenas` importaba `stick_engine.text_overlay`; el paquete cargaba el renderer y volvía al parser antes de inicializarlo. El arranque y el worker fallaban con `ImportError`. | Imports diferidos del renderer y del validador de textos. Se prueba cada módulo en procesos nuevos. |
| `9373ad6` | Se eliminaron el cast canónico, `guion_adaptado.txt` y el envío de `[VOZ_QWEN]`; Qwen dejaba de asignar las voces de personajes. | Se guardan las rutas del cast como diccionario y el guion validado antes del TTS. Se respeta la voz explícita y la voz global. |
| `9373ad6` | Se quitaron `log.json` y los archivos para diagnosticar una ejecución. | Se restauran registros de éxito y fallo, guion original, guion validado y cambios de recursos. |
| `9ab2c86` | El audio podía reutilizarse tras cambiar el cast o la voz global. Una excepción del generador también podía ejecutar la etapa dos veces. | Se compara la configuración de voces y las excepciones se propagan sin repetir la etapa. |
| `9ab2c86` | El modo imágenes elegía una cantidad por duración/7, omitía escenas y repartía tiempos iguales. También podía montar imágenes sobrantes de otra ejecución. | Una imagen por escena, tiempos del audio Qwen y selección de archivos desde el storyboard actual. |
| Integración de música | El mezclador y la documentación admitían música por escena, pero el parser rechazaba `MUSICA` y `VOLUMEN_MUSICA`. | Se aceptan y se envían al storyboard de sprites con los tiempos reales, incluido `MUSICA=none`. |
| Masterización | El hook antiguo podía normalizar por segunda vez. El silencio digital producía mediciones infinitas incompatibles con el filtro. | Se evita la segunda normalización y se conserva el silencio sin aplicar una ganancia inválida. |
| `9373ad6` | Una acción inexistente se sustituía por `idle`. | Se vuelve a informar el error antes del TTS para conservar las acciones del guion. |

También se corrigen las secciones vacías, archivos con BOM y `[GUION]` con
contenido en la misma línea. `--help` ahora termina correctamente y explica
que `--prompt` está desactivado.

Se conserva el modo sin OpenAI y sin Whisper. En modo `image` cada escena
requiere `PROMPT`; en `stick` y `mixed` los recursos deben existir localmente.

## Validación realizada

- Python 3.12: **60 pruebas aprobadas**.
- **67 guiones y 1241 escenas** validados con los recursos del repositorio.
- MP4 real con FFmpeg: sprites CPU, OpenGL mediante EGL, primeros planos HD,
  subtítulos, mezcla de audio y montaje de imágenes.
- API de Stable Diffusion simulada por un servidor HTTP local; se comprueban
  cantidad de imágenes, duración por escena y colores de los frames finales.
- Qwen simulado en las pruebas de voz; se comprueban los datos que recibe el
  worker y la prioridad de voz clonada, voz explícita y voz global.

Para repetir las pruebas:

```bat
py -3.12 -m pip install -r requirements-test.txt
py -3.12 -m pytest -q
```

La generación real con Qwen/CUDA y la generación real con AUTOMATIC1111
necesitan comprobarse en el PC que tiene esos modelos instalados. No se
descargaron modelos ni se ejecutó síntesis de voz real en este entorno.

`MCM_REUTILIZAR_AUDIO=1` sigue siendo opcional. Si actualizas el contenido de
una voz clonada manteniendo la misma ruta, desactívalo para regenerar el audio.
Cada ejecución deja el diagnóstico en `clips/<titulo>/log.json`.
