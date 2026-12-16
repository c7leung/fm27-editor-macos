#!/usr/bin/env python3
"""Build a signed, local Apple-silicon FM27 Editor.app from the recovered source."""

import argparse
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import tomllib
from uuid import UUID

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"


def write_profiles(header):
    with (SOURCE / "layout-macos.toml").open("rb") as definition:
        club_finance = tomllib.load(definition)["club_finance"]
    rows = []
    for path in sorted((SOURCE / "profiles").glob("steam-*-macos-arm64.toml")):
        with path.open("rb") as definition:
            profile = tomllib.load(definition)
        uuid = ", ".join(f"0x{byte:02x}" for byte in UUID(profile["plugin"]["uuid"]).bytes)
        arrays = ", ".join(f"{profile['arrays'][key]:#x}ULL" for key in ("players", "staff", "clubs"))
        override = profile.get("layout", {}).get("club_finance", {})
        corporate = override.get("corporate", club_finance["corporate"])
        signing_date = profile["current_date"] if path.name in {
            "steam-26797085-macos-arm64.toml",
            "steam-27154886-macos-arm64.toml",
        } else 0
        rows.append(f"    {{ {{ {uuid} }}, {arrays}, {corporate:#x}ULL, {signing_date:#x}ULL }},")
    if not rows:
        raise SystemExit("No macOS build profiles were found.")
    header.write_text("static const struct game_profile profiles[] = {\n" + "\n".join(rows) + "\n};\n")


def bundle_runtime(stage, resources):
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--onedir", "--noconfirm", "--noupx",
         "--name", "editor-runtime", "--target-architecture", "arm64",
         "--distpath", str(stage / "dist"), "--workpath", str(stage / "work"),
         "--specpath", str(stage), "--add-data", f"{SOURCE / 'layout-macos.toml'}:.",
         str(SOURCE / "standalone.py")],
        check=True,
    )
    shutil.move(stage / "dist" / "editor-runtime", resources / "runtime")

    licenses = resources / "Runtime Licenses"
    licenses.mkdir()
    shutil.copyfile(Path(sysconfig.get_path("stdlib")) / "LICENSE.txt", licenses / "Python.txt")
    for name in ("Tcl", "Tk"):
        framework = Path(sys.base_prefix) / "Frameworks" / f"{name}.framework"
        shutil.copyfile(framework / "Resources" / "license.terms", licenses / f"{name}.txt")
    pyinstaller = distribution("pyinstaller")
    bootloader_license = next(
        path for path in pyinstaller.files if path.name == "COPYING.txt" and "licenses" in path.parts
    )
    shutil.copyfile(pyinstaller.locate_file(bootloader_license), licenses / "PyInstaller.txt")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "FM27 Editor.app")
    parser.add_argument("--standalone", action="store_true", help="bundle Python and Tk with PyInstaller")
    args = parser.parse_args()
    app = args.output.resolve()
    if app.exists():
        parser.error(f"{app} already exists. Choose another --output.")
    if not app.parent.is_dir():
        parser.error("The output parent directory must exist.")

    with tempfile.TemporaryDirectory(prefix=".fm27-build-", dir=app.parent) as directory:
        stage = Path(directory)
        bundle = stage / app.name
        contents = bundle / "Contents"
        resources = contents / "Resources"
        (resources / "src").mkdir(parents=True)
        (contents / "MacOS").mkdir()
        for name in ("editor.py", "fmapi.py", "layout-macos.toml", "attributes.py",
                     "localization.py", "standalone.py", "game_locator.py", "depth_view.py", "squad_depth.py"):
            shutil.copyfile(SOURCE / name, resources / "src" / name)
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            shutil.copyfile(ROOT / name, resources / name)
        shutil.copyfile(SOURCE / "Info.plist", contents / "Info.plist")
        launcher = contents / "MacOS" / "launcher"
        shutil.copyfile(SOURCE / "launcher", launcher)
        launcher.chmod(0o755)

        if args.standalone:
            bundle_runtime(stage, resources)

        write_profiles(stage / "core_profiles.h")
        core = resources / "libfm27core.dylib"
        subprocess.run(
            ["xcrun", "clang", "-arch", "arm64", "-mmacosx-version-min=11.0", "-dynamiclib",
             "-O2", "-Wall", "-Wextra", "-I", str(stage), "-o", str(core), str(SOURCE / "core3.c")],
            check=True,
        )
        subprocess.run(["codesign", "--force", "--sign", "-", str(core)], check=True)
        subprocess.run(["codesign", "--force", "--sign", "-", str(bundle)], check=True)
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(bundle)], check=True)
        bundle.rename(app)
    print(app)


if __name__ == "__main__":
    main()
