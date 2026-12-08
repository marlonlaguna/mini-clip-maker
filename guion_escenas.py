"""Guion de escenas editable, cast explícito y adaptación de recursos antes del TTS.

No importa motores de dibujo ni dependencias de voz; también se usa en el worker.
"""
from __future__ import annotations

import copy
import json
import math
import re
from idiomas_audio import normalizar_idioma


HEADER = re.compile(r"^\[(.*)\]\s*(.*)$")
SCENE = re.compile(r"(?mi)^\[ESCENA(?:\s|\||\])")
NARRATORS = {"narrador", "narrator", "narracion", "voz_en_off"}
SCENE_FIELDS = {"FONDO", "SFX", "DURACION", "PLANO", "CAMARA", "OBJETIVO", "VARIANTE", "TIPO", "PROMPT", "OBJETOS", "MUSICA", "VOLUMEN_MUSICA"}
ACTOR_FIELDS = {"ACCION", "MIRA", "POSICION", "EMOCION", "ESCALA", "X", "Y",
                "MOVIMIENTO", "VELOCIDAD", "VOZ", "INSTRUCCION", "PAUSA", "IDIOMA"}


def validate_text_overlay(fields):
    # El worker de voz no necesita Pillow salvo que haya etiquetas de texto.
    from stick_engine.text_overlay import validate_text_overlay as validate
    return validate(fields)


def number(value, label, minimum=0.0):
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} debe ser numérico: {value!r}") from exc
    if not math.isfinite(result) or result < minimum:
        raise ValueError(f"{label} debe ser finito y >= {minimum}")
    return result


def visual_variant(value):
    """Nombre seguro de una variante visual opcional de primer plano."""
    name = str(value or "").strip().lower()
    if not name:
        return ""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ValueError("VARIANTE usa letras minúsculas, números y _: por ejemplo hospital o golpeado")
    return name


def split_header(value):
    parts = [p.strip() for p in value.split("|")]
    fields = {}
    for part in parts[1:]:
        if "=" not in part:
            raise ValueError(f"Campo de guion sin '=': {part}")
        key, val = part.split("=", 1)
        key = key.strip().upper()
        if key in fields:
            raise ValueError(f"Campo repetido: {key}")
        fields[key] = val.strip()
    return parts[0], fields


def parse_cast(text, assets):
    """peter = jhon; se resuelve en Python, sin selección del modelo."""
    if isinstance(text, dict):
        raw = text
    else:
        raw = {}
        for line in str(text or "").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError("[CAST] usa nombre = categoría/character; por ejemplo peter = jhon")
            name, asset = (p.strip() for p in line.split("=", 1))
            if name in raw:
                raise ValueError(f"Nombre repetido en [CAST]: {name}")
            raw[name] = asset
    result = {}
    for name, asset in raw.items():
        name = str(name).strip()
        if not name or name.lower() in NARRATORS or any(c in name for c in "[]|=\n"):
            raise ValueError(f"Nombre inválido en [CAST]: {name!r}")
        if any(n.casefold() == name.casefold() for n in result):
            raise ValueError(f"Nombre duplicado en [CAST]: {name}")
        result[name] = assets.resolve_character(asset)
    return result


def parse_sfx(value):
    if str(value or "").strip().lower() in {"", "none", "ninguno", "ninguna", "no"}:
        return []
    result = []
    for part in value.split(","):
        name, at, timestamp = part.strip().rpartition("@")
        if not at:
            name, timestamp = part.strip(), "0"
        if not name:
            raise ValueError("Nombre de efecto vacío")
        result.append({"name": name, "time": number(timestamp, "Tiempo SFX"), "volume": 0.7})
    return result


