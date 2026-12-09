# Survival Strategy Framework - editions and releases

The current repository and the published operator releases are separately versioned. Choose the source and documentation that match the work you want to inspect or reproduce.

| Edition | What it contains | Where to start |
| --- | --- | --- |
| Current repository | Current framework, source, study guides and browser presentation files. The included device example has its own inputs and fitting procedure. | [Project overview](../README.md), [complete 180-device study](../labs/your_question/README.md), [runbook](../RUNBOOK.md), [changes](../CHANGELOG.md) |
| Historical v1.0.1 operator | Original four-story package plus the duplicate-question-property validation patch. It is not an offline copy of all later presentation changes. | [Release and assets](https://github.com/andrew-goad/survival-strategy-framework/releases/tag/v1.0.1), [original release notes](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.1/release/RELEASE_NOTES.md), [version-specific runbook](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.1/RUNBOOK.md) |
| Historical v1.0.0 operator | Original four-story interface, reader preview and original browser/study evidence. | [Release and assets](https://github.com/andrew-goad/survival-strategy-framework/releases/tag/v1.0.0), [original release notes](https://github.com/andrew-goad/survival-strategy-framework/blob/v1.0.0/release/RELEASE_NOTES.md) |

## Choose and verify a historical download

Use the named **Survival_Strategy_Four_Stories.zip** from the release you intend to reproduce. Compare its hash with that release's **SHA256SUMS.txt**, extract it into a new folder and follow the runbook inside that package. The automatic **Source code** archives are tagged repository snapshots, not the named tested operator.

The preview first published with v1.0.0 is reused and explicitly identified in v1.0.1. The v1.0.1 validation companion covers the question-reader patch; the original broader evidence remains attached to its original version. Each qualification retains its original date, executor, environment and scope.

## Reproduction boundaries

The current complete device study is distinct from the historical merchant forecasts. Refitting those merchant models requires private daily inputs that are not supplied here. Public baseball rebuilds require authorized upstream inputs as described in their data guide. The original code and documentation retain the MIT License; upstream data keep their own terms.

Any later operator release will identify its own source/tag, package, checksums and validation. An older asset or a separately hosted kit is not relabeled as that successor.
