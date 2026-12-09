# Prepare the operator and website

For a study, start with the [runbook](../RUNBOOK.md). For publication, work from a clean Git checkout of the intended version, with Python 3.12 and Git installed. Build outside the checkout in a fresh directory.

The current root [README](../README.md) is the maintained GitHub-facing body. Keep [release/README.github.md](README.github.md) byte-for-byte synchronized before using the runbook's copy instruction; the template's repository paths are intended to resolve from the repository root. Use absolute Pages URLs for readable or interactive HTML actions. Keep `README.offline.md` and its local relative links separate.

## Build the operator from the tagged source

```powershell
python tools/source_manifest.py
python release/build_operator.py --output ../release-assets/Survival_Strategy_Four_Stories.zip
$zip = '../release-assets/Survival_Strategy_Four_Stories.zip'
$hash = (Get-FileHash $zip -Algorithm SHA256).Hash
python tools/stage_pages.py --archive $zip --sha256 $hash --output ../pages-ready
python tools/check_public_distribution.py ../pages-ready ../release-assets
```

The source inventory verifies tracked paths and their bytes. The builder uses the local README in the ZIP and includes the GitHub README under `release/`. The resulting archive includes its own inventory. Stage the entire website so relative paths to the four studies and the operator download resolve. Publish it to the Pages branch with a Pages-specific manifest covering the hosted ZIP and `.nojekyll` as well as its extracted files. Preserve the upstream source and sample-data notices together with the project’s MIT license.

## Verify and publish the release

Extract the operator to a new folder and run `python tools/verify_package.py .` from the extracted root. Run the regression suite with the release requirements and repeat the question-file cases through Python and PowerShell. Record the operator digest, exact runtime and results in the version-specific validation companion. If reusing an earlier reader preview, identify its original edition in the release notes. Generate SHA256SUMS.txt for the operator, companion and preview, then check the complete release with the distribution scanner.

Use a new version tag on the verified source commit. Write release notes for that specific edition and publish them with its named downloads. The current [edition and release index](RELEASE_NOTES.md) distinguishes the current source from historical operators; it is not the release body for a newly built operator. Keep historical tags, assets, original release text and dated validation scopes intact. After deployment, download the ZIP from GitHub Releases and from the public homepage, compare the hashes and test the exported workbench files. The [v1.0.0 procedure](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.0/release/PUBLISH.md) documents how the original edition was assembled from the approved historical ZIP.

## Refresh the source inventory after a change

Stage additions and deletions before running these commands, so Git knows which paths belong in the checkout.

```powershell
python tools/source_manifest.py --write
python tools/source_manifest.py
git add PACKAGE_MANIFEST.json
```

After building a new operator, record its digest in the source manifest’s `operator_sha256` field. This field is external to the operator ZIP. The source check runs for pushes and pull requests targeting main.

## Publish reading-guide changes between releases

The public runbook and Pittsburgh data guide also have HTML editions that work from a local checkout. After editing either Markdown source, run `python tools/render_reading_guides.py` with Pandoc installed and review both HTML files. A guide-only update to Pages copies the current `RUNBOOK.html`, `labs/abs_challenges/forecast_study/DATA_ACCESS.html`, `docs/showcase/reading-guide.css` and the two linking showcase HTML pages to the same paths on the Pages branch. Include the Markdown sources if they changed, refresh the Pages file inventory, and check the links and existing hosted operator checksum. Released downloads continue to reproduce from their tags.