def parse_scenes(text):
    scenes = []
    scene = entry = None
    for line in str(text).lstrip("\ufeff").splitlines():
        match = HEADER.match(line.strip())
        if match:
            name, fields = split_header(match[1])
            if name.upper() == "GUION":
                continue
            if name.upper() == "ESCENA" or name.upper().startswith("ESCENA "):
                unknown = set(fields) - SCENE_FIELDS
                if unknown:
                    raise ValueError(f"Campos de escena desconocidos: {sorted(unknown)}")
                sid = name[6:].strip() or str(len(scenes) + 1)
                if any(s["id"] == sid for s in scenes):
                    raise ValueError(f"Identificador de escena duplicado: {sid}")
                scene = {"id": sid, "fields": fields, "entries": []}
                scenes.append(scene)
                entry = None
            elif name.upper() == "TEXTO":
                if scene is None:
                    raise ValueError("TEXTO debe declararse dentro de una ESCENA")
                validate_text_overlay(fields)
                scene.setdefault("texts", []).append(fields)
                entry = None
            else:
                if scene is None:
                    raise ValueError("Las intervenciones deben estar dentro de [ESCENA ...]")
                unknown = set(fields) - ACTOR_FIELDS
                if unknown:
                    raise ValueError(f"Campos de personaje desconocidos: {sorted(unknown)}")
                if "IDIOMA" in fields:
                    fields["IDIOMA"] = normalizar_idioma(fields["IDIOMA"])
                entry = {"speaker": name, "fields": fields, "text": ""}
                scene["entries"].append(entry)
            if match[2].strip():
                if entry is None:
                    raise ValueError("Pon el diálogo debajo del encabezado del personaje")
                entry["text"] = match[2].strip()
        elif line.strip():
            if entry is None:
                raise ValueError("El texto hablado debe seguir un encabezado [personaje | ...]")
            entry["text"] = (entry["text"] + "\n" + line.strip()).strip()
    return scenes


def serialize_scenes(scenes):
    lines = []
    for scene in scenes:
        fields = "".join(f" | {k}={v}" for k, v in scene["fields"].items())
        lines.append(f"[ESCENA {scene['id']}{fields}]")
        for entry in scene["entries"]:
            fields = "".join(f" | {k}={v}" for k, v in entry["fields"].items())
            lines.append(f"[{entry['speaker']}{fields}]")
            if entry["text"]:
                lines.append(entry["text"])
        for overlay in scene.get("texts", []):
            fields = "".join(f" | {k}={v}" for k, v in overlay.items())
            lines.append(f"[TEXTO{fields}]")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def explicit_script(text, cast, assets):
    """Acepta guiones anteriores; convierte sus bloques sin pedir un cast a la IA."""
    if SCENE.search(text):
        return serialize_scenes(parse_scenes(text))
    from guion_audio import parsear_bloques_audio
    scenes = []
    for i, block in enumerate(parsear_bloques_audio(text), 1):
        speaker = block["speaker"]
        if speaker.lower() not in NARRATORS and speaker not in cast:
            candidates = [n for n, asset in cast.items() if asset.split("/")[-1] == speaker]
            if len(candidates) != 1:
                raise ValueError(f"{speaker!r} no está en [CAST]. Declara su nombre y character.")
            speaker = candidates[0]
        fields = {}
        for key, source in (("VOZ", "voice"), ("INSTRUCCION", "instruction"), ("PAUSA", "pause"), ("IDIOMA", "language")):
            if block.get(source):
                fields[key] = block[source]
        entries = []
        if speaker in cast:
            action = re.search(r"ACCION\s+EXACTA:\s*([a-zA-Z0-9_]+)", block.get("instruction", ""), re.I)
            fields["ACCION"] = assets.action(cast[speaker], action[1])["name"] if action else assets.default_action(cast[speaker])
        else:
            for name, asset in cast.items():
                entries.append({"speaker": name, "fields": {"ACCION": assets.default_action(asset)}, "text": ""})
        entries.append({"speaker": speaker, "fields": fields, "text": block["text"]})
        scenes.append({"id": str(i), "fields": {}, "entries": entries})
    if not scenes:
        raise ValueError("El guion está vacío")
    return serialize_scenes(scenes)


