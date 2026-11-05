"""Cámara determinista para escenas stick.

Los fondos pueden ser verticales o panorámicos. El mundo conserva la altura del
encuadre y la cámara recorta una ventana del tamaño final; así los fondos viejos
siguen funcionando sin cambios.
"""
from __future__ import annotations

from .utils import clamp, smoothstep


CAMERA_MODES = {"normal", "panoramica", "seguimiento", "closeup", "contrapicado", "zoom_in"}
CAMERA_ALIASES = {
    "panoramic": "panoramica",
    "pan": "panoramica",
    "follow": "seguimiento",
    "tracking": "seguimiento",
    "close_up": "closeup",
    "zoom": "zoom_in",
    "low_angle": "contrapicado",
}


def normalize_camera(value=None):
    """Normaliza una cámara sin alterar escenas antiguas."""
    if isinstance(value, str):
        value = {"mode": value}
    value = value or {}
    mode = CAMERA_ALIASES.get(str(value.get("mode", "normal")).strip().lower(), str(value.get("mode", "normal")).strip().lower())
    if mode not in CAMERA_MODES:
        raise ValueError(f"CAMARA inválida: {mode}")
    target = str(value.get("target") or "").strip()
    return {"mode": mode, "target": target or None}


def world_size(background_size, viewport_width, viewport_height):
    """Escala el fondo a la altura de la escena sin recortar su ancho."""
    source_width, source_height = background_size
    if source_width <= 0 or source_height <= 0:
        return viewport_width, viewport_height
    width = round(float(source_width) * viewport_height / float(source_height))
    return max(int(viewport_width), int(width)), int(viewport_height)


def camera_state(camera, t, duration, world_width, world_height, viewport_width, viewport_height, targets=None):
    """Devuelve centro y zoom, siempre limitados al mundo renderizado."""
    camera = normalize_camera(camera)
    mode = camera["mode"]
    targets = targets or {}
    target = targets.get(camera["target"])
    progress = smoothstep(clamp(float(t) / max(0.001, float(duration)), 0.0, 1.0))
    zoom = 1.0
    center_x, center_y = world_width / 2.0, world_height / 2.0

    if mode == "panoramica":
        # Si el fondo no es ancho, el clamp deja la cámara fija automáticamente.
        center_x = viewport_width / 2.0 + (world_width - viewport_width) * progress
    elif mode == "seguimiento" and target:
        center_x, center_y = target[0] + target[2] / 2.0, target[1] + target[3] * 0.46
    elif mode == "zoom_in":
        zoom = 1.0 + 0.42 * progress
        if target:
            center_x, center_y = target[0] + target[2] / 2.0, target[1] + target[3] * 0.42
    elif mode == "contrapicado":
        zoom = 1.16
        if target:
            center_x = target[0] + target[2] / 2.0
            # Simulación 2D: la cámara se sitúa más baja y el actor queda dominante.
            center_y = target[1] + target[3] * 0.67

    crop_width = viewport_width / zoom
    crop_height = viewport_height / zoom
    center_x = clamp(center_x, crop_width / 2.0, max(crop_width / 2.0, world_width - crop_width / 2.0))
    center_y = clamp(center_y, crop_height / 2.0, max(crop_height / 2.0, world_height - crop_height / 2.0))
    return center_x, center_y, zoom
