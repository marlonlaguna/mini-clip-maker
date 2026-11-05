"""Catálogo local de Mini Clip Maker. Uso: python listar_recursos.py [--guardar] [--json]."""
from __future__ import annotations
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXCLUDE = {'.git', '.venv', '.venv-qwen', 'venv', 'node_modules', '__pycache__',
           '.pytest_cache', '.mypy_cache', 'dist', 'build', '.idea', '.vscode',
           'outputs', 'output', 'renders', 'videos', 'clips', 'temp', 'tmp', 'cache'}
AUDIO_EXT = {'.mp3', '.wav', '.ogg', '.flac', '.m4a', '.aac', '.opus'}
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.bmp'}
MUSIC_NAMES = {'music', 'musica', 'musicas', 'musics', 'soundtrack', 'soundtracks',
               'background_music', 'background-music', 'bgm', 'canciones', 'songs'}
SFX_NAMES = {'sfx', 'sound_effects', 'sound-effects', 'soundeffects', 'efectos',
             'efectos_sonido', 'efectos_de_sonido', 'sonidos', 'fx', 'audio_effects'}
VOICE_NAMES = {'voices', 'voice', 'voces', 'referencias', 'references', 'tts', 'narration',
               'narraciones', 'dialogos', 'dialogues', 'audios_generados', 'generated_audio'}


def normalized(text):
    return re.sub(r'[^a-z0-9]+', '_', str(text).lower()).strip('_')


def walk_files(folder):
    if not folder.is_dir():
        return
    for current, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d.lower() not in EXCLUDE and not d.startswith('.'))
        for filename in sorted(files):
            yield Path(current) / filename


def relative(path):
    return path.relative_to(ROOT).as_posix()


def asset_roots():
    candidates = [ROOT / 'stick_engine' / 'assets', ROOT / 'assets']
    return [p for p in candidates if p.is_dir()]


def read_character_folders():
    result = {}
    for asset_root in asset_roots():
        for category in ('humanoids', 'non-humanoids', 'objects'):
            base = asset_root / 'characters' / category
            if not base.is_dir():
                continue
            for character in sorted(base.iterdir()):
                if not character.is_dir():
                    continue
                key = f'{category}/{character.name}'
                names = set()
                for png in character.glob('*.png'):
                    name = re.sub(r'@\d+x\d+$', '', png.stem, flags=re.I)
                    if normalized(name) not in {'modelo', 'model', 'preview', 'reference'}:
                        names.add(name)
                if category == 'objects' and names:
                    names = {'idle'}
                result[key] = {'acciones': sorted(names), 'carpeta': relative(character),
                               'metodo': 'archivos PNG'}
    return result


def verified_characters():
    raw = read_character_folders()
    try:
        from stick_engine.assets import AssetLibrary
        library = AssetLibrary()
        for name in library.character_types():
            try:
                actions = library.actions_for(name)
                raw[name] = {'acciones': actions, 'carpeta': raw.get(name, {}).get('carpeta', ''),
                             'metodo': 'AssetLibrary (acciones válidas)'}
            except Exception as exc:
                item = raw.setdefault(name, {'acciones': [], 'carpeta': '', 'metodo': 'PNG'})
                item['aviso'] = str(exc)
    except Exception as exc:
        print(f'[AVISO] No fue posible cargar AssetLibrary: {exc}. Acciones obtenidas de PNG.', file=sys.stderr)
    return dict(sorted(raw.items()))


def backgrounds():
    backgrounds_list = {}
    for base in asset_roots():
        folder = base / 'backgrounds'
        for p in walk_files(folder):
            if p.suffix.lower() in IMAGE_EXT:
                backgrounds_list[p.stem] = relative(p)
    return dict(sorted(backgrounds_list.items()))


def audio_files():
    music, effects, other = {}, {}, {}
    for p in walk_files(ROOT):
        if p.suffix.lower() not in AUDIO_EXT:
            continue
        path_parts = [normalized(part) for part in p.relative_to(ROOT).parts[:-1]]
        if any(part in VOICE_NAMES or part.startswith('voice_') for part in path_parts):
            continue
        if 'characters' in path_parts or 'humanoids' in path_parts or 'non_humanoids' in path_parts:
            continue
        path = relative(p)
        if any(part in MUSIC_NAMES for part in path_parts):
            music[path] = p.name
        elif any(part in SFX_NAMES for part in path_parts):
            effects[path] = p.name
        else:
            other[path] = p.name
    return music, effects, other


def report_text(c):
    lines = ['=' * 72, 'CATÁLOGO DE RECURSOS — MINI CLIP MAKER', '=' * 72,
             f'Proyecto: {ROOT}', f'Generado: {c["generado"]}', '']
    def section(title, values):
        lines.extend([f'{title} ({len(values)})', '-' * 72])
        if not values:
            lines.append('  (ninguno encontrado)')
        else:
            for path, name in values.items():
                lines.append(f'  {name}  |  {path}')
        lines.append('')
    section('MÚSICA', c['musica'])
    section('EFECTOS DE SONIDO', c['efectos'])
    section('OTROS AUDIOS (revisar si son música o efectos)', c['otros_audios'])
    section('BACKGROUNDS', c['backgrounds'])
    lines.extend([f'PERSONAJES ({len(c["personajes"])})', '-' * 72])
    for character, data in c['personajes'].items():
        actions = data['acciones']
        lines.append(f'  {character}  [{len(actions)} acciones]')
        lines.append('    ' + (', '.join(actions) if actions else '(ninguna acción PNG)'))
        if data.get('aviso'):
            lines.append(f'    AVISO: {data["aviso"]}')
        lines.append('')
    if not c['personajes']:
        lines.append('  (ninguno encontrado)')
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description='Lista música, sonidos, fondos, personajes y acciones.')
    parser.add_argument('--guardar', action='store_true', help='Guarda catalogo_recursos.txt y .json en la raíz.')
    parser.add_argument('--json', action='store_true', help='Imprime el catálogo como JSON.')
    args = parser.parse_args()
    music, effects, other = audio_files()
    data = {'generado': datetime.now().isoformat(timespec='seconds'),
            'musica': music, 'efectos': effects, 'otros_audios': other,
            'backgrounds': backgrounds(), 'personajes': verified_characters()}
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.json else report_text(data))
    if args.guardar:
        (ROOT / 'catalogo_recursos.txt').write_text(report_text(data), encoding='utf-8')
        (ROOT / 'catalogo_recursos.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        print('Guardados: catalogo_recursos.txt y catalogo_recursos.json', file=sys.stderr)


if __name__ == '__main__':
    main()