def scene_characters(scene, cast, assets):
    result = {}
    for entry in scene["entries"]:
        name, fields = entry["speaker"], entry["fields"]
        if name.lower() in NARRATORS:
            if "ACCION" in fields:
                raise ValueError("El narrador en off no tiene acciones; decláralo en el cast con otro nombre")
            continue
        if name not in cast:
            raise ValueError(f"Escena {scene['id']}: {name!r} no está en [CAST]")
        asset = cast[name]
        spec = {"id": name, "type": asset, "action": assets.action(asset, fields.get("ACCION", assets.default_action(asset)))["name"],
                "position": int(number(fields.get("POSICION", len(result) + 1), "POSICION", 1)),
                "facing": fields.get("MIRA", "auto").lower()}
        if "POSICION" in fields and float(fields["POSICION"]) != spec["position"]:
            raise ValueError("POSICION debe ser un entero positivo")
        if spec["facing"] not in {"auto", "default", "left", "right", "izquierda", "derecha"}:
            raise ValueError(f"MIRA inválida: {spec['facing']}")
        if "EMOCION" in fields:
            if fields["EMOCION"] not in assets.emotions():
                raise ValueError(f"Emoción no disponible: {fields['EMOCION']}")
            spec["emotion"] = fields["EMOCION"]
        for field, key in (("X", "x"), ("Y", "y"), ("ESCALA", "scale")):
            if field in fields:
                spec[key] = number(fields[field], field, 0.01 if field == "ESCALA" else 0)
                if field in {"X", "Y"} and spec[key] > 1:
                    raise ValueError(f"{field} debe estar entre 0 y 1")
        if "MOVIMIENTO" in fields:
            direction = fields["MOVIMIENTO"].lower()
            if direction not in {"none", "left", "right", "facing", "up", "down", "toward", "away"}:
                raise ValueError(f"MOVIMIENTO inválido: {direction}")
            spec["movement"] = {} if direction == "none" else {"direction": direction, "speed": number(fields.get("VELOCIDAD", 26), "VELOCIDAD")}
        if name in result:
            # Diálogos sucesivos del mismo actor son válidos; la acción visual es única por escena.
            if "ACCION" not in fields:
                spec["action"] = result[name]["action"]
            if "MIRA" not in fields:
                spec["facing"] = result[name]["facing"]
            for key in ("x", "y", "scale", "emotion", "movement"):
                if key not in spec and key in result[name]:
                    spec[key] = result[name][key]
            candidate = {**spec, "position": result[name]["position"]} if "POSICION" not in fields else spec
            if candidate != result[name]:
                raise ValueError(f"{name}: para cambiar de acción u orientación, empieza otra escena")
        else:
            result[name] = spec
    positions = [c["position"] for c in result.values()]
    if len(positions) != len(set(positions)):
        raise ValueError(f"Escena {scene['id']}: POSICION no puede repetirse")
    return list(result.values())


