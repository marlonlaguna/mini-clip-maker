# Inglés y español por intervención

## Instalar

Extrae este paquete en la raíz de `mini-clip-maker`, donde está `main.py`,
y reemplaza los archivos conservando las subcarpetas. Incluye las correcciones
anteriores y todos los archivos completos necesarios para el cambio de idioma.
El archivo nuevo `idiomas_audio.py` también debe quedar en esa raíz.

No requiere cambiar de modelo ni recrear las voces clonadas.

## Probar primero un video corto

```bat
py -3.12 main.py --guion "prueba-idiomas" "prueba-idiomas.txt"
```

El guion contiene vocabulario inglés, traducciones y las palabras `once` y
`pie` en ambos idiomas, con las mismas voces para comparar la pronunciación.
Los mensajes `[QWEN]` indican el idioma de cada fragmento.

Después puedes generar el curso completo:

```bat
py -3.12 main.py --guion "advance-english" "advance-english.txt"
```

## Formato

Un idioma opcional para todo el archivo, antes de `[GUION]`:

```text
[IDIOMA]
Auto
```

Y un idioma explícito para cada intervención que lo necesite:

```text
[ESCENA vocabulario | FONDO=classroom]
[ANA | ACCION=speak_front | VOZ=Vivian | IDIOMA=English | PAUSA=0.18]
Achieve.
[ANA | VOZ=Vivian | IDIOMA=Spanish | PAUSA=0.45]
Lograr o alcanzar.
```

`IDIOMA` de la intervención tiene prioridad sobre el idioma global. Si ambos
se omiten, se utiliza `Auto`. También se aceptan `en`, `es`, `inglés` y
`español`. Las frases que mezclan idiomas pueden dividirse en varias
intervenciones del mismo personaje dentro de la misma escena.

Las etiquetas no se leen ni aparecen en los subtítulos. La voz explícita,
la voz clonada, las acciones, las pausas y las escenas siguen funcionando.

## Guion advance-english actualizado

Se conservan sus 74 escenas, los 60 términos, las tres repeticiones, la historia,
las voces, los fondos y todos los textos visibles. Cada palabra inglesa y su
traducción española tienen ahora su propio bloque con idioma explícito.
La introducción y la historia llevan `IDIOMA=English`.

El programa genera audio nuevo y recalcula la duración de cada intervención,
los subtítulos y la sincronización de escenas. El audio generado antes de este
cambio se descarta de la reutilización, incluso si `MCM_REUTILIZAR_AUDIO=1`.
Si se cambia el idioma global también se regenera.

En `audio.timeline.json` queda el idioma utilizado por bloque. El diagnóstico
de la ejecución sigue guardándose en `clips/<titulo>/log.json`.

## Comprobaciones

Resultado en este entorno: **75 pruebas aprobadas** y **68 guiones / 1244
escenas** validados con los recursos locales. Se verificó que el texto hablado,
los encabezados de escena y los textos visibles del curso no cambiasen.

Las pruebas cubren el recorrido completo de las etiquetas, los idiomas que
reciben las llamadas CustomVoice y VoiceClone, la prioridad sobre el idioma
global, la invalidación del audio anterior, las pausas y los tiempos de
subtítulos. Se conserva la llamada antigua al worker y el formato de guiones
anteriores. La lista de pruebas puede ejecutarse con:

```bat
py -3.12 -m pip install -r requirements-test.txt
py -3.12 -m pytest -q
```

La síntesis real con Qwen/CUDA no se ha ejecutado en este entorno. Las pruebas
de voz usan un modelo simulado para verificar los parámetros y la sincronización;
la pronunciación y el acento deben escucharse en el PC que tiene Qwen instalado.
Indicar el idioma corrige la configuración; la calidad fonética sigue dependiendo
del modelo y de la voz elegida.
