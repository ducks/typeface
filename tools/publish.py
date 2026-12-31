"""One switch per publication. dist is generated output owned by one project."""

import ctypes
import json
import os
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from hypertype_core.reader import check, digest, extract, read, recover


def swap(new, old):
    if not old.exists():
        new.rename(old)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith("linux"):
        result = libc.renameat2(-100, bytes(new), -100, bytes(old), 2)
    elif sys.platform == "darwin":
        result = libc.renamex_np(bytes(new), bytes(old), 2)
    else:
        raise RuntimeError("atomic directory swap unavailable")
    if result:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))


def publish(source, filename):
    dest = Path("dist")
    check(not dest.is_symlink(), "symlinked dist")
    with TemporaryDirectory(dir=".") as root:
        stage = Path(root) / "next"
        if dest.exists():
            total = 0
            for i, p in enumerate(dest.rglob("*")):
                check(
                    i < 30000 and not p.is_symlink() and (p.is_file() or p.is_dir()),
                    "unsafe output or symlink",
                )
                total += p.stat().st_size
                check(total <= 1 << 30, "output limit")
            shutil.copytree(dest, stage)
        else:
            stage.mkdir()
        if filename:
            data = read(source / filename, 64 << 20)
            raw = extract(data)
            envelope = json.dumps(
                dict(spec="0.1", artifact=digest(data), manifest=digest(raw)),
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
            doc = recover(data, envelope, raw)["semantics"]
            variant = doc["variant"]
            for sub in ("specimens", "semantic", "releases"):
                old = stage / sub / variant
                if old.exists():
                    shutil.rmtree(old)
            if "viewport" not in json.loads(read(source / "manifest.json")):
                # Only remove legacy screen outputs belonging to the previous graph.
                previous = stage / "routes.json"
                if previous.exists():
                    prior = json.loads(read(previous))
                    names = {r["route"] for r in prior}
                    for old in stage.iterdir():
                        if (
                            old.suffix in (".txt", ".svg")
                            and old.stem.rpartition("-")[0] in names
                            and old.stem.endswith(("-light", "-dark"))
                        ):
                            old.unlink()
            for out in (source, source / "releases" / variant):
                out.mkdir(parents=True, exist_ok=True)
                (out / "application.manifest.json").write_bytes(raw)
                (out / "release.json").write_bytes(envelope)
            (source / "releases" / variant / "application.ttf").write_bytes(data)
        shutil.copytree(source, stage, dirs_exist_ok=True)
        if filename:
            for folder, font in [
                (stage, filename),
                (stage / "releases" / variant, "application.ttf"),
            ]:
                check(
                    read(folder / font, 64 << 20) == data
                    and read(folder / "application.manifest.json") == raw
                    and read(folder / "release.json") == envelope,
                    "staging corruption",
                )
        if os.environ.get("TYPEFACE_FAIL_BEFORE_SWAP") == "1":
            raise RuntimeError("injected publication failure")
        swap(stage, dest)


if __name__ == "__main__":
    publish(Path(sys.argv[2]), sys.argv[3])
