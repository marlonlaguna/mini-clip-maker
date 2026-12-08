import sys
import re
import json
import unicodedata
import subprocess
import inspect
import os
from pathlib import Path
from contextvars import ContextVar
from clip_logger import ClipRunLogger
from idiomas_audio import IDIOMA_DEFAULT, TTS_LANGUAGE_VERSION, normalizar_idioma

from generar_audio import generar_audio
from generar_subtitulos import generar_subtitulos
from generar_imagenes import generar_imagenes
from generar_video import generar_video

from stick_engine import generar_stick_scenes


BASE_DIR = Path(__file__).resolve().parent

CLIPS_DIR = BASE_DIR / "clips"
MUSICA_DIR = BASE_DIR / "musica"
GUIONES_DIR = BASE_DIR / "guiones"
SOUND_EFFECTS_DIR = BASE_DIR / "sound_efects"

SOUND_EFFECT_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".ogg",
    ".m4a",
    ".aac",
    ".flac",
}

MODO_VIDEO_DEFAULT = "image"
_ACTIVE_CLIP_LOGGER = ContextVar("active_clip_logger", default=None)


def slugify(texto: str) -> str:
    texto = unicodedata.normalize(
        "NFKD",
        texto
    )

    texto = "".join(
        c
        for c in texto
        if not unicodedata.combining(c)
    )

    texto = texto.lower().strip()

    texto = re.sub(
        r"[^a-z0-9]+",
        "-",
        texto
    )

    return texto.strip("-") or "clip"


def listar_efectos_sonido():
    """
    Lee dinámicamente la carpeta sound_efects del proyecto.

    El nombre que recibe la IA es el nombre del archivo sin extensión.
    Ejemplo:
        pasos.mp3 -> pasos
        puerta-golpe.wav -> puerta-golpe
    """

    SOUND_EFFECTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    efectos = {}

    for ruta in sorted(SOUND_EFFECTS_DIR.iterdir()):
        if (
            ruta.is_file()
            and ruta.suffix.lower() in SOUND_EFFECT_EXTENSIONS
        ):
            nombre = ruta.stem.strip()

            if nombre:
                efectos[nombre] = ruta

    return efectos


def obtener_duracion_audio(
    ruta_audio: Path
) -> float:

    comando = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(ruta_audio),
    ]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True,
        check=True
    )

    data = json.loads(
        resultado.stdout
    )

    return float(
        data["format"]["duration"]
    )


def _valor_simple(
    secciones,
    nombre,
    default=""
):
    valor = secciones.get(
        nombre.upper()
    )

    if valor is None:
        return default

    return valor.strip()


