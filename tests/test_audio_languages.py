"""Idioma por intervención: parser -> worker -> Qwen -> audio y subtítulos."""
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import wave

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.mark.parametrize("tag,expected", [("English", "English"), ("es", "Spanish"),
                                          ("español", "Spanish"), ("Auto", "Auto")])
@pytest.mark.parametrize("structured", [False, True])
def test_language_tags_survive_audio_parsing_and_serialization(tag, expected, structured):
    from guion_audio import parsear_bloques_audio, formatear_guion_audio, limpiar_guion_audio
    from guion_escenas import explicit_script, parse_scenes
    source = f"[NARRADOR | VOZ=Ryan | IDIOMA={tag} | PAUSA=0.2]\nOnce.\n"
    if structured:
        source = "[ESCENA 1 | FONDO=classroom]\n" + source
    formatted = formatear_guion_audio(source)
    blocks = parsear_bloques_audio(formatted)
    assert blocks[0]["language"] == expected
    assert blocks[0]["voice"] == "Ryan" and blocks[0]["pause"] == "0.2"
    assert limpiar_guion_audio(formatted) == "Once."
    converted = parse_scenes(explicit_script(source, {}, None))
    assert converted[0]["entries"][0]["fields"]["IDIOMA"] == expected


def test_global_language_is_normalized_and_invalid_language_fails_before_tts(tmp_path, monkeypatch):
    import generar_audio as audio
    import main
    assert main.parsear_guion_configurado("[IDIOMA]\ninglés\n[GUION]\nHola.")["idioma"] == "English"
    assert main.parsear_guion_configurado("[GUION]\nHola.")["idioma"] == "Auto"
    with pytest.raises(ValueError, match="IDIOMA no soportado"):
        main.parsear_guion_configurado("[IDIOMA]\nEsperanto\n[GUION]\nHola.")
    source = tmp_path / "bad.txt"
    source.write_text("[ESCENA 1]\n[ANA | IDIOMA=Esperanto]\nHello.")
    monkeypatch.setattr(audio.subprocess, "run", lambda *a, **kw: pytest.fail("Se inició Qwen antes de validar"))
    with pytest.raises(ValueError, match="IDIOMA no soportado"):
        audio.generar_audio(source, tmp_path / "audio.wav")


def test_language_switch_keeps_scene_silence_voice_and_subtitle_timing(tmp_path):
    from audio_timeline import assemble_audio
    from guion_audio import parsear_bloques_audio
    from generar_subtitulos import generar_subtitulos
    script = ("[ESCENA 1 | DURACION=1.5]\n"
              "[ANA | VOZ=Ryan | IDIOMA=English | PAUSA=0.1]\nAchieve.\n"
              "[ANA | VOZ=Ryan | IDIOMA=Spanish | PAUSA=0.2]\nLograr.\n"
              "[ANA | VOZ=Ryan | PAUSA=0]\nAlcanzar.\n"
              "[ESCENA 2 | DURACION=0.5]\n")
    calls = []

    def synth(text, voice, instruction, *, language):
        calls.append((text, voice, language))
        return np.full(4800 if language == "English" else 9600, .2, dtype=np.float32), 24000

    audio, timeline = assemble_audio(parsear_bloques_audio(script), synth,
                                     lambda text: [text] if text else [], "Aiden",
                                     default_language="Spanish")
    assert calls == [("Achieve.", "Ryan", "English"), ("Lograr.", "Ryan", "Spanish"),
                     ("Alcanzar.", "Ryan", "Spanish")]
    assert len(audio) == 48000 and not np.any(audio[36000:])
    assert timeline["scenes"] == [{"id":"1", "start":0, "end":1.5},
                                  {"id":"2", "start":1.5, "end":2}]
    assert [b["language"] for b in timeline["blocks"]] == ["English", "Spanish", "Spanish"]
    assert [b["start"] for b in timeline["blocks"]] == pytest.approx([0, .3, .9])
    path = tmp_path / "audio.wav"
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        wav.writeframes((audio * 20000).astype("<i2").tobytes())
    path.with_suffix(".timeline.json").write_text(json.dumps(timeline))
    subtitles = generar_subtitulos(path, tmp_path / "subtitulos.ass")
    segments = json.loads((tmp_path / "segmentos.json").read_text())
    assert " ".join(s["text"] for s in segments) == "Achieve. Lograr. Alcanzar."
    assert "IDIOMA" not in subtitles.read_text()


