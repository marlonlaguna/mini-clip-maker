# -*- coding: utf-8 -*-
"""Imágenes locales para Mini Clip Maker, sin API de OpenAI.

Cada [ESCENA ... | PROMPT=...] en [GUION] define la imagen que generará
Stable Diffusion / AUTOMATIC1111 (API local en 127.0.0.1:7860).

Mantiene la interfaz generar_imagenes(ruta_guion, duracion_segundos,
carpeta_imagenes, ruta_config=None) utilizada por main.py.
"""
from __future__ import annotations

import base64
import json
import math
import os
import time
from pathlib import Path

import requests

from guion_escenas import SCENE, parse_scenes, scene_timings

SD_API_BASE = os.environ.get("MCM_SD_API_URL", "http://127.0.0.1:7860").rstrip("/")
SD_API_URL = f"{SD_API_BASE}/sdapi/v1/txt2img"
SD_OPTIONS_URL = f"{SD_API_BASE}/sdapi/v1/options"
SEGUNDOS_POR_IMAGEN = 7
STEPS = 25
CFG_SCALE = 7
SAMPLER = "DPM++ 2M Karras"

ESTILO_DEFAULT = (
    "digital illustration, cinematic composition, detailed artwork, "
    "clean lighting, balanced composition, atmospheric scene, "
    "high visual clarity, not photorealistic"
)
NEGATIVE_PROMPT_DEFAULT = (
    "blurry, low quality, bad anatomy, bad hands, extra fingers, "
    "extra limbs, deformed, duplicate people, text, letters, "
    "watermark, logo, photorealistic, photo, 3d render"
)


def leer_guion(ruta_guion: Path) -> str:
    ruta_guion = Path(ruta_guion)
    if not ruta_guion.is_file():
        raise FileNotFoundError(f"[IMAGENES] Guion no encontrado: {ruta_guion}")
    texto = ruta_guion.read_text(encoding="utf-8-sig").strip()
    if not texto:
        raise ValueError("[IMAGENES] El guion está vacío")
    return texto


