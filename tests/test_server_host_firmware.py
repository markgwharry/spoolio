"""Host-compiled checks for how the scale firmware chooses its server host.

Builds hardware/SpoolioESP8266/ServerHost.h with the desktop compiler. Skipped
when no C++ compiler is available.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
HARDWARE = REPO_ROOT / "hardware"
SKETCH = HARDWARE / "SpoolioESP8266" / "SpoolioESP8266.ino"
HOST_LEN = 64


@pytest.fixture(scope="module")
def driver(tmp_path_factory):
    compiler = shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        pytest.skip("C++ compiler unavailable")
    output = tmp_path_factory.mktemp("server_host") / "driver"
    subprocess.run(
        [
            compiler,
            "-std=c++11",
            "-Wall",
            "-Wextra",
            "-Werror",
            str(HARDWARE / "tests" / "server_host_host_driver.cpp"),
            "-o",
            str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return output


def run_driver(driver, *args):
    result = subprocess.run(
        [str(driver), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return dict(line.split("=", 1) for line in result.stdout.splitlines())


def normalize(driver, text):
    result = run_driver(driver, "normalize", text)
    return result["host"] if result["ok"] == "1" else None


def resolve(driver, stored: bytes, has_api_key: bool):
    result = run_driver(driver, "resolve", stored.hex() or "ff", "1" if has_api_key else "0")
    return result["source"], result["host"]


def stored_host(text):
    return text.encode("ascii") + b"\x00"


def test_spoolio_era_scale_keeps_calling_the_spoolio_host(driver):
    # A scale flashed before the host was configurable has an API key in
    # EEPROM and nothing but erased flash where the host now lives.
    assert resolve(driver, b"\xff" * HOST_LEN, has_api_key=True) == (
        "legacy",
        "www.spoolio.co.uk",
    )


def test_new_scale_defaults_to_filamentarium(driver):
    assert resolve(driver, b"\xff" * HOST_LEN, has_api_key=False) == (
        "default",
        "filamentarium.app",
    )


@pytest.mark.parametrize("has_api_key", [False, True])
def test_stored_host_wins(driver, has_api_key):
    assert resolve(driver, stored_host("spools.example.org:8443"), has_api_key) == (
        "stored",
        "spools.example.org:8443",
    )


@pytest.mark.parametrize(
    "stored",
    [
        b"\x00" * HOST_LEN,  # zeroed EEPROM
        b"a" * HOST_LEN,  # no terminator
        stored_host("Spools.Example.org"),  # not canonical
        stored_host("spools example"),
        stored_host("\x01\x02garbage"),
    ],
)
def test_unusable_stored_bytes_fall_back(driver, stored):
    assert resolve(driver, stored, has_api_key=True)[0] == "legacy"
    assert resolve(driver, stored, has_api_key=False)[0] == "default"


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("filamentarium.app", "filamentarium.app"),
        ("https://filamentarium.app", "filamentarium.app"),
        ("  HTTPS://Filamentarium.App/  ", "filamentarium.app"),
        ("www.spoolio.co.uk", "www.spoolio.co.uk"),
        ("spools.example.org:8443", "spools.example.org:8443"),
        ("192.0.2.10:443", "192.0.2.10:443"),
        ("localhost", "localhost"),
        ("a" * 63, "a" * 63),
    ],
)
def test_normalize_accepts(driver, typed, expected):
    assert normalize(driver, typed) == expected


@pytest.mark.parametrize(
    "typed",
    [
        "",
        "   ",
        "https://",
        "http://spools.example.org",  # the firmware only speaks HTTPS
        "ftp://spools.example.org",
        "spools.example.org/api",
        "spools example.org",
        "user@spools.example.org",
        "spools..example.org",
        ".example.org",
        "-example.org",
        "example.org.",
        ":443",
        "example.org:",
        "example.org:0",
        "example.org:65536",
        "example.org:44a",
        "example.org:443:443",
        "[2001:db8::1]",
        "a" * 64,
    ],
)
def test_normalize_rejects(driver, typed):
    assert normalize(driver, typed) is None


def test_sketch_has_no_hardcoded_server_host():
    sketch = SKETCH.read_text(encoding="utf-8")
    assert "spoolio.co.uk" not in sketch
    assert "filamentarium.app" not in sketch
    assert '#include "ServerHost.h"' in sketch
    assert "resolveServerHost(" in sketch
