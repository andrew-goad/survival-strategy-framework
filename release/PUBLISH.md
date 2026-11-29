# Prepare the GitHub source, website and release

Use this guide to move an owner-approved release to GitHub. Readers who want to run a study can go directly to the [operator instructions](../RUNBOOK.md).

## Assemble the exact source locally

Use Python 3.10 or later and Git with the `switch` command. The starting checkout must contain the reviewed public commit `620991e428942b0cc09faaafc111670ad35deca2`. Its 54-commit history includes the original business requirements, code and July study outputs. From a working folder containing the release ZIP, run the commands below in PowerShell. Use short, new folder names on Windows.

```powershell
$archive = (Resolve-Path ./Survival_Strategy_Four_Stories.zip).Path
$expected = (Read-Host 'Paste the approved operator ZIP SHA-256').Trim()
if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $expected) { throw 'ZIP checksum differs' }
Expand-Archive -LiteralPath $archive -DestinationPath ./kit
git clone https://github.com/andrew-goad/survival-strategy-framework.git ./public-base
python ./kit/release/prepare_source.py --archive $archive --sha256 $expected --base-checkout ./public-base --output ./source-review
git -C ./source-review diff --cached --stat
python ./source-review/tools/verify_package.py ./source-review
```

The command builds a separate local branch called `release/four-stories` with all changes staged. The original checkout stays available for comparison. The publication README opens the rendered GitHub Pages case. `README.offline.md` retains the operator's local file links. The repository's own `PACKAGE_MANIFEST.json` verifies that difference and records the operator ZIP hash. The original July output files remain in `outputs/`, with their provenance in [the reference study guide](../outputs/README.md).

If the public branch advances before release, reconcile its changes before updating the recorded base. The source assembler checks that all previously tracked paths survive and that the Git index matches the verified publication tree.

## Stage the visitor website

```powershell
python ./kit/tools/stage_pages.py --archive $archive --sha256 $expected --output ./pages-ready
```

Check both proposed trees and the project’s downloadable archives with the bundled distribution checker. The checker opens nested archives and checks the known season ledgers and pitch-level records. Run it again over the complete release assets directory once the companion ZIP and preview are in place.

```powershell
python ./kit/tools/check_public_distribution.py ./source-review ./pages-ready
if ($LASTEXITCODE -ne 0) { throw 'Review the flagged distribution files before continuing.' }
```

Use a fresh staging folder. Publish it as a complete replacement so retired ZIPs and research files from an earlier deployment cannot survive alongside this release. The pitch ledger and the pass-level table belong in the analyst’s separate research directory. The release notes link directly to the public website and to the versioned data guide in the repository.

Deploy the **contents of the complete `pages-ready` directory** to the project Pages site. It includes the root `index.html`, `.nojekyll`, the `docs/showcase/` pages, sibling `labs/` and the exact downloadable ZIP. Preserve relative paths. The expected first stop is `https://andrew-goad.github.io/survival-strategy-framework/docs/showcase/index.html#day30`.

## Publish the release after approval

1. Review the staged repository diff. Commit and push the reviewed branch, then merge it through the repository's normal process. Record the resulting full commit SHA.
2. Create a draft GitHub Release using proposed tag `v1.0.0` at that commit. Confirm that the tag is available on the publication date. Use the title **Survival Strategy Framework 1.0.0 — Four decisions about timing** and the copy in [RELEASE_NOTES.md](RELEASE_NOTES.md).
3. Attach the approval-matched operator ZIP and its published checksum, plus the validation and reader-preview assets specified in the release notes. The automatically generated GitHub source archives contain the repository edition. Use the separately attached operator ZIP for the hash-verified offline experience.
4. Publish the approved Pages artifact and release. Starting as a visitor from the rendered repository README, follow the merchants, Pittsburgh, Green Bay, both mortgage choices and the four-ticket guide. Download the operator ZIP from both the site and the release and check each hash against the approved value. Record the release URL, tag, commit and Pages URL in the deployment record.

GitHub's release editor, tag target and attachment controls are described in its [release guide](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository). For a Pages deployment using Actions, see [custom Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).

## Attribution

The original repository has no project-wide license. The included MSBF license accompanies that study's public inputs. The field-study guides record their own data sources and attribution. Preserve those files in both source and release.

## Maintain the current GitHub source manifest

After changing the source, stage intended additions and deletions so Git knows which files belong in the checkout. From the repository root, run the following commands using Python 3.10 or later.

```powershell
python tools/source_manifest.py --write
python tools/source_manifest.py
git add PACKAGE_MANIFEST.json
```

The check compares the tracked paths, file sizes and SHA-256 digests with the GitHub source manifest. It runs on pull requests targeting main and on pushes to main. The released offline ZIP has its own manifest and published digest.
