"""Subtitulos ASS basados en el texto exacto y el timeline de Qwen.

No transcribe audio ni requiere Whisper. La sincronizacion por palabra es
ESTIMADA a partir de la duracion del bloque y su actividad vocal, no es
alineacion forzada fonetica. El guion controla [SUBTITULOS_KARAOKE] si/no.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

FUENTE = "Arial"
TAMANO_FUENTE = 64
MARGIN_V = 180
PLAY_RES_X = 1080
PLAY_RES_Y = 1920
PALABRAS_POR_GRUPO = 5
AMARILLO_ASS = "&H0000FFFF&"  # BGR: amarillo
BLANCO_ASS = "&H00FFFFFF&"


def formatear_tiempo_ass(segundos: float) -> str:
    # Centésimas redondeadas: evita marcas de tiempo que retroceden.
    cent = max(0, round(float(segundos) * 100))
    horas, resto = divmod(cent, 360000)
    minutos, resto = divmod(resto, 6000)
    seg, cs = divmod(resto, 100)
    return f"{horas}:{minutos:02d}:{seg:02d}.{cs:02d}"


def limpiar_texto(texto: str) -> str:
    # Los caracteres especiales ASS no deben interpretarse como comandos.
    texto = re.sub(r"\s+", " ", str(texto)).strip()
    return texto.replace("{", "(").replace("}", ")").replace("\\", "／")


def _leer_json(ruta: Path, requerido=False):
    if not ruta.is_file():
        if requerido:
            raise FileNotFoundError(
                f"[SUBTITULOS] Falta {ruta}. Se necesita el timeline de Qwen; "
                "no se volvera a usar Whisper como alternativa."
            )
        return {}
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def _config_karaoke(ruta_audio: Path) -> bool:
    config = _leer_json(ruta_audio.parent / "config.json")
    valor = config.get("subtitulos_karaoke", False)
    if isinstance(valor, bool):
        return valor
    return str(valor).strip().casefold() in {"si", "sí", "s", "yes", "true", "1"}


def _grupos(palabras: list[str]):
    """Grupos de 3-5 palabras, procurando terminar en puntuacion."""
    resultado = []
    i = 0
    while i < len(palabras):
        restantes = len(palabras) - i
        if restantes <= PALABRAS_POR_GRUPO:
            resultado.append(palabras[i:])
            break
        n = PALABRAS_POR_GRUPO
        # Respetar punto, coma o cierre interrogativo cuando sea posible.
        for k in range(3, PALABRAS_POR_GRUPO + 1):
            if re.search(r"[.!?;:,¡¿…]$", palabras[i + k - 1]):
                n = k
                break
        if restantes - n in (1, 2):
            n = max(3, restantes - 3)
        resultado.append(palabras[i:i + n])
        i += n
    return resultado


def _peso(palabra: str) -> float:
    # Heuristica de duracion (no reconocimiento ni alineacion fonetica).
    letras = re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]", "", palabra, flags=re.UNICODE)
    return max(1.0, len(letras) ** 0.70)


def _intervalos_validos(bloque: dict, inicio: float, fin: float):
    intervalos = []
    for valor in bloque.get("speech_intervals", []):
        if not isinstance(valor, (list, tuple)) or len(valor) < 2:
            continue
        try:
            a = max(inicio, float(valor[0]))
            b = min(fin, float(valor[1]))
        except (TypeError, ValueError):
            continue
        if b > a:
            intervalos.append((a, b))
    intervalos.sort()
    unidos = []
    for a, b in intervalos:
        if unidos and a <= unidos[-1][1]:
            unidos[-1] = (unidos[-1][0], max(b, unidos[-1][1]))
        else:
            unidos.append((a, b))
    return unidos or [(inicio, fin)]


def _tiempo_en_voz(intervalos, fraccion: float):
    total = sum(b - a for a, b in intervalos)
    pendiente = min(1.0, max(0.0, fraccion)) * total
    for a, b in intervalos:
        dur = b - a
        if pendiente <= dur:
            return a + pendiente
        pendiente -= dur
    return intervalos[-1][1]


def _marcas_palabras(bloque: dict, palabras: list[str], inicio: float, fin: float):
    intervalos = _intervalos_validos(bloque, inicio, fin)
    pesos = [_peso(p) for p in palabras]
    total = sum(pesos)
    acumulado = 0.0
    marcas = []
    for peso in pesos:
        a = _tiempo_en_voz(intervalos, acumulado / total)
        acumulado += peso
        b = _tiempo_en_voz(intervalos, acumulado / total)
        marcas.append((a, b))
    return marcas


def _cabecera():
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {PLAY_RES_X}
PlayResY: {PLAY_RES_Y}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TikTok,{FUENTE},{TAMANO_FUENTE},&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,5,1,2,70,70,{MARGIN_V},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _evento(inicio: float, fin: float, texto: str) -> str | None:
    # Evitar eventos de duracion cero, que FFmpeg/libass puede ignorar.
    if fin - inicio < 0.015:
        return None
    return (f"Dialogue: 0,{formatear_tiempo_ass(inicio)},"
            f"{formatear_tiempo_ass(fin)},TikTok,,0,0,0,,{texto}")


def generar_subtitulos(ruta_audio: str | Path, ruta_subtitulos: str | Path,
                        modelo=None, karaoke=None) -> Path:
    """Genera ASS y segmentos.json desde audio.timeline.json.

    'modelo' se acepta por compatibilidad con llamadas antiguas, pero se ignora.
    """
    ruta_audio = Path(ruta_audio)
    ruta_subtitulos = Path(ruta_subtitulos)
    if not ruta_audio.is_file() or ruta_audio.stat().st_size == 0:
        raise FileNotFoundError(f"[SUBTITULOS] No existe audio valido: {ruta_audio}")
    timeline = _leer_json(ruta_audio.with_suffix(".timeline.json"), requerido=True)
    bloques = timeline.get("blocks")
    if not isinstance(bloques, list):
        raise ValueError("[SUBTITULOS] Timeline invalido: falta la lista 'blocks'.")
    activo = _config_karaoke(ruta_audio) if karaoke is None else bool(karaoke)
    eventos, segmentos = [], []
    for bloque in bloques:
        texto = limpiar_texto(bloque.get("text", ""))
        if not texto:
            continue
        inicio, fin = float(bloque["start"]), float(bloque["end"])
        if not math.isfinite(inicio) or not math.isfinite(fin) or fin <= inicio:
            raise ValueError(f"[SUBTITULOS] Tiempos invalidos en bloque: {texto[:40]}")
        palabras = texto.split()
        marcas = _marcas_palabras(bloque, palabras, inicio, fin)
        offset = 0
        for grupo in _grupos(palabras):
            n = len(grupo)
            primer = marcas[offset][0]
            ultimo = marcas[offset + n - 1][1]
            # Mantener grupo visible durante las pausas internas del bloque.
            if offset + n < len(marcas):
                ultimo = max(ultimo, marcas[offset + n][0])
            else:
                ultimo = fin
            grupo_texto = " ".join(grupo)
            segmentos.append({"start": round(primer, 4), "end": round(ultimo, 4),
                              "text": grupo_texto})
            if activo:
                # Una linea completa por estado. Solo la palabra actual amarilla.
                for j in range(n):
                    a = marcas[offset + j][0]
                    b = (marcas[offset + j + 1][0] if j + 1 < n else ultimo)
                    partes = []
                    for k, palabra in enumerate(grupo):
                        if k == j:
                            partes.append(r"{\c" + AMARILLO_ASS + "}" + palabra +
                                          r"{\c" + BLANCO_ASS + "}")
                        else:
                            partes.append(palabra)
                    evento = _evento(a, b, " ".join(partes))
                    if evento:
                        eventos.append(evento)
            else:
                evento = _evento(primer, ultimo, grupo_texto)
                if evento:
                    eventos.append(evento)
            offset += n
    ruta_subtitulos.parent.mkdir(parents=True, exist_ok=True)
    ruta_subtitulos.write_text(_cabecera() + "\n".join(eventos) + "\n", encoding="utf-8")
    ruta_segmentos = ruta_subtitulos.parent / "segmentos.json"
    ruta_segmentos.write_text(json.dumps(segmentos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[SUBTITULOS] Whisper eliminado; texto original del timeline Qwen.")
    print(f"[SUBTITULOS] Karaoke: {'SI (estimado)' if activo else 'NO'}")
    print(f"[SUBTITULOS] {len(segmentos)} grupos; {len(eventos)} eventos ASS.")
    print(f"[SUBTITULOS] ASS: {ruta_subtitulos}; segmentos: {ruta_segmentos}")
    return ruta_subtitulos
