# Motor de voz de Mini Clip Maker: Qwen3-TTS

Mini Clip Maker genera el audio con Qwen3-TTS. Puedes elegir la voz en el
archivo de guion; si omites esta sección, se usa `Ryan`:

```text
[VOZ_QWEN]
Ryan
```

Voces disponibles en `Qwen3-TTS-12Hz-0.6B-CustomVoice`:
`Ryan`, `Aiden`, `Uncle_Fu`, `Dylan`, `Eric`, `Vivian`, `Serena`,
`Ono_Anna` y `Sohee`. Todas pueden generar español; ninguna tiene el español
como idioma nativo en este modelo.

El proyecto necesita conservar `.venv-qwen` en la raíz del repositorio, con
`qwen-tts` instalado y PyTorch CUDA. El generador carga Qwen en la RTX 2070
usando `float32`, necesario para evitar el error de muestreo observado en
GPU Turing. Si el entorno virtual está en otra ruta, define `QWEN_PYTHON` con
la ruta completa a su ejecutable de Python.

Por ejemplo, en PowerShell:

```powershell
$env:QWEN_PYTHON = "C:\ruta\a\mini-clip-maker\.venv-qwen\Scripts\python.exe"
```

`generar_audio.py` inicia el worker `generar_audio_qwen.py` en ese entorno.
El worker divide guiones largos en fragmentos y escribe el WAV en la ruta que
Mini Clip Maker usa para subtítulos y montaje.

## Idioma por intervención

El idioma predeterminado es `Auto`. Para fijarlo globalmente, antes de `[GUION]`:

```text
[IDIOMA]
Spanish
```

Cada intervención puede cambiarlo, conservando el mismo personaje y voz:

```text
[ANA | ACCION=speak_front | VOZ=Vivian | IDIOMA=English]
Achieve.
[ANA | VOZ=Vivian | IDIOMA=Spanish]
Lograr o alcanzar.
```

La prioridad es `IDIOMA` de la intervención, después `[IDIOMA]` global y,
finalmente, `Auto`. Se aceptan los idiomas de Qwen y alias como `en`, `es`,
`inglés` y `español`. No se intenta identificar palabras sueltas automáticamente.

El idioma se aplica a voces predefinidas y clonadas. Los fragmentos se generan
por separado y el timeline y los subtítulos se calculan a partir del audio nuevo.
Un idioma no soportado se rechaza antes de cargar el modelo.

El worker conserva su llamada anterior con tres argumentos y admite un cuarto
argumento opcional de idioma. El audio anterior al soporte multilingüe se
regenera incluso si `MCM_REUTILIZAR_AUDIO=1` está activado.

Prueba breve incluida:

```bat
py -3.12 main.py --guion "prueba-idiomas" "prueba-idiomas.txt"
```
