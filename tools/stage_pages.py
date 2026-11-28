"""Stage an approved Survival Strategy Framework ZIP as a complete GitHub Pages artifact."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from check_public_distribution import inspect_paths

HOME = Path("docs/showcase/index.html")
MANIFEST = "PACKAGE_MANIFEST.json"
DOWNLOAD = Path("docs/showcase/downloads/Survival_Strategy_Four_Stories.zip")


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(part)
    return digest.hexdigest()


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.downloads = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.urls.extend(values[key] for key in ("href", "src") if values.get(key))
        if "data-kit-download" in values:
            self.downloads.append(values["data-kit-download"])


def check_pages(stage):
    for landing in (stage / "index.html", stage / HOME, stage / "release/README.github.md"):
        if not landing.is_file():
            raise ValueError(f"Missing publication entry point: {landing.relative_to(stage)}")
    links_checked = 0
    for page in sorted(stage.rglob("*.html")):
        parser = PageLinks()
        parser.feed(page.read_text(encoding="utf-8"))
        if page == stage / HOME and parser.downloads != [DOWNLOAD.relative_to(HOME.parent).as_posix()]:
            raise ValueError("The homepage download does not point at the staged archive.")
        for url in parser.urls + parser.downloads:
            link = urlsplit(url)
            if link.scheme or link.netloc:
                continue
            path = unquote(link.path)
            if not path:
                continue
            target = (page.parent / path).resolve()
            if not target.is_relative_to(stage) or not target.exists():
                raise ValueError(f"Missing local resource in {page.relative_to(stage)}: {url}")
            links_checked += 1
    return links_checked


def stage_pages(archive, expected, output):
    output = output.absolute()
    if output.exists():
        raise ValueError("Choose a new output folder.")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError("Supply the complete 64-character SHA-256 from the release receipt.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary).resolve() / "pages"
        download = stage / DOWNLOAD
        download.parent.mkdir(parents=True)
        shutil.copyfile(archive, download)
        if sha256_file(download) != expected.lower():
            raise ValueError("The archive differs from the supplied SHA-256.")
        # Check the archive including nested downloads before installing a Pages or source tree.
        audit = inspect_paths([download])
        if audit["findings"]:
            raise ValueError("Season pitch data in the release: " + "; ".join(x["path"] for x in audit["findings"]))
        with ZipFile(download) as bundle:
            members = bundle.namelist()
            manifest_bytes = bundle.read(MANIFEST)
            manifest = json.loads(manifest_bytes)
            entries = manifest["files"]
            if (not entries or len(entries) != manifest["file_count"] or
                    len(members) != len(set(members)) or set(members) != set(entries) | {MANIFEST}):
                raise ValueError("The ZIP members and package manifest disagree.")
            for name, entry in entries.items():
                rel = PurePosixPath(name)
                if (rel.is_absolute() or rel.as_posix() != name or
                        any(part in {"..", ".git"} for part in rel.parts) or
                        "\\" in name or ":" in name or name in {MANIFEST, DOWNLOAD.as_posix()}):
                    raise ValueError(f"Unexpected archive path: {name}")
                target = stage / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(name) as src, target.open("xb") as dest:
                    shutil.copyfileobj(src, dest)
                if target.stat().st_size != entry["bytes"] or sha256_file(target) != entry["sha256"]:
                    raise ValueError(f"Payload differs from its manifest: {name}")
        (stage / MANIFEST).write_bytes(manifest_bytes)
        # Keep the staged project root and its sibling labs/ tree intact on Pages.
        (stage / ".nojekyll").touch()
        links = check_pages(stage)
        if output.exists():
            raise ValueError("The output folder was created by another process.")
        stage.rename(output)
    return len(entries), links


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path, help="The exact approved release ZIP")
    parser.add_argument("--sha256", required=True, help="SHA-256 from the separate release receipt")
    parser.add_argument("--output", required=True, type=Path, help="A new folder for the Pages artifact")
    args = parser.parse_args()
    count, links = stage_pages(args.archive, args.sha256, args.output)
    print(f"Staged {count} verified payloads and the approved download. Checked {links} local HTML resources.")
