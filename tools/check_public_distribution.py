"""Inspect release trees and nested downloads for the MLB season inputs. Uses only Python's standard library."""
import argparse
import bz2
import csv
import gzip
import hashlib
import io
import json
import lzma
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


SEASON_HASHES = {
    "aca948e85c7daa0759d0b2e119fd913dd2cc89e8b78323a4727a252cabbf702a": "upstream 2026 Statcast",
    "89ce1fe59f64c08360d43815bf2114d5e351bb8aba99a422a61e18d39eae4bc7": "season takes",
    "b5efdd61b8161168b24b47e5ebf6d98d6206c6ab8d23d6b6a879f6e69b8eb082": "season takes (decoded)",
    "623bcf409ab31add9d84f5a2122aeba701a8312bbedcba3a23c4b1e436989f2a": "season landmarks",
    "09a5c3bd99d22ab515627404e9567437da1a9e5f8548ec9090106775cb7d143b": "season landmarks (decoded)",
}
EXTERNAL_NAMES = {"mlb_statcast_2026.csv", "takes.csv", "landmarks.csv"}
# These reviewed, bounded pitch samples are already used by the project's case and qualification tests.
SAMPLES = {
    "77bcfbc56454caa015b0cd931ad7f2857e1e15ece2c85cc99aabf757b2c057e7": "825 tracking records, three games",
    "bc86bb753d5bc6f295282586e31d27cde3f819c2f8cadc03609e682d07150d9f": "825 matched records, same three games",
    "19bca4748122ba50104e8f2a6e6a4235f37337954e397c2d9c7b50a4650308e9": "298 pitch records, Gonzales game",
}


def inspect_paths(paths):
    findings, archives, samples, other_pitch_rows = [], [], [], {}
    payloads = 0

    def inspect(name, data):
        nonlocal payloads
        payloads += 1
        digest = hashlib.sha256(data).hexdigest()
        leaf = PurePosixPath(name.split("!")[-1]).name.lower()
        base = leaf.removesuffix(".gz").removesuffix(".bz2").removesuffix(".xz")
        if digest in SEASON_HASHES or base in EXTERNAL_NAMES:
            findings.append({"path": name, "reason": SEASON_HASHES.get(digest, "external-only study input name"), "sha256": digest})
            return
        if digest in SAMPLES:
            samples.append({"path": name, "scope": SAMPLES[digest], "sha256": digest})
            return
        as_zip = zipfile.is_zipfile(io.BytesIO(data))
        if leaf.endswith((".zip", ".pptx", ".xlsx", ".docx")) and not as_zip:
            raise ValueError(f"Unreadable ZIP container: {name}")
        if as_zip:
            archives.append(name)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for member in z.infolist():
                    if not member.is_dir():
                        inspect(name + "!" + member.filename, z.read(member))
            return
        if data.startswith((b"\x1f\x8b", b"BZh", b"\xfd7zXZ\x00")):
            archives.append(name)
            decoder = gzip if data.startswith(b"\x1f\x8b") else bz2 if data.startswith(b"BZh") else lzma
            inspect(name + "!decoded", decoder.decompress(data))
            return
        if data[257:262] == b"ustar" or leaf.endswith(".tar"):
            archives.append(name)
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as t:
                for member in t:
                    if member.isfile():
                        inspect(name + "!" + member.name, t.extractfile(member).read())
            return
        # Recognize recomputed, renamed, split, or re-ordered pitch tables by their column roles.
        line = data[:8192].split(b"\n", 1)[0].strip().lower()
        if b"\x00" in line:
            return
        delimiter = b"\t" if line.count(b"\t") > line.count(b",") else b","
        cols = {c.strip(b' "\r\t') for c in line.removeprefix(b"\xef\xbb\xbf").split(delimiter)}
        if (cols & {b"pitch", b"pitch_id", b"pitch_number", b"play_id"} and
                cols & {b"game_pk", b"game", b"batter", b"batter_id", b"at_bat_number", b"pitcher"} and
                cols & {b"balls", b"strikes", b"initial_call", b"original_call", b"plate_x", b"decision", b"pitcher"}):
            rows = max(0, sum(1 for _ in csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=delimiter.decode())) - 1)
            other_pitch_rows[digest] = (name, rows)
        # Also recognize pitch records exported as JSON or embedded in JavaScript.
        if any(key in data for key in (b'"at_bat_number"', b'"initial_call"', b'"batter"', b'"game_pk"')):
            rows = max(data.count(key) for key in (b'"pitch_number"', b'"pitch_id"', b'"original_call"'))
            if rows:
                other_pitch_rows[digest] = (name, rows)
        # MLB Gameday raw feeds may be split one JSON document per game.
        if b'"allPlays"' in data and b'"liveData"' in data and b'"gameData"' in data:
            try:
                game = json.loads(data)
            except (UnicodeDecodeError, ValueError):
                return
            if isinstance(game, dict) and "liveData" in game and "gameData" in game:
                at_bats = game["liveData"].get("plays", {}).get("allPlays", [])
                rows = sum(sum(p.get("isPitch") is True for p in at_bat.get("playEvents", [])) for at_bat in at_bats)
                other_pitch_rows[digest] = (name, rows)

    roots = []
    for path in paths:
        path = Path(path)
        if not path.exists():
            raise ValueError(f"Missing distribution input: {path}")
        roots.append(path.name)
        for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
            rel = file.relative_to(path) if path.is_dir() else Path(path.name)
            if ".git" in rel.parts:
                continue
            if file.is_symlink():
                raise ValueError(f"Cannot verify a symbolic link in the distribution: {rel}")
            if file.is_file():
                inspect((path.name + "/" if path.is_dir() else "") + rel.as_posix(), file.read_bytes())
    # Count distinct content across ZIP boundaries. The currently reviewed case and three-game
    # qualification inputs above are exempt; any comparably small new pitch sample can still pass.
    if sum(rows for _, rows in other_pitch_rows.values()) > 825:
        findings.extend({"path": name, "reason": "pitch-level records exceed the bounded sample", "rows": rows}
                        for name, rows in sorted(other_pitch_rows.values()) if rows)
    return {"passed": not findings, "roots": roots, "content_objects_inspected": payloads,
            "archives_opened": archives, "reviewed_samples": samples, "findings": findings}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="Source trees, staged sites or release assets")
    parser.add_argument("--json", type=Path, help="Write a machine-readable inventory outside the scanned tree")
    args = parser.parse_args()
    result = inspect_paths(args.inputs)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for finding in result["findings"]:
        print(f'{finding["path"]}: {finding["reason"]}')
    print(f'Inspected {result["content_objects_inspected"]} objects across {len(result["archives_opened"])} containers.')
    raise SystemExit(0 if result["passed"] else 1)
