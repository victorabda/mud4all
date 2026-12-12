import re
from pathlib import Path

import pytest

from mud4all import build

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("system, machine, python, bits, expected", [
    ("win32", "AMD64", (3, 13), 64, "MUD4ALL-WIN"),
    ("win32", "AMD64", (3, 8), 64, "MUD4ALL-WIN-LEGACY"),
    ("win32", "x86", (3, 8), 32, "MUD4ALL-WIN-LEGACY-32"),
    ("darwin", "arm64", (3, 13), 64, "MUD4ALL-MACOS"),
    ("darwin", "x86_64", (3, 13), 64, "MUD4ALL-MACOS-INTEL"),
    ("linux", "x86_64", (3, 12), 64, "MUD4ALL-LINUX"),
    ("linux", "aarch64", (3, 14), 64, "MUD4ALL-LINUX-ARM"),
    ("freebsd14", "amd64", (3, 11), 64, "MUD4ALL"),
])
def test_client_id_of_each_build(system, machine, python, bits, expected):
    assert build.client_id(build.build_key(system, machine, python, bits)) == expected


def test_installer_names():
    assert build.installer_name("0.1.0", "exe", "win-legacy-32") == "MUD4all-0.1.0-Win-Legacy-32.exe"
    assert build.installer_name("0.1.0", "deb", "linux-arm") == "MUD4all-0.1.0-Linux-ARM.deb"


def test_inno_setup_uses_the_same_suffixes():
    iss = (ROOT / "packaging" / "mud4all.iss").read_text(encoding="utf-8-sig")
    suffixes = set(re.findall(r'#define FileSuffix "([^"]+)"', iss))
    assert suffixes == {build.SUFFIXES[key] for key in ("win", "win-legacy", "win-legacy-32")}
    assert "OutputBaseFilename=MUD4all-{#AppVersion}-{#FileSuffix}" in iss
