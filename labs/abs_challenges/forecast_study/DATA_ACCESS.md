# Data behind Pittsburgh’s last challenge

## Play the decision

Open the Nick Gonzales replay, choose **Challenge** or **Let it stand**, and then reveal the pitch. A browser and the extracted public kit are enough. The season download is optional and is intended for analysts who want to rebuild the estimates. [Open the replay](../../../docs/showcase/abs-replay.html)

## Get the source data

The study uses two sources. **Statcast** supplies pitch tracking. **MLB Gameday** supplies the original call, official challenge ruling and each team’s remaining challenges. The framework joins those sources and creates its own pitch table, called `takes.csv.gz`.

1. **Find the 2026 Statcast file.** On the SportsDataverse release page, expand **Assets** and select **mlb_statcast_2026.csv.gz**. Save the compressed file in a local research folder outside your repository. The snapshot used for the study is 156,642,555 bytes (about 149 MiB). Leave it compressed. [Upstream release](https://github.com/sportsdataverse/sportsdataverse-data/releases/tag/mlb_statcast) · [Upstream 2026 file](https://github.com/sportsdataverse/sportsdataverse-data/releases/download/mlb_statcast/mlb_statcast_2026.csv.gz) · [Baseball Savant field definitions](https://baseballsavant.mlb.com/csv-docs)
2. **Identify your Gameday source.** An exact full-season rebuild also needs final regular-season game feeds and the two schedule snapshots. Use a source or local cache that you are authorized to use at this scale. MLB’s feed notice describes use of its data. A link in this guide identifies a source and confers no additional rights. For readers interested in a few pitches, Baseball Savant offers date, team and player filters. [MLB feed notice](https://gdx.mlb.com/components/copyright.txt) · [MLB terms](https://www.mlb.com/official-information/terms-of-use) · [Explore selected pitches](https://baseballsavant.mlb.com/statcast_search)
3. **Check the Statcast snapshot.** Use PowerShell 7 from the extracted kit root. Enter the folder containing the file when prompted. This checks the compressed bytes against those used for the published analysis.

~~~powershell
$research = (Resolve-Path -LiteralPath (Read-Host 'Folder containing mlb_statcast_2026.csv.gz')).Path
$statcast = Join-Path $research 'mlb_statcast_2026.csv.gz'
$expected = 'aca948e85c7daa0759d0b2e119fd913dd2cc89e8b78323a4727a252cabbf702a'
if ((Get-FileHash -LiteralPath $statcast -Algorithm SHA256).Hash -ne $expected) {
    throw 'The source file differs from the snapshot used in this study.'
}
~~~

If the provider updates the file, retain its date and hash. Reproducing this edition requires the identified snapshot. A revised source can support a new analysis with its own results.

## Rebuild locally with authorized Gameday inputs

Use the Python 3.12 environment in the runbook. The PowerShell examples assume its interpreter is stored in `$py`. Keep large inputs, the cache and generated row-level outputs in your local research folder. [Software and setup](../../../RUNBOOK.md)

Use a cache named **gameday** containing `schedule.json`, `dated-schedule.json` and the corresponding final game feeds named `<gamePk>.json.gz` in the format expected by the parser. If your data agreement covers automated season retrieval, the study README and source parser document its optional cache-download mode. For an offline rebuild, supply both schedules in advance. The parser can otherwise request a missing schedule even during the build step. [Source format and retrieval modes](source.py)

Run these commands in the same PowerShell session as the hash check. Choose fresh output folder names when repeating a run.

~~~powershell
$study = (Resolve-Path './labs/abs_challenges/forecast_study').Path
$cache = Join-Path $research 'gameday'
$sourceOut = Join-Path $research 'abs-source'
$labelsOut = Join-Path $research 'abs-labels'
foreach ($name in 'schedule.json', 'dated-schedule.json') {
    if (!(Test-Path -LiteralPath (Join-Path $cache $name) -PathType Leaf)) {
        throw "The offline Gameday cache needs $name."
    }
}
& $py "$study/source.py" --mode build --cache $cache --statcast $statcast --output $sourceOut
if ($LASTEXITCODE -ne 0) { throw 'The season build stopped. See the message above.' }
$takes = Join-Path $sourceOut 'takes.csv.gz'
& $py "$study/targets.py" --takes $takes --output $labelsOut
if ($LASTEXITCODE -ne 0) { throw 'The opportunity-label build stopped. See the message above.' }
$landmarks = Join-Path $labelsOut 'landmarks.csv.gz'
& $py "$study/waiting.py" $landmarks
~~~

**What to check.** The published season included 2,422 of 2,430 games and 366,426 regulation takes. The recorded compressed ledger SHA-256 is `89ce1fe59f64c08360d43815bf2114d5e351bb8aba99a422a61e18d39eae4bc7`. Compare the generated `source-summary.json` and the game exclusions with the reference. In the comparable later-game sample, the first better opportunity had appeared for 33 of 479 passes by the end of the seventh inning, 103 by the end of the eighth and 139 by the end of regulation. [Source summary](data/source-summary.json) · [Study methods and results](README.md)

To refit the forecasting models, install the numerical libraries described in the runbook, then use the files you just generated.

~~~powershell
& $py -m pip install -r requirements-models.txt
if ($LASTEXITCODE -ne 0) { throw 'The model dependencies did not install.' }
$fitOut = Join-Path $research 'abs-fit'
& $py "$study/model.py" --takes $takes --landmarks $landmarks --output-dir $fitOut
~~~

Open `forecast_result.json` in the fit folder and compare the two April 10 estimates with the published results. [Published estimates](forecast_result.json)

**About the evidence.** Andrew Goad developed this independent educational analysis using MLB Gameday records and Statcast data accessed through SportsDataverse. MLB supplies official rulings for challenged pitches. For pitches players passed, the study estimates whether the call could have been overturned. The forecasts and interpretations are Andrew’s own. The project is unaffiliated with Major League Baseball.
