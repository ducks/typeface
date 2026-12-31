"""Probe adjacent byte budgets using the same populated field-note tree."""

import json
import subprocess
import tempfile
from pathlib import Path

from scaling import CLI, fixture
from validate import validate


def probe(n):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        fixture(p, n, "normal")
        result = json.loads(subprocess.check_output([CLI, "build"], cwd=p))
        validate(p / "dist" / result["font"])
        return result["file_bytes"]


samples = {}
for budget, start in [(100000, 24), (1000000, 368)]:
    n = start
    while n not in samples:
        samples[n] = probe(n)
        n += 1 if samples[n] <= budget else -1
samples[1024] = probe(1024)
data = json.dumps(dict(sorted(samples.items())), indent=2)
Path("target/density.json").write_text(data + "\n")
print(data)