def validate_scenes(scenes, cast, assets, sounds=None, validate_resources=True, max_sfx=8):
    from stick_engine.camera import normalize_camera
    if not scenes:
        raise ValueError("El guion no tiene escenas")
    total_sfx = 0
    for scene in scenes:
        fields = scene["fields"]
        scene_characters(scene, cast, assets)
        for overlay in scene.get("texts", []):
            validate_text_overlay(overlay)
        if "VOLUMEN_MUSICA" in fields:
            number(fields["VOLUMEN_MUSICA"], "VOLUMEN_MUSICA")
        if fields.get("TIPO", "stick").lower() not in {"stick", "illustration"}:
            raise ValueError("TIPO debe ser stick o illustration")
        objects = json.loads(fields.get("OBJETOS", "[]"))
        if not isinstance(objects, list) or any(not isinstance(o, dict) or o.get("type") != "emoji" for o in objects):
            raise ValueError("OBJETOS debe ser una lista JSON de objetos type=emoji; assets físicos se declaran en CAST")
        if "DURACION" in fields:
            number(fields["DURACION"], "DURACION", 0.01)
        if not any(e["text"] for e in scene["entries"]) and "DURACION" not in fields:
            raise ValueError(f"Escena {scene['id']}: una escena sin diálogo requiere DURACION en segundos")
        shot = fields.get("PLANO", "full_body")
        target = shot.split(":", 1)[0].strip()
        if target not in {"full_body", "face", "head", "torso", "arms", "left_arm", "right_arm", "legs", "left_leg", "right_leg"}:
            raise ValueError(f"PLANO inválido: {target}")
        if ":" in shot:
            target, name = (p.strip() for p in shot.split(":", 1))
            if name not in {c["id"] for c in scene_characters(scene, cast, assets)}:
                raise ValueError(f"Escena {scene['id']}: el personaje del PLANO no está presente: {name}")
        elif shot != "full_body":
            raise ValueError("PLANO usa face:peter, head:peter, torso:peter o full_body")
        camera = normalize_camera({"mode": fields.get("CAMARA", "normal"), "target": fields.get("OBJETIVO", "")})
        if camera["mode"] in {"seguimiento", "closeup", "contrapicado", "zoom_in"}:
            if not camera["target"]:
                raise ValueError(f"Escena {scene['id']}: CAMARA={camera['mode']} requiere OBJETIVO=personaje")
            if camera["target"] not in {c["id"] for c in scene_characters(scene, cast, assets)}:
                raise ValueError(f"Escena {scene['id']}: OBJETIVO no está presente: {camera['target']}")
        variant = visual_variant(fields.get("VARIANTE", ""))
        is_portrait = target in {"face", "head"} or camera["mode"] == "closeup"
        if variant and not is_portrait:
            raise ValueError(f"Escena {scene['id']}: VARIANTE requiere PLANO=face:personaje o CAMARA=closeup")
        for entry in scene["entries"]:
            if "IDIOMA" in entry["fields"]:
                normalizar_idioma(entry["fields"]["IDIOMA"])
            if "PAUSA" in entry["fields"]:
                pause = number(entry["fields"]["PAUSA"], "PAUSA")
                if pause > 10:
                    raise ValueError("PAUSA debe estar entre 0 y 10 segundos")
        sfx = parse_sfx(fields.get("SFX", ""))
        if validate_resources:
            if fields.get("FONDO") not in assets.backgrounds():
                raise ValueError(f"Escena {scene['id']}: fondo inexistente: {fields.get('FONDO')}")
            unknown = {s["name"] for s in sfx} - set(sounds or [])
            if unknown:
                raise ValueError(f"Efectos inexistentes: {sorted(unknown)}")
            total_sfx += len(sfx)
    if validate_resources and total_sfx > max_sfx:
        raise ValueError(f"Se excede MAX_EFECTOS_SONIDO={max_sfx}")


def protected_content(scenes, automatic_mixed_ids=()):
    result = copy.deepcopy(scenes)
    for scene in result:
        scene["fields"].pop("FONDO", None)
        scene["fields"].pop("SFX", None)
        if scene["id"] in automatic_mixed_ids:
            scene["fields"].pop("TIPO", None)
            scene["fields"].pop("PROMPT", None)
    return result