def cargar_config(ruta_config=None) -> dict:
    config = {
        "estilo_visual": "", "paleta": "", "seed": None,
        "negative_prompt": "", "resolucion": "1080x1920", "personajes": {},
    }
    if ruta_config is not None and Path(ruta_config).is_file():
        data = json.loads(Path(ruta_config).read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("[IMAGENES] config.json debe ser un objeto")
        config.update({k: data[k] for k in config if k in data})
    return config


def calcular_resolucion_sd(resolucion: str) -> tuple[int, int]:
    ancho, alto = (int(n) for n in str(resolucion).lower().split("x", 1))
    if ancho <= 0 or alto <= 0:
        raise ValueError("[IMAGENES] Resolución inválida")
    if alto > ancho:
        return 576, 1024
    if ancho > alto:
        return 1024, 576
    return 768, 768


def calcular_cantidad_imagenes(duracion_segundos: float) -> int:
    duracion = float(duracion_segundos)
    if not math.isfinite(duracion) or duracion <= 0:
        raise ValueError("[IMAGENES] Duración inválida")
    return max(1, math.ceil(duracion / SEGUNDOS_POR_IMAGEN))


def generar_storyboard(guion: str, cantidad: int, config: dict) -> list[dict]:
    """Storyboard determinista; cada escena necesita PROMPT explícito."""
    if not SCENE.search(guion):
        raise ValueError(
            "[IMAGENES] MODO_VIDEO=image requiere encabezados "
            "[ESCENA 001 | PROMPT=...] en [GUION]"
        )
    escenas = parse_scenes(guion)
    if not escenas:
        raise ValueError("[IMAGENES] No se encontraron escenas")
    for escena in escenas:
        if not escena["fields"].get("PROMPT", "").strip():
            raise ValueError(
                f"[IMAGENES] Escena {escena['id']}: falta PROMPT=..."
            )
    if cantidad <= 0:
        raise ValueError("[IMAGENES] La cantidad de imágenes debe ser positiva")
    storyboard = []
    # Una imagen por escena explícita: el cálculo duración/7 podía omitir
    # escenas completas o repetir prompts de escenas anteriores.
    for i, escena in enumerate(escenas):
        storyboard.append({
            "scene": i + 1,
            "script_scene": escena["id"],
            "image": f"{i + 1:03d}.png",
            "shot": escena["fields"].get("PLANO", "cinematic shot"),
            "description": f"Escena {escena['id']}",
            "prompt": escena["fields"]["PROMPT"].strip(),
        })
    print(f"[IMAGENES] Storyboard local: {len(escenas)} escenas, {len(storyboard)} imágenes")
    return storyboard


def construir_prompt_final(escena: dict, config: dict) -> str:
    partes = [
        escena["prompt"],
        config.get("estilo_visual") or ESTILO_DEFAULT,
        f"color palette: {config['paleta']}" if config.get("paleta") else "",
        "consistent visual style, professional digital illustration",
    ]
    return ", ".join(str(p).strip() for p in partes if p)


def construir_negative_prompt(config: dict) -> str:
    return ", ".join(
        p for p in [NEGATIVE_PROMPT_DEFAULT, config.get("negative_prompt") or ""] if p
    )


def comprobar_stable_diffusion() -> None:
    try:
        respuesta = requests.get(SD_OPTIONS_URL, timeout=10)
        respuesta.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(
            "[IMAGENES] AUTOMATIC1111 local no está disponible. "
            "Inicia Stable Diffusion con --api. "
            f"URL: {SD_API_BASE}. Detalle: {exc}"
        ) from exc
    print("[IMAGENES] Stable Diffusion local disponible")


def generar_imagen(
    escena: dict, ruta_salida: Path, numero: int, total: int,
    config: dict, width: int, height: int,
) -> None:
    seed_base = config.get("seed")
    seed = int(seed_base) + numero if seed_base not in (None, "") else -1
    payload = {
        "prompt": construir_prompt_final(escena, config),
        "negative_prompt": construir_negative_prompt(config),
        "steps": STEPS,
        "cfg_scale": CFG_SCALE,
        "width": width,
        "height": height,
        "sampler_name": SAMPLER,
        "seed": seed,
        "batch_size": 1,
        "n_iter": 1,
    }
    print(f"[IMAGENES] Generando {numero}/{total}: {escena['description']}")
    respuesta = requests.post(SD_API_URL, json=payload, timeout=600)
    respuesta.raise_for_status()
    imagenes = respuesta.json().get("images") or []
    if not imagenes:
        raise RuntimeError(f"[IMAGENES] Stable Diffusion no devolvió imagen {numero}")
    imagen_b64 = imagenes[0].split(",", 1)[-1]
    Path(ruta_salida).write_bytes(base64.b64decode(imagen_b64))
    print(f"[IMAGENES] Guardada: {ruta_salida}")


def generar_imagenes(
    ruta_guion, duracion_segundos, carpeta_imagenes, ruta_config=None,
    audio_timeline=None,
):
    carpeta_imagenes = Path(carpeta_imagenes)
    carpeta_imagenes.mkdir(parents=True, exist_ok=True)
    guion = leer_guion(Path(ruta_guion))
    config = cargar_config(ruta_config)
    cantidad = calcular_cantidad_imagenes(duracion_segundos)
    width, height = calcular_resolucion_sd(config["resolucion"])
    storyboard = generar_storyboard(guion, cantidad, config)
    tiempos = scene_timings(parse_scenes(guion), duracion_segundos, audio_timeline)
    for escena in storyboard:
        timing = tiempos[escena["script_scene"]]
        escena.update(start=float(timing["start"]), end=float(timing["end"]))
    cantidad = len(storyboard)
    registros = []
    for escena in storyboard:
        seed_base = config.get("seed")
        registros.append({
            **escena,
            "prompt_final": construir_prompt_final(escena, config),
            "seed": int(seed_base) + escena["scene"] if seed_base not in (None, "") else -1,
        })
    for nombre in ("storyboard.json", "prompts_imagenes.json"):
        (carpeta_imagenes.parent / nombre).write_text(
            json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    comprobar_stable_diffusion()
    inicio = time.time()
    for escena in storyboard:
        numero = escena["scene"]
        generar_imagen(
            escena, carpeta_imagenes / escena["image"],
            numero, cantidad, config, width, height,
        )
    print(f"[IMAGENES] {cantidad} imágenes generadas en {(time.time()-inicio)/60:.2f} min")
    return carpeta_imagenes
