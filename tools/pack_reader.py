from pathlib import Path
from zipfile import ZipFile, ZipInfo

path = Path("target/release/hypertype")
path.parent.mkdir(exist_ok=True, parents=True)
with path.open("wb") as f:
    f.write(b"#!/usr/bin/env python3\n")
    with ZipFile(f, "w") as z:
        z.writestr(
            ZipInfo("__main__.py"), "from hypertype_core.cli import main\nmain()\n"
        )
        for base in ["hypertype_core", "spec/hypertype/schemas"]:
            for p in sorted(Path(base).iterdir()):
                if p.suffix in (".py", ".json"):
                    z.writestr(
                        ZipInfo(str(p).replace("spec/hypertype", "hypertype_core")),
                        p.read_bytes(),
                    )
path.chmod(0o755)