@pytest.mark.parametrize("cli_language,expected_default", [(None, "Auto"), ("English", "English")])
def test_worker_sends_language_to_custom_and_cloned_voices(tmp_path, monkeypatch,
                                                          cli_language, expected_default):
    import generar_audio_qwen as worker
    calls, loads = [], []

    class Model:
        def generate_custom_voice(self, *, text, language, speaker, **kwargs):
            calls.append((text, language, speaker))
            return [np.full(2400, .2, dtype=np.float32)], 24000

        def generate_voice_clone(self, *, text, language, voice_clone_prompt, **kwargs):
            assert voice_clone_prompt[0].marker == "clone"
            calls.append((text, language, "clone"))
            return [np.full(2400, .2, dtype=np.float32)], 24000

    class Loader:
        @staticmethod
        def from_pretrained(model, **kwargs):
            loads.append(model)
            return Model()

    torch = SimpleNamespace(cuda=SimpleNamespace(is_available=lambda:True, empty_cache=lambda:None),
                            float32="float32", inference_mode=nullcontext,
                            load=lambda *a, **kw:{"items":[{"marker":"clone"}]})
    monkeypatch.setitem(sys.modules, "torch", torch)
    monkeypatch.setitem(sys.modules, "qwen_tts", SimpleNamespace(Qwen3TTSModel=Loader,
                                                                VoiceClonePromptItem=SimpleNamespace))
    monkeypatch.setattr(worker, "acelerar_voz", lambda audio, rate:(audio, rate))
    script = tmp_path / "guion.txt"
    script.write_text("[ESCENA 1]\n[ANA | VOZ=Ryan | IDIOMA=English | PAUSA=0]\nAchieve.\n"
                      "[ANA | VOZ=Ryan | IDIOMA=Spanish | PAUSA=0]\nLograr.\n"
                      f"[ANA | VOZ=clone:{tmp_path / 'voice.pt'} | IDIOMA=English | PAUSA=0]\nOnce.\n"
                      "[ANA | VOZ=Ryan | PAUSA=0]\nWelcome.\n")
    output = tmp_path / "audio.wav"
    argv = ["worker", str(script), str(output), "Aiden"]
    if cli_language:
        argv.append(cli_language)
    monkeypatch.setattr(sys, "argv", argv)
    assert worker.main() == 0
    assert calls == [("Achieve.", "English", "Ryan"), ("Lograr.", "Spanish", "Ryan"),
                     ("Once.", "English", "clone"), ("Welcome.", expected_default, "Ryan")]
    assert loads == [worker.MODEL_ID, worker.BASE_MODEL_ID, worker.MODEL_ID]
    timeline = json.loads(output.with_suffix(".timeline.json").read_text())
    assert timeline["default_language"] == expected_default and timeline["tts_language_version"] == 1
    assert [b["language"] for b in timeline["blocks"]] == ["English", "Spanish", "English", expected_default]


def test_audio_wrapper_passes_config_language_to_subprocess(tmp_path, monkeypatch):
    import generar_audio
    source, output = tmp_path / "guion.txt", tmp_path / "audio.wav"
    source.write_text("[NARRADOR | VOZ=Ryan]\nHello.")
    (tmp_path / "config.json").write_text(json.dumps({"idioma":"English"}))
    monkeypatch.setattr(generar_audio, "_python_qwen", lambda:Path(sys.executable))
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        output.write_bytes(b"stub")

    monkeypatch.setattr(generar_audio.subprocess, "run", run)
    generar_audio.generar_audio(source, output)
    assert commands[0][-2:] == ["Ryan", "English"]


def test_audio_cache_invalidates_old_and_changed_language(tmp_path, monkeypatch):
    import main
    from generar_audio import generar_audio
    monkeypatch.setattr(main, "CLIPS_DIR", tmp_path / "clips")
    monkeypatch.setattr(main, "GUIONES_DIR", tmp_path / "guiones")
    monkeypatch.setattr(main, "SOUND_EFFECTS_DIR", tmp_path / "sounds")
    monkeypatch.setenv("MCM_REUTILIZAR_AUDIO", "1")
    source = tmp_path / "source.txt"
    content = ("[MODO_VIDEO]\nstick\n[CAST]\nJHON=humanoids/jhon_young_man\n"
               "[IDIOMA]\nAuto\n[GUION]\n[ESCENA 1 | FONDO=classroom | DURACION=0.2]\n")
    source.write_text(content)
    calls = []

    def audio(ruta_guion, ruta_audio, voz, idioma):
        calls.append(idioma)
        return generar_audio(ruta_guion, ruta_audio, voz, idioma)

    monkeypatch.setattr(main, "generar_audio", audio)
    monkeypatch.setattr(main, "generar_stick_scenes", lambda **kw:[])
    monkeypatch.setattr(main, "generar_video", lambda **kw:kw["ruta_video"].write_bytes(b"stub"))
    output = main.crear_clip("guion", "Cache", str(source))
    main.crear_clip("guion", "Cache", str(source))
    assert calls == ["Auto"]
    source.write_text(content.replace("\nAuto\n", "\nEnglish\n"))
    main.crear_clip("guion", "Cache", str(source))
    assert calls == ["Auto", "English"]
    path = output.with_name("audio.timeline.json")
    timeline = json.loads(path.read_text())
    timeline.pop("tts_language_version")
    path.write_text(json.dumps(timeline))
    main.crear_clip("guion", "Cache", str(source))
    assert calls == ["Auto", "English", "English"]


def test_advance_english_has_explicit_bilingual_fragments():
    from guion_escenas import parse_scenes
    from main import parsear_guion_configurado
    config = parsear_guion_configurado((ROOT / "guiones/advance-english.txt").read_text(encoding="utf-8"))
    scenes = parse_scenes(config["guion"])
    assert config["idioma"] == "English" and len(scenes) == 74
    for scene in scenes[1:61]:
        entries = scene["entries"]
        assert [e["fields"]["IDIOMA"] for e in entries] == ["English", "Spanish"] * 3
        assert len({e["fields"]["VOZ"] for e in entries}) == 1
        assert len({e["speaker"] for e in entries}) == 1
    assert all(e["fields"]["IDIOMA"] == "English" for s in [scenes[0], *scenes[61:]] for e in s["entries"])
    spoken = " ".join(" ".join(e["text"] for s in scenes for e in s["entries"]).split())
    assert hashlib.sha256(spoken.encode()).hexdigest() == "37ffa1aafb8a68efd83d91ef4af6fb309733681ac9307c260e483f4cbaa2df17"
