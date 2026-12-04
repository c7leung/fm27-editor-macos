#!/usr/bin/env python3
"""Build a signed, local Apple-silicon FM27 Editor.app from the recovered source."""

import argparse
from pathlib import Path
import shutil
import subprocess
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
        rows.append(f"    {{ {{ {uuid} }}, {arrays}, {corporate:#x}ULL }},")
    if not rows:
        raise SystemExit("No macOS build profiles were found.")
    header.write_text("static const struct game_profile profiles[] = {\n" + "\n".join(rows) + "\n};\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "FM27 Editor.app")
    app = parser.parse_args().output.resolve()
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
        for name in ("editor.py", "fmapi.py", "layout-macos.toml", "attributes.py", "localization.py"):
            shutil.copyfile(SOURCE / name, resources / "src" / name)
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            shutil.copyfile(ROOT / name, resources / name)
        shutil.copyfile(SOURCE / "Info.plist", contents / "Info.plist")
        launcher = contents / "MacOS" / "launcher"
        shutil.copyfile(SOURCE / "launcher", launcher)
        launcher.chmod(0o755)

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
