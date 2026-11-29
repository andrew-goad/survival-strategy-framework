"""Build the reproducible operator ZIP from the verified GitHub source edition."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from source_manifest import main as verify_source
from stage_pages import MANIFEST


def write_operator(output):
    if output.exists():
        raise FileExistsError(f"Choose a new output file: {output}")
    verify_source(False)
    source = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
    # GitHub keeps the online README at the root. The ZIP opens local reading paths.
    entries = {name: ROOT / name for name in source["files"]
               if not name.startswith(".github/") and name != "README.offline.md"}
    entries["README.md"] = ROOT / "README.offline.md"
    entries["release/README.github.md"] = ROOT / "README.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as workspace:
        candidate = Path(workspace) / "operator.zip"
        records = {}
        with ZipFile(candidate, "w") as archive:
            def add(name, payload):
                info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, payload, compress_type=ZIP_DEFLATED, compresslevel=9)
            for name, path in sorted(entries.items()):
                payload = path.read_bytes()
                records[name] = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
                add(name, payload)
            manifest = {"distribution": "Survival Strategy Framework | Four decisions about timing",
                        "version": source["version"], "public_base": source["public_base"],
                        "file_count": len(records), "files": records}
            add(MANIFEST, (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
        # Both files share a filesystem. An existing destination is never overwritten.
        os.link(candidate, output)
    print(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    write_operator(parser.parse_args().output)
