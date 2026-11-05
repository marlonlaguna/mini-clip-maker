"""Texto visible sobre el video; coordenadas relativas y ajuste de líneas."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FIELDS = {"CONTENIDO", "X", "Y", "ANCLA", "FUENTE", "TAMANO", "COLOR", "FONDO", "BORDE", "GROSOR_BORDE", "RADIO", "PADDING_X", "PADDING_Y"}
DEFAULTS = {"X": "0.5", "Y": "0.12", "ANCLA": "center", "FUENTE": "Nunito-Bold.ttf", "TAMANO": "54", "COLOR": "#FFFFFF", "FONDO": "#000000AA", "BORDE": "#FFFFFF22", "GROSOR_BORDE": "2", "RADIO": "24", "PADDING_X": "26", "PADDING_Y": "14"}


def validate_text_overlay(spec):
    unknown = set(spec) - FIELDS
    if unknown:
        raise ValueError(f"TEXTO: campos desconocidos: {sorted(unknown)}")
    if not str(spec.get("CONTENIDO", "")).strip():
        raise ValueError("TEXTO requiere CONTENIDO")
    cfg = {**DEFAULTS, **spec}
    for key in ("X", "Y"):
        val = float(cfg[key])
        if not math.isfinite(val) or not 0 <= val <= 1:
            raise ValueError(f"TEXTO: {key} debe estar entre 0 y 1")
    if cfg["ANCLA"].lower() not in ("left", "center", "right"):
        raise ValueError("TEXTO: ANCLA debe ser left, center o right")
    for key in ("TAMANO", "GROSOR_BORDE", "RADIO", "PADDING_X", "PADDING_Y"):
        val = int(cfg[key])
        if val < (1 if key == "TAMANO" else 0):
            raise ValueError(f"TEXTO: {key} fuera de rango")
    for key in ("COLOR", "FONDO", "BORDE"):
        raw = str(cfg[key]).lstrip("#")
        if len(raw) not in (6, 8) or any(c not in "0123456789abcdefABCDEF" for c in raw):
            raise ValueError(f"TEXTO: {key} usa #RRGGBB o #RRGGBBAA")
    if Path(cfg["FUENTE"]).name != cfg["FUENTE"]:
        raise ValueError("TEXTO: FUENTE debe ser un nombre de archivo, no una ruta")
    return cfg


def _rgba(raw):
    hexval = str(raw).lstrip("#")
    if len(hexval) == 6:
        hexval += "FF"
    return tuple(bytes.fromhex(hexval))


def _font(name, size):
    base = Path(__file__).resolve().parent / "assets" / "fonts"
    candidates = [base / name, Path("C:/Windows/Fonts") / name,
                  Path("C:/Windows/Fonts/arialbd.ttf"),
                  Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")]
    for p in candidates:
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                pass
    print(f"[TEXTO] AVISO: no se encontró la fuente {name}; se usará fuente alternativa")
    return ImageFont.load_default()


def _lines(draw, text, font, max_width):
    result = []
    for paragraph in text.replace("\\n", "\n").split("\n"):
        if not paragraph.strip():
            result.append("")
            continue
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}".strip()
            if current and draw.textlength(candidate, font=font) > max_width:
                result.append(current)
                current = word
            else:
                current = candidate
            if draw.textlength(current, font=font) > max_width:
                # También parte palabras extremadamente largas.
                part = ""
                for letter in current:
                    if part and draw.textlength(part + letter, font=font) > max_width:
                        result.append(part)
                        part = letter
                    else:
                        part += letter
                current = part
        result.append(current)
    return result or [""]


def compose_overlay(width, height, items):
    """RGBA transparente, con todas las etiquetas de una escena."""
    width, height = int(width), int(height)
    surface = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    margin = max(12, round(min(width, height) * 0.025))
    for raw in items or []:
        cfg = validate_text_overlay(raw)
        # El tamaño se interpreta en relación a un video 1080p de ancho;
        # evita letras diminutas al cambiar la resolución.
        scale = min(width / 1080, height / 1920) if width <= height else min(width / 1920, height / 1080)
        scale = max(.5, scale)
        pad_x = max(0, round(int(cfg["PADDING_X"]) * scale))
        pad_y = max(0, round(int(cfg["PADDING_Y"]) * scale))
        border = round(int(cfg["GROSOR_BORDE"]) * scale)
        radius = round(int(cfg["RADIO"]) * scale)
        font_px = max(10, round(int(cfg["TAMANO"]) * scale))
        max_outer = max(80, width - margin * 2)
        anchor = cfg["ANCLA"].lower()
        # Se reduce la fuente si el alto excede el espacio disponible.
        for attempt in range(20):
            font = _font(cfg["FUENTE"], font_px)
            canvas = ImageDraw.Draw(surface)
            lines = _lines(canvas, str(cfg["CONTENIDO"]), font, max_outer - 2 * pad_x)
            bbox = font.getbbox("Ágjy")
            line_height = max(font_px, bbox[3] - bbox[1])
            line_gap = max(2, round(font_px * .20))
            text_height = line_height * len(lines) + line_gap * max(0, len(lines) - 1)
            text_width = max(1, *(canvas.textlength(line, font=font) for line in lines))
            box_w = min(max_outer, math.ceil(text_width + 2 * pad_x + 2 * border))
            box_h = math.ceil(text_height + 2 * pad_y + 2 * border)
            if box_h <= height - 2 * margin or font_px <= 12:
                break
            font_px = max(12, round(font_px * .87))
        x = round(float(cfg["X"]) * width)
        y = round(float(cfg["Y"]) * height)
        if anchor == "center":
            left = x - box_w // 2
        elif anchor == "right":
            left = x - box_w
        else:
            left = x
        top = y - box_h // 2
        left = min(max(margin, left), max(margin, width - box_w - margin))
        top = min(max(margin, top), max(margin, height - box_h - margin))
        tile = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        d.rounded_rectangle((0, 0, box_w - 1, box_h - 1), radius=min(radius, box_w // 2, box_h // 2),
                            fill=_rgba(cfg["FONDO"]), outline=_rgba(cfg["BORDE"]) if border else None, width=border)
        cy = pad_y + border
        for line in lines:
            line_width = d.textlength(line, font=font)
            if anchor == "left":
                cx = pad_x + border
            elif anchor == "right":
                cx = box_w - pad_x - border - line_width
            else:
                cx = (box_w - line_width) / 2
            d.text((cx, cy - bbox[1]), line, font=font, fill=_rgba(cfg["COLOR"]))
            cy += line_height + line_gap
        surface.alpha_composite(tile, (left, top))
    return surface
