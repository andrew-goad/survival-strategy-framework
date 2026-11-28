"""Verify the distributed files in a cleanly extracted review package using only Python."""
import argparse
import hashlib
import json
from pathlib import Path


def verify(root):
    root = root.resolve()
    manifest = json.loads((root / "PACKAGE_MANIFEST.json").read_text(encoding="utf-8"))
    entries = manifest["files"]
    if not entries or len(entries) != manifest["file_count"]:
        raise ValueError("Manifest file count is inconsistent.")
    for name, entry in entries.items():
        target = (root / name).resolve()
        if not target.is_relative_to(root) or name == "PACKAGE_MANIFEST.json":
            raise ValueError(f"Unexpected manifest entry: {name}")
        data = target.read_bytes()
        if entry["bytes"] != len(data) or entry["sha256"] != hashlib.sha256(data).hexdigest():
            raise ValueError(f"Verification failed: {name}")
    return len(entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path.cwd())
    count = verify(parser.parse_args().root)
    print(f"Verified {count} distributed files.")
