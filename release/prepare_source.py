"""Assemble the GitHub repository in a new local checkout from the approved operator ZIP."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from stage_pages import DOWNLOAD, MANIFEST, stage_pages
from verify_package import verify

PUBLIC_REPOSITORY = "https://github.com/andrew-goad/survival-strategy-framework.git"


def git(checkout, *args):
    return subprocess.check_output(["git", "-C", str(checkout), *args])


def assemble(archive, digest, base_checkout, output):
    base_checkout = base_checkout.resolve(strict=True)
    output = output.absolute()
    if os.path.lexists(output):
        raise ValueError("Choose a new output folder.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        root = Path(work)
        source = root / "source"
        stage_pages(archive, digest, source)
        manifest_path = source / MANIFEST
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest["files"]
        base = manifest["public_base"]
        if git(base_checkout, "rev-parse", "HEAD").decode().strip() != base:
            raise ValueError(f"The reviewed public base is {base}. Reconcile a newer main before publishing.")
        tracked = git(base_checkout, "ls-tree", "-rz", "--name-only", "HEAD").decode().split("\0")
        missing = set(tracked) - {""} - set(entries)
        if missing:
            raise ValueError(f"Operator archive would omit tracked files: {sorted(missing)}")

        # The hosted download belongs in the Pages artifact, and is separately attached to the release.
        (source / DOWNLOAD).unlink()
        (source / ".nojekyll").unlink()
        (source / "README.md").rename(source / "README.offline.md")
        shutil.copyfile(source / "release" / "README.github.md", source / "README.md")
        entries["README.offline.md"] = entries["README.md"]
        entries["README.md"] = entries["release/README.github.md"]
        manifest.update(distribution="Survival Strategy Framework | GitHub source",
                        operator_sha256=digest.lower(), file_count=len(entries), files=dict(sorted(entries.items())))
        manifest_path.write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
        verify(source)

        history = root / "history"
        subprocess.run(["git", "clone", "--quiet", "--no-local", "--no-checkout",
                        "--config", "core.autocrlf=false", "--", str(base_checkout), str(history)], check=True)
        git(history, "switch", "--quiet", "--create", "release/four-stories", base)
        shutil.move(str(history / ".git"), str(source / ".git"))
        git(source, "remote", "set-url", "origin", PUBLIC_REPOSITORY)
        git(source, "add", "--all", "--", ".")
        staged = set(git(source, "ls-files", "-z").decode().split("\0")) - {""}
        if staged != set(entries) | {MANIFEST}:
            raise ValueError("The Git index and verified source manifest disagree.")
        tree = git(source, "write-tree").decode().strip()
        if os.path.lexists(output):
            raise FileExistsError(output)
        source.rename(output)
    return base, tree, len(staged)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--sha256", required=True, help="Approved operator ZIP SHA-256")
    parser.add_argument("--base-checkout", required=True, type=Path, help="Existing clone at the reviewed public commit")
    parser.add_argument("--output", required=True, type=Path, help="New local publication checkout")
    args = parser.parse_args()
    base, tree, count = assemble(args.archive, args.sha256, args.base_checkout, args.output)
    print(f"Staged {count} source paths over {base}. Git tree {tree}.")
