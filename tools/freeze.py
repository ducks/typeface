"""Explicitly create test vectors in a NEW directory. Public test key material only."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from hypertype_core.reader import digest, signed_bytes

root = Path(sys.argv[1])
root.mkdir()
src = Path("examples/directory/dist")
test = Ed25519PrivateKey.from_private_bytes(
    hashlib.sha256(b"public Hypertype 0.1 test key").digest()
)
key = test.public_key().public_bytes_raw().hex()
font = (src / "directory.ttf").read_bytes()
raw = (src / "application.manifest.json").read_bytes()
(root / "original.ttf").write_bytes(font)
(root / "application.manifest.json").write_bytes(raw)
subprocess.run(
    [sys.executable, "-m", "ots", root / "original.ttf", root / "sanitized.ttf"],
    check=True,
)
for name in ["original", "sanitized"]:
    env = dict(
        spec="0.1",
        manifest=digest(raw),
        artifact=digest((root / (name + ".ttf")).read_bytes()),
        key=key,
    )
    if name == "sanitized":
        env.update(parent=digest(font), transform="ots-9.2.0")
    env["signature"] = test.sign(signed_bytes(env)).hex()
    (root / (name + ".json")).write_text(json.dumps(env, sort_keys=True))
(root / "altered.json").write_bytes(raw.replace(b"Directory", b"Discovery"))
(root / "mismatch.json").write_bytes(
    Path("examples/placeville/dist/application.manifest.json").read_bytes()
)
(root / "malformed.json").write_bytes(b'{"spec":')
(root / "oversized.recipe").write_text(
    "Repeat ASCII space 8388609 times, no newline.\n"
)
for p in sorted(root.iterdir()):
    print(digest(p.read_bytes())[7:], p.name)
