"""Check or refresh the current GitHub checkout's file inventory."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from verify_package import verify

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "PACKAGE_MANIFEST.json"


def main(write):
    path = ROOT / MANIFEST
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["distribution"] != "Survival Strategy Framework | GitHub source":
        raise SystemExit("Run this command in the GitHub source checkout.")
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    tracked = set(names) - {"", MANIFEST}
    if write:
        entries = {}
        for name in sorted(tracked):
            payload = (ROOT / name).read_bytes()
            entries[name] = {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
        data.update(file_count=len(entries), files=entries)
        path.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))
    else:
        difference = tracked.symmetric_difference(data["files"])
        if difference:
            raise SystemExit("Manifest and tracked paths differ: " + ", ".join(sorted(difference)))
    print(f"Verified {verify(ROOT)} tracked source files.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Record sizes and checksums after a reviewed source edit.")
    main(parser.parse_args().write)
