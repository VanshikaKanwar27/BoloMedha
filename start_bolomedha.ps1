[CmdletBinding()]
param(
 [ValidateRange(1024,65535)][int]$Port=8512,
 [string]$PythonPath=$env:ROBOVAANI_PYTHON,
 [string]$VoskModelDir=$env:ROBOVAANI_VOSK_MODEL_DIR,
 [switch]$CheckOnly
)
$ErrorActionPreference='Stop'
# Compatibility wrapper: preserve established environment keys and runtime checks.
Write-Host 'BoloMedha - Speak. Explore. Understand.'
$launchOptions=@{Port=$Port;CheckOnly=$CheckOnly}
if ($PythonPath) { $launchOptions.PythonPath=$PythonPath }
if ($VoskModelDir) { $launchOptions.VoskModelDir=$VoskModelDir }
& (Join-Path $PSScriptRoot 'start_robovaani.ps1') @launchOptions