def parsear_guion_configurado(
    texto: str
) -> dict:

    texto = texto.lstrip("\ufeff")
    # Compatibilidad con [GUION] seguido de diálogo en la misma línea.
    texto = re.sub(r"(?mi)^([ \t]*\[GUION\])[ \t]+(?=\S)", r"\1\n", texto, count=1)
    # [GUION] contiene escenas, personajes y dialogos con sus propias
    # etiquetas [ESCENA ...] y [PERSONAJE | ACCION=...]. Por tanto,
    # NO debe procesarse con el parser de secciones globales.
    marcador_guion = re.search(
        r"(?im)^[ \t]*\[GUION\][ \t]*$",
        texto
    )
    if marcador_guion is None:
        raise ValueError(
            "El archivo no contiene la sección [GUION]."
        )

    cabecera = texto[:marcador_guion.start()]
    cuerpo_guion = texto[marcador_guion.end():].strip()
    if not cuerpo_guion:
        raise ValueError(
            "La sección [GUION] está vacía. Agrega escenas y diálogos."
        )

    patron = re.compile(
        r"(?ms)^[ \t]*\[([^\]\n]+)\][ \t]*\n"
        r"(.*?)"
        r"(?=^[ \t]*\[[^\]\n]+\][ \t]*$|\Z)"
    )

    secciones = {"GUION": cuerpo_guion}
    personajes = {}

    for match in patron.finditer(cabecera):

        clave_original = (
            match.group(1).strip()
        )

        contenido = (
            match.group(2).strip()
        )

        if clave_original.upper().startswith(
            "PERSONAJE:"
        ):

            nombre = clave_original.split(
                ":",
                1
            )[1].strip()

            personajes[nombre] = contenido

        else:

            secciones[
                clave_original.upper()
            ] = contenido

    if "GUION" not in secciones:
        raise ValueError(
            "El archivo no contiene "
            "la sección [GUION]."
        )

    titulo = _valor_simple(
        secciones,
        "TITULO",
        "Mini Clip"
    )

    resolucion = _valor_simple(
        secciones,
        "RESOLUCION",
        "1080x1920"
    )

    musica = _valor_simple(
        secciones,
        "MUSICA",
        ""
    )

    volumen_musica = _valor_simple(
        secciones,
        "VOLUMEN_MUSICA",
        "0.10"
    )

    estilo_visual = _valor_simple(
        secciones,
        "ESTILO_VISUAL",
        ""
    )

    paleta = _valor_simple(
        secciones,
        "PALETA",
        ""
    )

    negative_prompt = _valor_simple(
        secciones,
        "NEGATIVE_PROMPT",
        ""
    )

    modo_video = _valor_simple(
        secciones,
        "MODO_VIDEO",
        MODO_VIDEO_DEFAULT
    ).lower()

    if modo_video not in {
        "image",
        "stick",
        "mixed"
    }:
        raise ValueError(
            f"[MODO_VIDEO] inválido: "
            f"{modo_video}. "
            "Usa 'image', 'stick' o 'mixed'."
        )

    porcentaje_minimo_stick_texto = _valor_simple(
        secciones,
        "PORCENTAJE_MINIMO_STICK",
        "70"
    )

    try:
        porcentaje_minimo_stick = float(
            porcentaje_minimo_stick_texto
        )
    except ValueError:
        raise ValueError(
            "[PORCENTAJE_MINIMO_STICK] debe ser numérico."
        )

    if not 0 <= porcentaje_minimo_stick <= 100:
        raise ValueError(
            "[PORCENTAJE_MINIMO_STICK] debe estar entre 0 y 100."
        )

    permitir_fondos_texto = _valor_simple(
        secciones,
        "PERMITIR_FONDOS_AUTOMATICOS",
        "si"
    ).lower()

    permitir_fondos_automaticos = permitir_fondos_texto in {
        "si", "sí", "s", "yes", "y", "true", "1"
    }

    usar_efectos_texto = _valor_simple(
        secciones,
        "USAR_EFECTOS_SONIDO",
        "si"
    ).lower()

    usar_efectos_sonido = usar_efectos_texto in {
        "si", "sí", "s", "yes", "y", "true", "1"
    }

    volumen_efectos_texto = _valor_simple(
        secciones,
        "VOLUMEN_EFECTOS",
        "0.35"
    )

    try:
        volumen_efectos = float(
            volumen_efectos_texto
        )
    except ValueError:
        raise ValueError(
            "[VOLUMEN_EFECTOS] debe ser numérico."
        )

    if volumen_efectos < 0:
        raise ValueError(
            "[VOLUMEN_EFECTOS] no puede ser negativo."
        )

    max_efectos_texto = _valor_simple(
        secciones,
        "MAX_EFECTOS_SONIDO",
        "8"
    )

    try:
        max_efectos_sonido = int(
            max_efectos_texto
        )
    except ValueError:
        raise ValueError(
            "[MAX_EFECTOS_SONIDO] debe ser un entero."
        )

    if max_efectos_sonido < 0:
        raise ValueError(
            "[MAX_EFECTOS_SONIDO] no puede ser negativo."
        )

    imagen_final = _valor_simple(
        secciones,
        "IMAGEN_FINAL",
        ""
    )

    duracion_imagen_final_texto = _valor_simple(
        secciones,
        "DURACION_IMAGEN_FINAL",
        "4"
    )

    try:
        duracion_imagen_final = float(
            duracion_imagen_final_texto
        )
    except ValueError:
        raise ValueError(
            "[DURACION_IMAGEN_FINAL] debe ser numérico."
        )

    if duracion_imagen_final < 0:
        raise ValueError(
            "[DURACION_IMAGEN_FINAL] no puede ser negativa."
        )

    seed_texto = _valor_simple(
        secciones,
        "SEED",
        ""
    )

    seed = None

    if seed_texto:

        try:
            seed = int(
                seed_texto
            )

        except ValueError:
            raise ValueError(
                "[SEED] debe ser "
                "un número entero."
            )

    try:

        volumen_musica = float(
            volumen_musica
        )

    except ValueError:

        raise ValueError(
            "[VOLUMEN_MUSICA] "
            "debe ser numérico."
        )

    return {
        "titulo": titulo,
        "resolucion": resolucion,
        "musica": musica,
        "volumen_musica": volumen_musica,
        "estilo_visual": estilo_visual,
        "paleta": paleta,
        "seed": seed,
        "negative_prompt": negative_prompt,
        "personajes": personajes,
        "cast": _valor_simple(secciones, "CAST", ""),
        "modo_video": modo_video,
        "voz_qwen": _valor_simple(secciones, "VOZ_QWEN", "Ryan") or "Ryan",
        "idioma": normalizar_idioma(_valor_simple(secciones, "IDIOMA", IDIOMA_DEFAULT)),
        "porcentaje_minimo_stick": porcentaje_minimo_stick,
        "permitir_fondos_automaticos": permitir_fondos_automaticos,
        "usar_efectos_sonido": usar_efectos_sonido,
        "volumen_efectos": volumen_efectos,
        "max_efectos_sonido": max_efectos_sonido,
        "imagen_final": imagen_final,
        "duracion_imagen_final": duracion_imagen_final,
        "subtitulos_karaoke": _valor_simple(secciones, "SUBTITULOS_KARAOKE", "no").strip().casefold() in {"si", "sí", "s", "yes", "true", "1"},
        "guion": secciones[
            "GUION"
        ].strip(),
    }


