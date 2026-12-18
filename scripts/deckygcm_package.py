"""Check the complete official DeckyGCM tree as data; never import plugin code."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(directory, inventory=None):
    inventory = inventory or json.loads((ROOT / 'data/deckygcm_files.json').read_text())
    directory = Path(directory)
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('未找到完整插件目录')
    for name, digest in inventory['files'].items():
        relative = PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or str(relative) != name:
            raise ValueError('插件文件清单异常')
        target = directory / name
        for part in (target, *target.parents):
            if part == directory.parent:
                break
            if part.is_symlink():
                raise ValueError('插件文件不能是链接')
        if not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('插件文件缺失或不完整：' + name)
    metadata = json.loads((directory / 'plugin.json').read_text())
    package = json.loads((directory / 'package.json').read_text())
    if metadata.get('name') != 'DeckyGCM' or package.get('version') != inventory['version']:
        raise ValueError('插件名称或版本不符合预期')


def version_tuple(value):
    pieces = value.split('.')
    if len(pieces) != 3 or not all(piece.isdigit() for piece in pieces):
        raise ValueError('版本号不符合预期')
    return tuple(map(int, pieces))


def verify_release(directory, version, digest, source=None):
    baseline = json.loads((ROOT / 'data/deckygcm_files.json').read_text())
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError('未找到完整插件目录')
    if source:
        source = Path(source)
        files = {}
        for path in source.rglob('*'):
            if path.is_symlink():
                raise ValueError('插件文件不能是链接')
            if path.is_file():
                files[path.relative_to(source).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        inventory = {'version': version, 'sha256': digest, 'files': files}
        if not {'main.py', 'plugin.json', 'package.json', 'dist/index.js'} <= files.keys():
            raise ValueError('插件缺少运行文件')
        if version == baseline['version']:
            check(directory, baseline)
        check(directory, inventory)
        (directory / '.renkit-files.json').write_text(json.dumps(inventory))
        return
    installed = json.loads((directory / 'package.json').read_text())['version']
    if version_tuple(installed) < version_tuple(version):
        raise ValueError('插件有新版本')
    if installed == baseline['version']:
        check(directory, baseline)
        return
    manifest = directory / '.renkit-files.json'
    if manifest.is_symlink() or not manifest.is_file():
        if version_tuple(installed) > version_tuple(version):
            # Preserve a newer official installation when mirror metadata is older.
            check(directory, {'version': installed, 'files': {
                name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
                for name in ('main.py', 'plugin.json', 'package.json', 'dist/index.js')}})
            return
        raise ValueError('缺少当前版本文件清单')
    inventory = json.loads(manifest.read_text())
    if inventory['version'] != installed or (installed == version and inventory['sha256'] != digest):
        raise ValueError('插件文件清单版本不符')
    if not {'main.py', 'plugin.json', 'package.json', 'dist/index.js'} <= inventory['files'].keys():
        raise ValueError('插件文件清单不完整')
    check(directory, inventory)


if __name__ == '__main__':
    try:
        if len(sys.argv) >= 4:
            verify_release(Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
        else:
            check(Path(sys.argv[1]))
    except (OSError, ValueError, IndexError, KeyError, TypeError) as error:
        print('DeckyGCM 文件检查未通过：' + str(error), file=sys.stderr)
        sys.exit(1)