def preparar_guion_visual(guion, cast, assets, efectos_disponibles, max_efectos=8,
                          chat=None, modo_video="stick", porcentaje_minimo_stick=70):
    """Valida el guion sin IA externa; no cambia escenas, diálogos ni recursos.

    El guion decide FONDO, SFX, TIPO, PROMPT, acciones y cámaras.
    Los fondos y sonidos deben existir en el catálogo local.
    """
    if chat is not None:
        raise ValueError("Modo sin OpenAI: no se permite un adaptador de IA.")
    if modo_video not in {"stick", "mixed"}:
        raise ValueError("Modo sin OpenAI: solo stick/mixed en este adaptador")
    # Conservar texto idéntico cuando ya hay escenas, para reutilizar audio Qwen.
    preparado = guion if SCENE.search(guion) else explicit_script(guion, cast, assets)
    escenas = parse_scenes(preparado)
    if not escenas:
        raise ValueError("[GUION] No hay escenas. Agrega [ESCENA 001 | FONDO=...]" )
    fondos = set(assets.backgrounds())
    if not fondos:
        raise ValueError("No hay fondos en stick_engine/assets/backgrounds/")
    for escena in escenas:
        campos = escena["fields"]
        fondo = campos.get("FONDO", "").strip()
        if fondo not in fondos:
            disponibles = ", ".join(sorted(fondos)[:30])
            raise ValueError(
                f"Escena {escena['id']}: FONDO={fondo or '(vacío)'} no existe. "
                f"Fondos disponibles: {disponibles}. "
                "Usa el nombre exacto del PNG sin la extensión."
            )
        if modo_video == "stick" and campos.get("TIPO", "stick").lower() == "illustration":
            raise ValueError(f"Escena {escena['id']}: TIPO=illustration requiere MODO_VIDEO=mixed")
        if campos.get("TIPO", "stick").lower() == "illustration" and not campos.get("PROMPT", "").strip():
            raise ValueError(f"Escena {escena['id']}: TIPO=illustration requiere PROMPT=... en el guion")
    validate_scenes(escenas, cast, assets, efectos_disponibles, max_sfx=max_efectos)
    if modo_video == "mixed":
        porcentaje = float(porcentaje_minimo_stick)
        cantidad_stick = sum(e["fields"].get("TIPO", "stick").lower() != "illustration" for e in escenas)
        if 100.0 * cantidad_stick / len(escenas) + 1e-8 < porcentaje:
            raise ValueError(
                f"El guion tiene {cantidad_stick}/{len(escenas)} escenas STICK; "
                f"se requiere al menos {porcentaje:g}%. Ajusta TIPO en el guion."
            )
    print(f"[GUION] Sin OpenAI: {len(escenas)} escenas validadas con recursos locales.")
    return preparado, []



def scene_timings(scenes, duration, timeline=None):
    """Comparte los tiempos Qwen entre sprites e imágenes, sin usar karaoke."""
    duration = number(duration, "Duración de audio", 0.001)
    timings = (timeline or {}).get("scenes", [])
    if not timings:
        weights = [number(s["fields"].get("DURACION", max(1, sum(len(e["text"].split()) for e in s["entries"])) / 2.2),
                          "DURACION", 0.001) for s in scenes]
        total = sum(weights)
        cursor, timings = 0.0, []
        for scene, weight in zip(scenes, weights):
            end = cursor + duration * weight / total
            timings.append({"id": scene["id"], "start": cursor, "end": end})
            cursor = end
    times = {str(s["id"]): s for s in timings}
    if len(times) != len(timings) or set(times) != {s["id"] for s in scenes}:
        raise ValueError("La línea de tiempo del audio no coincide con las escenas")
    cursor = 0.0
    for scene in scenes:
        timing = times[scene["id"]]
        start, end = number(timing["start"], "Inicio de escena"), number(timing["end"], "Fin de escena")
        if end <= start or abs(start - cursor) > 0.05:
            raise ValueError("La línea de tiempo del audio tiene huecos, solapamientos o duraciones inválidas")
        cursor = end
    if abs(cursor - duration) > 0.05:
        raise ValueError("La duración de la línea de tiempo no coincide con el audio")
    return times