def guardar_config(
    config: dict,
    ruta_config: Path
):

    data = {

        "titulo": config.get(
            "titulo"
        ),

        "resolucion": config.get(
            "resolucion",
            "1080x1920"
        ),

        "musica": config.get(
            "musica",
            ""
        ),

        "volumen_musica": config.get(
            "volumen_musica",
            0.10
        ),

        "estilo_visual": config.get(
            "estilo_visual",
            ""
        ),

        "paleta": config.get(
            "paleta",
            ""
        ),

        "seed": config.get(
            "seed"
        ),

        "negative_prompt": config.get(
            "negative_prompt",
            ""
        ),

        "personajes": config.get(
            "personajes",
            {}
        ),

        "cast": config.get("cast", ""),
        "voz_qwen": config.get("voz_qwen", "Ryan"),
        "idioma": normalizar_idioma(config.get("idioma")),

        "modo_video": config.get(
            "modo_video",
            MODO_VIDEO_DEFAULT
        ),

        "porcentaje_minimo_stick": config.get(
            "porcentaje_minimo_stick",
            70.0
        ),

        "permitir_fondos_automaticos": config.get(
            "permitir_fondos_automaticos",
            True
        ),

        "usar_efectos_sonido": config.get(
            "usar_efectos_sonido",
            True
        ),

        "volumen_efectos": config.get(
            "volumen_efectos",
            0.35
        ),

        "max_efectos_sonido": config.get(
            "max_efectos_sonido",
            8
        ),

        "imagen_final": config.get(
            "imagen_final",
            ""
        ),

        "subtitulos_karaoke": bool(config.get("subtitulos_karaoke", False)),

        "duracion_imagen_final": config.get(
            "duracion_imagen_final",
            4.0
        ),
    }

    ruta_config.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


def _llamar_generar_audio(
    ruta_guion: Path,
    ruta_audio: Path,
    voz_qwen: str = "Ryan",
    idioma: str = IDIOMA_DEFAULT,
):
    try:
        params = inspect.signature(generar_audio).parameters
    except (TypeError, ValueError):
        params = {}
    opciones = {"voz": voz_qwen} if "voz" in params else {}
    if "idioma" in params:
        opciones["idioma"] = normalizar_idioma(idioma)
    if "ruta_guion" in params and "ruta_audio" in params:
        return generar_audio(ruta_guion=ruta_guion, ruta_audio=ruta_audio, **opciones)
    return generar_audio(ruta_guion, ruta_audio, **opciones)


