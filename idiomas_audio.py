"""Idiomas de Qwen compartidos por el parser, el ensamblador y el worker."""
from __future__ import annotations

import unicodedata
import json
from pathlib import Path

IDIOMA_DEFAULT = "Auto"
TTS_LANGUAGE_VERSION = 1
IDIOMAS = ("Auto", "Chinese", "English", "Japanese", "Korean", "German",
           "French", "Russian", "Portuguese", "Spanish", "Italian")
ALIASES = {
    "automatico": "Auto", "automatic": "Auto",
    "zh": "Chinese", "chino": "Chinese",
    "en": "English", "ingles": "English",
    "ja": "Japanese", "japones": "Japanese",
    "ko": "Korean", "coreano": "Korean",
    "de": "German", "aleman": "German",
    "fr": "French", "frances": "French",
    "ru": "Russian", "ruso": "Russian",
    "pt": "Portuguese", "portugues": "Portuguese",
    "es": "Spanish", "espanol": "Spanish",
    "it": "Italian", "italiano": "Italian",
    **{name.casefold(): name for name in IDIOMAS},
}


def normalizar_idioma(value=None, default=IDIOMA_DEFAULT):
    """Devuelve el nombre canónico de Qwen; rechaza valores no soportados."""
    value = str(value or default or IDIOMA_DEFAULT).strip()
    key = "".join(c for c in unicodedata.normalize("NFKD", value.casefold())
                  if not unicodedata.combining(c))
    try:
        return ALIASES[key]
    except KeyError as exc:
        raise ValueError(f"IDIOMA no soportado: {value!r}. Usa {', '.join(IDIOMAS)}.") from exc


def idioma_del_clip(ruta_guion, idioma=None):
    """La opción explícita gana al config del clip; por defecto se usa Auto."""
    if idioma is not None:
        return normalizar_idioma(idioma)
    config = Path(ruta_guion).parent / "config.json"
    if config.is_file():
        data = json.loads(config.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("config.json debe ser un objeto")
        return normalizar_idioma(data.get("idioma"))
    return IDIOMA_DEFAULT
