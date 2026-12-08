"""Regresiones de los commits 9373ad6 y 9ab2c86; sin descargar modelos."""
import base64
import io
import json
import subprocess
import sys
import threading
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.mark.parametrize("module", ["guion_escenas", "guion_audio", "generar_audio_qwen", "main"])
def test_clean_process_imports(module):
    # El orden de imports de pytest ocultaba el ciclo al cargar assets primero.
    result = subprocess.run([sys.executable, "-c", f"import {module}"], cwd=ROOT,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_parser_does_not_import_renderers_or_external_clients():
    code = """
import sys
from guion_escenas import parse_scenes
parse_scenes('[ESCENA 1 | DURACION=1]\\n[TEXTO | CONTENIDO=Hello]')
assert 'stick_engine.renderer' not in sys.modules
assert 'stick_engine.storyboard' not in sys.modules
assert 'requests' not in sys.modules
assert 'openai_client' not in sys.modules
"""
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


def test_config_handles_bom_empty_sections_and_inline_guion():
    import main
    config = main.parsear_guion_configurado(
        "\ufeff[TITULO]\nTest\n[MUSICA]\n\n[MODO_VIDEO]\nstick\n"
        "[VOZ_QWEN]\nAiden\n[GUION] [ESCENA 1 | DURACION=1]\n")
    assert config["musica"] == ""
    assert config["modo_video"] == "stick"
    assert config["voz_qwen"] == "Aiden"
    assert config["guion"] == "[ESCENA 1 | DURACION=1]"


@pytest.mark.parametrize("stage", ["audio", "subtitulos"])
def test_stage_failure_is_not_executed_twice(stage, monkeypatch):
    import main
    calls = []
    if stage == "audio":
        def fail(ruta_guion, ruta_audio):
            calls.append(1)
            raise RuntimeError("fallo original")
        monkeypatch.setattr(main, "generar_audio", fail)
        invoke = main._llamar_generar_audio
    else:
        def fail(ruta_audio, ruta_subtitulos):
            calls.append(1)
            raise RuntimeError("fallo original")
        monkeypatch.setattr(main, "generar_subtitulos", fail)
        invoke = main._llamar_generar_subtitulos
    with pytest.raises(RuntimeError, match="fallo original"):
        invoke(Path("input"), Path("output"))
    assert calls == [1]


def test_main_preserves_clone_explicit_voice_and_default_voice(tmp_path, monkeypatch):
    import character_voices
    import generar_audio_qwen as worker
    import main
    from guion_audio import parsear_bloques_audio

    character = "humanoids/jhon_young_man"
    voice_dir = tmp_path / "voices" / character
    voice_dir.mkdir(parents=True)
    (voice_dir / "voice.json").write_text(json.dumps({"engine": "qwen_clone", "prompt": "voice.pt"}))
    (voice_dir / "voice.pt").write_bytes(b"placeholder; not deserialized")
    monkeypatch.setattr(character_voices, "CHARACTERS", tmp_path / "voices")
    monkeypatch.setattr(main, "CLIPS_DIR", tmp_path / "clips")
    monkeypatch.setattr(main, "GUIONES_DIR", tmp_path / "guiones")
    monkeypatch.setattr(main, "SOUND_EFFECTS_DIR", tmp_path / "sounds")
    monkeypatch.setenv("MCM_REUTILIZAR_AUDIO", "1")
    source = tmp_path / "source.txt"
    text = (f"[TITULO]\nVoices\n[MODO_VIDEO]\nstick\n[CAST]\nJHON={character}\n"
            "[VOZ_QWEN]\nAiden\n[GUION]\n[ESCENA 1 | FONDO=house]\n"
            "[JHON | ACCION=speak_front]\nHola.\n[JHON | VOZ=Vivian]\nAdiós.\n")
    source.write_text(text, encoding="utf-8")
    observed = []

    def audio(ruta_guion, ruta_audio, voz):
        config = json.loads(ruta_guion.with_name("config.json").read_text())
        assert config["cast"] == {"JHON": character}
        blocks = worker.asignar_voces_personajes(
            parsear_bloques_audio(ruta_guion.read_text()), ruta_guion)
        assert blocks[0]["voice"] == "clone:" + str(voice_dir / "voice.pt")
        assert blocks[1]["voice"] == "Vivian"
        observed.append(voz)
        with wave.open(str(ruta_audio), "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(24000 * 2))
        ruta_audio.with_suffix(".timeline.json").write_text(json.dumps({
            "tts_language_version": 1, "default_language": "Auto",
            "sample_rate": 24000, "duration": 1, "blocks": [],
            "scenes": [{"id": "1", "start": 0, "end": 1}]}))

    def render(**kwargs):
        assert kwargs["personajes_config"] == {"JHON": character}
        assert kwargs["audio_timeline"]["scenes"][0]["id"] == "1"
        return []

    monkeypatch.setattr(main, "generar_audio", audio)
    monkeypatch.setattr(main, "generar_stick_scenes", render)
    monkeypatch.setattr(main, "generar_video", lambda **kw: kw["ruta_video"].write_bytes(b"stub"))
    output = main.crear_clip("guion", "Voices", str(source))
    main.crear_clip("guion", "Voices", str(source))
    assert observed == ["Aiden"]  # Reusar solo con el mismo guion y voces.
    source.write_text(text.replace("\nAiden\n", "\nEric\n"), encoding="utf-8")
    main.crear_clip("guion", "Voices", str(source))
    assert observed == ["Aiden", "Eric"]
    assert json.loads(output.with_name("log.json").read_text())["runs"][-1]["status"] == "completed"


def test_bad_script_is_logged_before_tts(tmp_path, monkeypatch):
    import main
    monkeypatch.setattr(main, "CLIPS_DIR", tmp_path / "clips")
    monkeypatch.setattr(main, "GUIONES_DIR", tmp_path / "guiones")
    source = tmp_path / "bad.txt"
    source.write_text("[MODO_VIDEO]\nstick\n[CAST]\nJHON=humanoids/jhon_young_man\n"
                      "[GUION]\n[ESCENA 1 | FONDO=missing | DURACION=1]\n[JHON | ACCION=idle]\n")
    monkeypatch.setattr(main, "generar_audio", lambda *a, **kw: pytest.fail("TTS antes de validar"))
    with pytest.raises(ValueError, match="FONDO=missing"):
        main.crear_clip("guion", "Bad", str(source))
    run = json.loads((tmp_path / "clips/bad/log.json").read_text())["runs"][-1]
    assert run["status"] == "failed" and run["error"]["type"] == "ValueError"


def test_music_changes_survive_script_and_qwen_timeline(tmp_path, monkeypatch):
    import generar_video
    from guion_escenas import storyboard_from_script
    from stick_engine.assets import AssetLibrary
    script = ("[ESCENA 1 | FONDO=house | DURACION=1]\n"
              "[ESCENA 2 | FONDO=house | DURACION=2 | MUSICA=theme.wav | VOLUMEN_MUSICA=0.25]\n"
              "[ESCENA 3 | FONDO=house | DURACION=3 | MUSICA=none]\n")
    board = storyboard_from_script(script, {}, AssetLibrary(), 6, 160, 284, 30,
                                  timeline={"scenes": [{"id": str(i+1), "start": a, "end": b}
                                                       for i, (a,b) in enumerate([(0,1),(1,3),(3,6)])]})
    (tmp_path / "stick_storyboard.json").write_text(json.dumps(board))
    for name in ["global.wav", "theme.wav"]:
        (tmp_path / name).touch()
    monkeypatch.setattr(generar_video, "MUSICA_DIR", tmp_path)
    segments = generar_video._leer_musica_storyboard(
        tmp_path / "video.mp4", {"musica": "global.wav", "volumen_musica": .1}, 6)
    assert [(s["path"].name, s["start"], s["duration"], s["volume"]) for s in segments] == [
        ("global.wav", 0, 1, .1), ("theme.wav", 1, 2, .25)]


def test_image_pipeline_keeps_all_scenes_timing_and_ignores_old_images(tmp_path, monkeypatch):
    import generar_imagenes
    import main
    requests_seen = []

    class LocalSD(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.respond({})

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests_seen.append(payload)
            color = "red" if payload["prompt"].startswith("red") else "blue"
            png = io.BytesIO()
            Image.new("RGB", (160, 284), color).save(png, format="PNG")
            self.respond({"images": [base64.b64encode(png.getvalue()).decode()]})

        def respond(self, data):
            body = json.dumps(data).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), LocalSD)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setattr(generar_imagenes, "SD_API_URL", base + "/sdapi/v1/txt2img")
    monkeypatch.setattr(generar_imagenes, "SD_OPTIONS_URL", base + "/sdapi/v1/options")
    monkeypatch.setattr(main, "CLIPS_DIR", tmp_path / "clips")
    monkeypatch.setattr(main, "GUIONES_DIR", tmp_path / "guiones")
    monkeypatch.setattr(main, "SOUND_EFFECTS_DIR", tmp_path / "sounds")
    images = tmp_path / "clips/images/images"
    images.mkdir(parents=True)
    Image.new("RGB", (160, 284), "green").save(images / "old_999.png")
    (images.parent / "stick_storyboard.json").write_text(json.dumps({
        "storyboard": [{"start": 0, "music": "old-missing-track.mp3"}]}))
    source = tmp_path / "source.txt"
    source.write_text("[MODO_VIDEO]\nimage\n[RESOLUCION]\n160x284\n[GUION]\n"
                      "[ESCENA a | PROMPT=red room | DURACION=0.2]\n"
                      "[ESCENA b | PROMPT=blue room | DURACION=0.6]\n")
    try:
        output = main.crear_clip("guion", "Images", str(source))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert len(requests_seen) == 2  # duración/7 habría eliminado la segunda escena.
    board = json.loads(output.with_name("storyboard.json").read_text())
    assert [(s["script_scene"], s["start"], s["end"]) for s in board] == [("a",0,.2),("b",.2,.8)]
    streams = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(output)]))["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    assert int(video["nb_frames"]) == 24
    assert {s["codec_type"] for s in streams} == {"video", "audio"}
    for timestamp, channel in [("0.1", 0), ("0.4", 2)]:
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", timestamp, "-i", str(output),
                                       "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"])
        pixels = np.frombuffer(raw, dtype=np.uint8).reshape(-1,3).mean(axis=0)
        assert pixels[channel] > 150 and pixels[1] < 30


def test_mastering_hook_does_not_wrap_integrated_mastering():
    subprocess.run([sys.executable, "-c",
                    "import sitecustomize; import generar_video; "
                    "assert generar_video.MASTERIZACION_INTEGRADA; "
                    "assert not getattr(generar_video.generar_video, '_masterizacion_integrada', False)"],
                   cwd=ROOT, check=True)
