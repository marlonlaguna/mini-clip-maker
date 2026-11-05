# Motor de sprites de Mini Clip Maker

La guía básica está en `../ACTUALIZACION_SPRITES.md` y la extensión de tamaños variables y primeros planos en `../ANIMACIONES_HD.md`.

Se conserva `from stick_engine import generar_stick_scenes` y su firma anterior,
con `audio_timeline` opcional para tiempos exactos. `main.py` adapta el guion
con OpenAI antes de generar voz y después entrega escenas validadas al motor.
Los personajes usan tiras PNG horizontales, con 200×200 como formato básico;
también se detectan celdas cuadradas de 400, 512 y 1024 px y tamaños explícitos `@ANCHOxALTO`.
el cast se declara en el guion. GPU y CPU comparten las reglas de orientación
y desplazamiento.

## Cámara por escena

La cámara es opcional y no cambia guiones existentes. Se declara en el
encabezado de escena, con `OBJETIVO` sólo cuando el modo lo necesita:

```txt
[ESCENA 1 | FONDO=hospital_escuela_emergencias | DURACION=4 | CAMARA=panoramica]
[ESCENA 2 | FONDO=hospital_escuela_emergencias | CAMARA=seguimiento | OBJETIVO=kevin]
[ESCENA 3 | FONDO=hospital_escuela_emergencias | CAMARA=closeup | OBJETIVO=kevin]
[ESCENA 4 | FONDO=hospital_escuela_emergencias | CAMARA=contrapicado | OBJETIVO=kevin]
[ESCENA 5 | FONDO=hospital_escuela_emergencias | CAMARA=zoom_in | OBJETIVO=kevin]
```

Modos: `normal`, `panoramica`, `seguimiento`, `closeup`, `contrapicado` y
`zoom_in`. `closeup` equivale a `PLANO=face:personaje`; conserva el retrato HD
si el character lo tiene.

Para elegir una vestimenta/estado de retrato específico sin tocar el character
base, agrega `VARIANTE=nombre` a una escena de primer plano. Por ejemplo:

```txt
[ESCENA 4 | FONDO=hospital_escuela | CAMARA=closeup | OBJETIVO=kevin | VARIANTE=hospital]
```

El motor busca primero `speak_front_closeup_hospital@1024x1024.png` durante el
diálogo y `idle_closeup_hospital@1024x1024.png` en los silencios. Si una de
esas tiras no existe, usa la variante normal y emite un aviso; nunca falla ni
afecta escenas sin `VARIANTE`. Los fondos verticales continúan funcionando: la
cámara limita automáticamente el paneo. Para panorámicas reales usa fondos de
`2880×1920` (o mayor) con la misma altura proporcional.