def _llamar_generar_subtitulos(
    ruta_audio: Path,
    ruta_subtitulos: Path
):
    try:
        params = inspect.signature(generar_subtitulos).parameters
    except (TypeError, ValueError):
        params = {}
    if "ruta_audio" in params and "ruta_subtitulos" in params:
        return generar_subtitulos(ruta_audio=ruta_audio, ruta_subtitulos=ruta_subtitulos)
    return generar_subtitulos(ruta_audio, ruta_subtitulos)


def _generar_guion_prompt(*args, **kwargs):
    raise RuntimeError(
        "El modo --prompt está desactivado: Mini Clip Maker funciona desde "
        "archivos [GUION] sin la API de OpenAI. Usa --guion."
    )



def resolver_archivo_guion(
    contenido: str
) -> Path:

    ruta_fuente = Path(
        contenido
    )

    # 1. Primero intenta exactamente
    # la ruta enviada por consola.
    if ruta_fuente.exists():
        return ruta_fuente

    # 2. Si solo enviamos el nombre,
    # busca automáticamente en guiones\
    ruta_guiones = (
        GUIONES_DIR
        / contenido
    )

    if ruta_guiones.exists():
        return ruta_guiones

    raise FileNotFoundError(
        "No existe el archivo de guion.\n"
        f"Busqué en:\n"
        f"  {ruta_fuente}\n"
        f"  {ruta_guiones}"
    )


