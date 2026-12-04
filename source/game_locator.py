"""Find the Steam desktop edition of Football Manager 27 on macOS."""

import os
from pathlib import Path
import plistlib
import re
import subprocess

from localization import tr


STEAM_APP_ID = "4530370"
GAME_ID = "com.SportsInteractive.FootballManager27"
GAME_EXECUTABLE = "Football Manager 27"
SETTINGS = Path.home() / "Library" / "Application Support" / "FM27 Editor" / "game-path"
STEAM = Path.home() / "Library" / "Application Support" / "Steam"
APPLICATIONS_GAME = Path("/Applications/fm.app")


def _read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _vdf_values(text, key):
    matches = re.finditer(rf'"{re.escape(key)}"\s+"((?:[^"\\]|\\.)*)"', text)
    for match in matches:
        yield re.sub(r'\\(["\\])', r'\1', match[1])


def _game_bundle(path):
    path = path.expanduser()
    for bundle in (path / "Contents" / "Game" / "fm.app", path):
        try:
            with (bundle / "Contents" / "Info.plist").open("rb") as stream:
                info = plistlib.load(stream)
        except (OSError, ValueError, plistlib.InvalidFileException):
            continue
        executable = bundle / "Contents" / "MacOS" / GAME_EXECUTABLE
        if (isinstance(info, dict) and info.get("CFBundleIdentifier") == GAME_ID
                and info.get("CFBundleExecutable") == GAME_EXECUTABLE
                and executable.is_file() and os.access(executable, os.X_OK)):
            return bundle.resolve()
    return None


def _steam_candidates():
    folders = _read(STEAM / "steamapps" / "libraryfolders.vdf")
    paths = [Path(path) for path in _vdf_values(folders, "path")]
    libraries = dict.fromkeys([STEAM, *paths])
    for library in libraries:
        if not library.is_absolute():
            continue
        steamapps = library / "steamapps"
        manifest = _read(steamapps / f"appmanifest_{STEAM_APP_ID}.acf")
        directory = next(_vdf_values(manifest, "installdir"), "Football Manager 27")
        common = steamapps / "common"
        if not directory or Path(directory).name != directory or directory in (".", ".."):
            continue
        install = common / directory
        yield install / "fm.app"
        yield install / "Football Manager 27.app"
        yield install


def _choose_game():
    script = '''
on run argv
    return POSIX path of (choose file of type {"com.apple.application-bundle"} with prompt (item 1 of argv))
end run
'''
    prompt = tr("请选择 Steam 安装的 Football Manager 27 应用程序。")
    while True:
        reply = subprocess.run(["/usr/bin/osascript", "-", prompt], input=script,
                               capture_output=True, text=True)
        if reply.returncode:
            return None
        game = _game_bundle(Path(reply.stdout.rstrip("\n")))
        if game is None:
            prompt = tr("没有找到可用的 Football Manager 27。请选择 Steam 游戏文件夹中的 fm.app。")
            continue
        try:
            SETTINGS.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.write_text(f"{game}\n", encoding="utf-8")
        except OSError:
            pass
        return game


def locate_game():
    saved = _read(SETTINGS).rstrip("\n")
    if saved and (game := _game_bundle(Path(saved))):
        return game
    for path in _steam_candidates():
        if game := _game_bundle(path):
            return game
    return _game_bundle(APPLICATIONS_GAME) or _choose_game()