def storyboard_from_script(guion, cast, assets, duration, width, height, fps, timeline=None,
                           sounds=None, max_sfx=8, modo_video="stick", minimum_stick=70):
    from stick_engine.animation import resolve_facings
    from stick_engine.shots import SHOT_TARGETS, normalize_shot
    from stick_engine.camera import normalize_camera
    scenes = parse_scenes(guion)
    validate_scenes(scenes, cast, assets, sounds, max_sfx=max_sfx)
    times = scene_timings(scenes, duration, timeline)
    result = []
    for index, scene in enumerate(scenes, 1):
        fields, timing = scene["fields"], times[scene["id"]]
        start, end = float(timing["start"]), float(timing["end"])
        count = max(1, round(end * fps) - round(start * fps))
        chars = resolve_facings(scene_characters(scene, cast, assets))
        speech = [b for b in (timeline or {}).get("blocks", [])
                  if str(b.get("scene")) == scene["id"]]
        # Timelines anteriores sin actividad conservan el comportamiento previo.
        # Una lista vacía es silencio conocido, no ausencia de información.
        if (timeline or {}).get("speech_activity_version") == 1 or any("speech_intervals" in b for b in (timeline or {}).get("blocks", [])):
            render_start = round(start * fps) / float(fps)
            for char in chars:
                char["speech_intervals"] = []
                for block in speech:
                    if block.get("speaker") != char["id"]:
                        continue
                    intervals = block.get("speech_intervals", [[block["start"], block["end"]]])
                    char["speech_intervals"].extend(
                        [[max(0.0, float(a) - render_start), min(count / float(fps), float(b) - render_start)]
                         for a, b in intervals if float(b) > render_start and float(a) < render_start + count / float(fps)])
        target, _, name = fields.get("PLANO", "full_body").partition(":")
        camera = normalize_camera({"mode": fields.get("CAMARA", "normal"), "target": fields.get("OBJETIVO", "")})
        # closeup es el atajo cinematográfico de PLANO=face:personaje.
        if camera["mode"] == "closeup":
            target, name = "face", camera["target"]
        if target not in SHOT_TARGETS:
            raise ValueError(f"PLANO inválido: {target}")
        kind = fields.get("TIPO", "stick").lower()
        if kind not in {"stick", "illustration"} or (kind == "illustration" and modo_video != "mixed"):
            raise ValueError("TIPO=illustration solo está disponible en modo mixed")
        objects = json.loads(fields.get("OBJETOS", "[]"))
        if not isinstance(objects, list):
            raise ValueError("OBJETOS debe ser una lista JSON")
        result.append({"scene": index, "script_scene": scene["id"], "start": start, "end": end,
                       "duration": count / float(fps), "timeline_duration": end - start,
                       "width": width, "height": height, "fps": fps,
                       "scene_type": kind, "background_mode": "asset", "background": fields["FONDO"],
                       "fallback_background": fields["FONDO"], "characters": chars, "objects": objects,
                       "text_overlays": scene.get("texts", []),
                       "shot": normalize_shot({"target": target, "character": name.strip()}),
                       "camera": camera,
                       "variant": visual_variant(fields.get("VARIANTE", "")) or None,
                       "music": fields.get("MUSICA"),
                       "music_volume": (number(fields["VOLUMEN_MUSICA"], "VOLUMEN_MUSICA")
                                        if "VOLUMEN_MUSICA" in fields else None),
                       "narration": "\n".join(e["text"] for e in scene["entries"] if e["text"]),
                       "illustration_prompt": fields.get("PROMPT", ""),
                       "sound_effects": [{**s, "time": min(s["time"], max(0, count / fps - 0.05))} for s in parse_sfx(fields.get("SFX", ""))]})
    required = math.ceil(len(result) * float(minimum_stick) / 100)
    for i, scene in enumerate(result):
        if i == 0 or scene["shot"]["target"] != "full_body":
            if scene["scene_type"] != "stick":
                print(f"[MIXED] AVISO: escena {scene['script_scene']} usa stick para conservar apertura o primer plano.")
            scene["scene_type"] = "stick"
    for scene in result:
        if sum(s["scene_type"] == "stick" for s in result) >= required:
            break
        if scene["scene_type"] != "stick":
            print(f"[MIXED] AVISO: escena {scene['script_scene']} usa stick para respetar el porcentaje mínimo.")
            scene["scene_type"] = "stick"
    return {"storyboard": result, "cast": [{"id": n, "name": n, "type": a} for n, a in cast.items()],
            "sync_mode": "tts_timeline" if timeline else "duration", "audio_duration": float(duration),
            "llm_provider": "local", "batch_size": 0}