def _crear_clip_sin_log(
    modo: str,
    titulo: str,
    contenido: str,
    duracion_prompt=None
):

    CLIPS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    GUIONES_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if modo == "guion":

        ruta_fuente = (
            resolver_archivo_guion(
                contenido
            )
        )

        print(
            f"[MAIN] Guion encontrado: "
            f"{ruta_fuente}"
        )

        texto = (
            ruta_fuente.read_text(
                encoding="utf-8"
            )
        )

        config = (
            parsear_guion_configurado(
                texto
            )
        )

        # El título enviado por consola
        # tiene prioridad.
        if titulo.strip():

            config["titulo"] = (
                titulo.strip()
            )

        guion = (
            config["guion"]
        )

    elif modo == "prompt":

        if duracion_prompt is None:

            raise ValueError(
                "El modo --prompt "
                "requiere duración."
            )

        guion = (
            _generar_guion_prompt(
                titulo=titulo,
                prompt=contenido,
                duracion=int(
                    duracion_prompt
                )
            )
        )

        config = {

            "titulo": titulo,

            "resolucion":
                "1080x1920",

            "musica": "",

            "volumen_musica":
                0.10,

            "estilo_visual":
                "",

            "paleta":
                "",

            "seed":
                None,

            "negative_prompt":
                "",

            "personajes":
                {},

            "cast": "",

            "modo_video":
                MODO_VIDEO_DEFAULT,

            "porcentaje_minimo_stick":
                70.0,

            "permitir_fondos_automaticos":
                True,

            "usar_efectos_sonido":
                True,

            "volumen_efectos":
                0.35,

            "max_efectos_sonido":
                8,

            "imagen_final":
                "",

            "duracion_imagen_final":
                4.0,

            "guion":
                guion,
        }

    else:

        raise ValueError(
            f"Modo desconocido: "
            f"{modo}"
        )

    slug = slugify(
        config["titulo"]
    )

    ruta_clip = (
        CLIPS_DIR
        / slug
    )

    ruta_clip.mkdir(
        parents=True,
        exist_ok=True
    )

    bitacora = _ACTIVE_CLIP_LOGGER.get()
    if bitacora is None or bitacora.clip_dir.resolve() != ruta_clip.resolve():
        if bitacora is not None:
            bitacora.finish("relocated")
        bitacora = ClipRunLogger(ruta_clip, title=config["titulo"], mode=modo,
                                input_value=contenido, duration_target=duracion_prompt)
        _ACTIVE_CLIP_LOGGER.set(bitacora)

    ruta_guion = (
        ruta_clip
        / "guion.txt"
    )

    ruta_config = (
        ruta_clip
        / "config.json"
    )

    ruta_audio = (
        ruta_clip
        / "audio.wav"
    )

    ruta_subtitulos = (
        ruta_clip
        / "subtitulos.ass"
    )

    ruta_segmentos = (
        ruta_clip
        / "segmentos.json"
    )

    carpeta_imagenes = (
        ruta_clip
        / "images"
    )

    ruta_video = (
        ruta_clip
        / "video.mp4"
    )

    guion_original = guion
    cambios = []
    # Validar CAST antes de invertir tiempo en sintetizar voces.
    if config["modo_video"] in {"stick", "mixed"}:
        from guion_escenas import parse_cast
        from stick_engine.assets import AssetLibrary

        reparto = config.get("cast") or config.get("personajes") or {}
        assets = AssetLibrary()
        cast_validado = parse_cast(reparto, assets)
        if not cast_validado:
            raise ValueError(
                "[CAST] vacío: declara personajes en el guion, "
                "por ejemplo ANA = humanoids/ana"
            )
        print(f"[MAIN] CAST validado: {cast_validado}")
        # El worker resuelve voces clonadas desde las rutas canónicas del cast.
        config["cast"] = cast_validado
        config["personajes"] = cast_validado
        from guion_escenas import preparar_guion_visual
        guion, cambios = preparar_guion_visual(
            guion, cast_validado, assets,
            list(listar_efectos_sonido()) if config.get("usar_efectos_sonido", True) else [],
            max_efectos=config.get("max_efectos_sonido", 8),
            modo_video=config["modo_video"],
            porcentaje_minimo_stick=config.get("porcentaje_minimo_stick", 70),
        )

    # Validar también los prompts del modo image ANTES de generar audio.
    if config["modo_video"] == "image":
        from guion_escenas import parse_scenes
        escenas_imagen = parse_scenes(guion)
        if not escenas_imagen:
            raise ValueError("[IMAGENES] MODO_VIDEO=image requiere escenas explícitas")
        for escena in escenas_imagen:
            if not escena["fields"].get("PROMPT", "").strip():
                raise ValueError(
                    f"[IMAGENES] Escena {escena['id']}: falta PROMPT=..."
                )
        print(f"[MAIN] Imágenes: {len(escenas_imagen)} escenas con PROMPT validado")

    ruta_audio_timeline = ruta_audio.with_suffix(".timeline.json")
    guion_anterior = (
        ruta_guion.read_text(encoding="utf-8-sig").strip()
        if ruta_guion.is_file() else None
    )
    config_anterior = {}
    timeline_anterior = {}
    if ruta_config.is_file():
        try:
            config_anterior = json.loads(ruta_config.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            pass
    if ruta_audio_timeline.is_file():
        try:
            timeline_anterior = json.loads(ruta_audio_timeline.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            pass
    reutilizar_audio = (
        os.environ.get("MCM_REUTILIZAR_AUDIO", "").strip().lower()
        in {"1", "si", "sí", "true", "yes"}
        and guion_anterior == guion.strip()
        and isinstance(config_anterior, dict)
        and all(config_anterior.get(k) == config.get(k) for k in ("cast", "personajes", "voz_qwen", "idioma"))
        and isinstance(timeline_anterior, dict)
        and timeline_anterior.get("tts_language_version") == TTS_LANGUAGE_VERSION
        and timeline_anterior.get("default_language") == config.get("idioma", IDIOMA_DEFAULT)
        and ruta_audio.is_file()
        and ruta_audio_timeline.is_file()
    )

    ruta_guion.write_text(
        guion.strip(),
        encoding="utf-8"
    )
    ruta_clip.joinpath("guion_original.txt").write_text(guion_original, encoding="utf-8")
    ruta_clip.joinpath("guion_adaptado.txt").write_text("[GUION]\n" + guion, encoding="utf-8")
    ruta_clip.joinpath("cambios_recursos.json").write_text(
        json.dumps(cambios, ensure_ascii=False, indent=2), encoding="utf-8")

    guardar_config(
        config,
        ruta_config
    )

    print(
        f"[MAIN] Clip: "
        f"{ruta_clip}"
    )

    print(
        f"[MAIN] Modo de video: "
        f"{config['modo_video'].upper()}"
    )

    if reutilizar_audio:
        print("[MAIN] Reutilizando audio.wav y audio.timeline.json existentes.")
    else:
        print("[MAIN] Generando audio...")
        ruta_audio_timeline.unlink(missing_ok=True)
        _llamar_generar_audio(
            ruta_guion=ruta_guion,
            ruta_audio=ruta_audio,
            voz_qwen=config.get("voz_qwen", "Ryan"),
            idioma=config.get("idioma", IDIOMA_DEFAULT),
        )

    duracion_real = (
        obtener_duracion_audio(
            ruta_audio
        )
    )

    print(
        f"[MAIN] Duración real "
        f"del audio: "
        f"{duracion_real:.2f} "
        "segundos"
    )

    print(
        "[MAIN] Generando "
        "subtítulos..."
    )

    _llamar_generar_subtitulos(
        ruta_audio=ruta_audio,
        ruta_subtitulos=(
            ruta_subtitulos
        )
    )

    segmentos_subtitulos = None

    if ruta_segmentos.exists():

        try:

            segmentos_subtitulos = json.loads(
                ruta_segmentos.read_text(
                    encoding="utf-8"
                )
            )

            print(
                f"[MAIN] Segmentos del guion: "
                f"{len(segmentos_subtitulos)}"
            )

        except Exception as exc:

            print(
                "[MAIN] ADVERTENCIA: "
                "No pude leer segmentos.json. "
                "Se usará el modo de duración "
                f"anterior. Detalle: {exc}"
            )

            segmentos_subtitulos = None

    audio_timeline = None
    if ruta_audio_timeline.is_file():
        audio_timeline = json.loads(ruta_audio_timeline.read_text(encoding="utf-8-sig"))
        if not isinstance(audio_timeline, dict):
            raise ValueError("[MAIN] audio.timeline.json debe ser un objeto JSON")
        print(f"[MAIN] Timeline Qwen: {len(audio_timeline.get('scenes', []))} escenas, "
              f"{len(audio_timeline.get('blocks', []))} intervenciones.")
    else:
        print("[MAIN] AVISO: falta audio.timeline.json; el motor estimará los tiempos.")

    efectos_sonido = listar_efectos_sonido()

    if config.get("usar_efectos_sonido", True):
        if efectos_sonido:
            print(
                "[SFX] Efectos disponibles: "
                + ", ".join(efectos_sonido.keys())
            )
        else:
            print(
                "[SFX] No hay efectos en sound_efects. "
                "El video se generará sin efectos."
            )
    else:
        print("[SFX] Efectos de sonido desactivados por configuración.")

    clips_stick = None

    if config["modo_video"] in {
        "stick",
        "mixed"
    }:

        print(
            "[MAIN] Generando "
            "escenas STICK..."
        )

        clips_stick = (
            generar_stick_scenes(

                # El guion solo contiene escenas; CAST se envía aparte.
                guion=guion,

                personajes_config=(
                    config.get("cast") or config.get("personajes") or {}
                ),

                # No confundir los 315 grupos karaoke con las 29 escenas.
                audio_timeline=audio_timeline,

                duracion_segundos=(
                    duracion_real
                ),

                segmentos=(
                    segmentos_subtitulos
                ),

                ruta_clip=(
                    ruta_clip
                ),

                resolucion=(
                    config.get(
                        "resolucion",
                        "1080x1920"
                    )
                ),

                fps=30,

                modo_video=(
                    config.get(
                        "modo_video",
                        "stick"
                    )
                ),

                porcentaje_minimo_stick=(
                    config.get(
                        "porcentaje_minimo_stick",
                        70.0
                    )
                ),

                permitir_fondos_automaticos=(
                    config.get(
                        "permitir_fondos_automaticos",
                        True
                    )
                ),

                estilo_visual=(
                    config.get(
                        "estilo_visual",
                        ""
                    )
                ),

                negative_prompt=(
                    config.get(
                        "negative_prompt",
                        ""
                    )
                ),

                seed=(
                    config.get(
                        "seed"
                    )
                ),

                efectos_disponibles=(
                    list(efectos_sonido.keys())
                    if config.get("usar_efectos_sonido", True)
                    else []
                ),

                max_efectos_sonido=(
                    config.get(
                        "max_efectos_sonido",
                        8
                    )
                )
            )
        )

    else:

        print(
            "[MAIN] Generando "
            "imágenes..."
        )

        # Si se cambió el modo con el mismo título, el mezclador no debe
        # recuperar SFX ni música de un storyboard de sprites anterior.
        ruta_clip.joinpath("stick_storyboard.json").unlink(missing_ok=True)

        carpeta_imagenes.mkdir(
            parents=True,
            exist_ok=True
        )

        generar_imagenes(
            ruta_guion=(
                ruta_guion
            ),

            duracion_segundos=(
                duracion_real
            ),

            carpeta_imagenes=(
                carpeta_imagenes
            ),

            ruta_config=(
                ruta_config
            ),
            audio_timeline=audio_timeline,
        )

    print(
        "[MAIN] Generando "
        "video final..."
    )

    generar_video(

        ruta_audio=(
            ruta_audio
        ),

        carpeta_imagenes=(
            carpeta_imagenes
        ),

        ruta_subtitulos=(
            ruta_subtitulos
        ),

        ruta_video=(
            ruta_video
        ),

        ruta_config=(
            ruta_config
        ),

        modo_video=(
            config[
                "modo_video"
            ]
        ),

        clips_stick=(
            clips_stick
        )
    )

    print("")
    print(
        "[MAIN] LISTO"
    )

    print(
        f"[MAIN] Video: "
        f"{ruta_video}"
    )

    return ruta_video


def crear_clip(modo: str, titulo: str, contenido: str, duracion_prompt=None):
    """Conserva log.json al terminar y también cuando falla la producción."""
    token = _ACTIVE_CLIP_LOGGER.set(None)
    bitacora = None
    try:
        titulo_log = titulo.strip() or Path(str(contenido)).stem or "clip"
        bitacora = ClipRunLogger(CLIPS_DIR / slugify(titulo_log), title=titulo_log,
                                mode=modo, input_value=contenido,
                                duration_target=duracion_prompt)
        _ACTIVE_CLIP_LOGGER.set(bitacora)
        resultado = _crear_clip_sin_log(modo, titulo, contenido, duracion_prompt)
    except BaseException as exc:
        bitacora = _ACTIVE_CLIP_LOGGER.get()
        if bitacora is not None:
            try:
                bitacora.finish("failed", error=exc)
                print(f"[LOG] Fallo registrado: {bitacora.path.resolve()}")
            except Exception as log_exc:
                print(f"[LOG] No pude guardar log.json: {log_exc}")
        raise
    else:
        bitacora = _ACTIVE_CLIP_LOGGER.get()
        if bitacora is not None:
            try:
                bitacora.finish("completed")
                print(f"[LOG] Registro guardado: {bitacora.path.resolve()}")
            except Exception as log_exc:
                print(f"[LOG] No pude guardar log.json: {log_exc}")
        return resultado
    finally:
        _ACTIVE_CLIP_LOGGER.reset(token)


def mostrar_uso():

    print("")

    print(
        "Mini Clip Maker"
    )

    print("")

    print(
        "Usar archivo configurado:"
    )

    print(
        '  py -3.12 main.py '
        '--guion '
        '"Titulo" '
        '"archivo.txt"'
    )

    print("")

    print(
        "El archivo se busca "
        "automáticamente en:"
    )

    print(
        f"  {GUIONES_DIR}"
    )

    print("")

    print("El modo --prompt está desactivado; escribe el guion en un archivo.")

    print("")


def main():

    if len(
        sys.argv
    ) < 2:

        mostrar_uso()

        sys.exit(1)

    comando = (
        sys.argv[1]
        .lower()
    )

    try:

        if comando in {"--help", "-h"}:
            mostrar_uso()
            return

        if comando == "--guion":

            if len(
                sys.argv
            ) != 4:

                mostrar_uso()

                sys.exit(1)

            titulo = (
                sys.argv[2]
            )

            archivo = (
                sys.argv[3]
            )

            crear_clip(
                modo="guion",
                titulo=titulo,
                contenido=archivo
            )

        elif comando == "--prompt":

            if len(
                sys.argv
            ) != 5:

                mostrar_uso()

                sys.exit(1)

            titulo = (
                sys.argv[2]
            )

            prompt = (
                sys.argv[3]
            )

            duracion = int(
                sys.argv[4]
            )

            crear_clip(
                modo="prompt",
                titulo=titulo,
                contenido=prompt,
                duracion_prompt=(
                    duracion
                )
            )

        else:

            mostrar_uso()

            sys.exit(1)

    except Exception as exc:

        print(
            f"[MAIN] ERROR: "
            f"{exc}"
        )

        raise


if __name__ == "__main__":
    main()
