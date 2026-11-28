#requires -Version 7.0
[CmdletBinding()]
param(
    [ValidateSet('YourQuestion', 'MSBF', 'Retention', 'ModelComparison')][string] $Lab = 'YourQuestion',
    [Parameter(Mandatory)][string] $OutputDirectory,
    [ValidateRange(500, 2147483647)][int] $Records,
    [ValidateRange(0, 2147483647)][int] $Seed,
    [string] $Config,
    [string] $Data,
    [switch] $Fit,
    [switch] $CompareModels,
    [string] $Python = 'python'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$arguments = @((Join-Path $PSScriptRoot 'tools/run_showcase.py'), '--lab', $Lab, '--output-directory', $OutputDirectory)
if ($PSBoundParameters.ContainsKey('Records')) { $arguments += @('--records', $Records) }
if ($PSBoundParameters.ContainsKey('Seed')) { $arguments += @('--seed', $Seed) }
if ($PSBoundParameters.ContainsKey('Config')) { $arguments += @('--config', $Config) }
if ($PSBoundParameters.ContainsKey('Data')) { $arguments += @('--data', $Data) }
if ($Fit) { $arguments += '--fit' }
if ($CompareModels) { $arguments += '--compare-models' }
& $Python @arguments
exit $LASTEXITCODE
