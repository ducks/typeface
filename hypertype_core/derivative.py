"""Explicit local transformation, never called by inspection or rendering."""

import subprocess
import tempfile
from pathlib import Path

from .reader import check, digest, extract, read, recover


def sanitize(original, envelope, manifest, pins, executable):
    source = recover(original, envelope, manifest, pins)
    check(source["status"] == "verified", "untrusted-parent")
    version = subprocess.check_output([executable, "--version"], timeout=5).strip()
    check(version == b"ots 9.2.0", "transform")
    with tempfile.TemporaryDirectory() as temp:
        font = Path(temp) / "input.ttf"
        font.write_bytes(original)
        out = font.with_name("output.ttf")
        subprocess.run(
            [executable, font, out], capture_output=True, timeout=15, check=True
        )
        data = read(out, 64 << 20)
    check(extract(data) in (None, manifest), "conflict")
    return (
        data,
        dict(
            origin="local",
            parent=digest(original),
            artifact=digest(data),
            manifest=digest(manifest),
            transform="ots-9.2.0",
        ),
        source["semantics"],
    )
