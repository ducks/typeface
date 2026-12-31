import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypertype_core import reader as ht
from hypertype_core.cli import navigate, render
from tools.conformance import file

CLI = Path("target/debug/typeface").resolve()


class Interop(unittest.TestCase):
    def test_bounds(self):
        for raw in [
            b"[" * 33 + b"]" * 33,
            b'{"a":true,"a":false}',
            b'"\\ud800"',
            b"1e99",
            b"NaN",
            b" " * ((8 << 20) + 1),
        ]:
            with self.assertRaises(ht.Failure):
                ht.parse(raw)
        self.assertEqual(ht.classify(ht.recover, b"bad")["status"], "invalid")

    def test_mutations(self):
        rng = random.Random(42)
        for _ in range(256):
            b = bytearray(file("application.manifest.json"))
            b[rng.randrange(len(b))] = rng.randrange(256)
            try:
                ht.validate(ht.parse(b))
            except ht.Failure:
                pass
        m = json.loads(file("application.manifest.json"))
        for bad in [
            "ttps://a:b@host/",
            "ttps://user@host",
            "https://a",
            "ttps://a/../x",
            "ttps://a/%20",
            "ttps://a/./",
            "ttps://a/\n",
            "ttps://a///",
            "ttps://a/\\b",
        ]:
            m["destinations"][1]["target"] = bad
            with self.assertRaises(ht.Failure):
                ht.validate(m)

    def test_inert(self):
        with (
            patch("socket.socket", side_effect=AssertionError),
            patch("subprocess.Popen", side_effect=AssertionError),
        ):
            m = ht.recover(file("original.ttf"))["semantics"]
            m["name"] = "<script>test</script>"
            html = render(m, None, True)
            self.assertNotIn("<script>", html)
            self.assertNotIn("href=", html)
            self.assertIn("ttps://", render(m, "/"))

    def test_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            src = root / "typeface.toml"
            shutil.copyfile("library/starter.toml", src)

            def run(fail=False):
                env = os.environ | {"TYPEFACE_FAIL_BEFORE_SWAP": str(int(fail))}
                return subprocess.run(
                    [CLI, "build"], cwd=root, env=env, capture_output=True
                )

            self.assertEqual(run().returncode, 0)
            dist = root / "dist"

            def snapshot():
                return {
                    f.relative_to(dist): ht.digest(f.read_bytes())
                    for f in dist.rglob("*")
                    if f.is_file()
                }

            first = snapshot()
            self.assertTrue(any(p.name == "about.svg" for p in first))
            src.write_text(
                src.read_text().split("keys=")[0]
                + 'body=[{kind="Text",text="Only page"}]\n'
            )
            self.assertIn(b"injected publication failure", run(True).stderr)
            self.assertEqual(first, snapshot())
            self.assertEqual(run().returncode, 0)
            self.assertFalse(
                any(p.name in ("about.svg", "about.txt") for p in snapshot())
            )
            m = ht.load(dist / "portfolio.ttf", dist / "release.json")["semantics"]
            self.assertEqual(len(m["routes"]), 1)
            path = root / "map.json"
            path.write_text('{"start":{"directory":"../"}}')
            with self.assertRaises(ht.Failure):
                navigate(path, [])
            (dist / "unsafe").symlink_to(src)
            self.assertIn(b"symlink", run().stderr)
