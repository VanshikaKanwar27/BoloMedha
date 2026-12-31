[CmdletBinding()]
param(
    [ValidateRange(1024,65535)][int]$Port = 8512,
    [string]$PythonPath = $env:ROBOVAANI_PYTHON,
    [string]$VoskModelDir = $env:ROBOVAANI_VOSK_MODEL_DIR,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$repoRoot = $PSScriptRoot
$application = Join-Path $repoRoot '01_educational_models\src\unified_classifier_app.py'
if (-not (Test-Path -LiteralPath $application -PathType Leaf)) {
    throw 'Keep this script in the Documents BoloMedha working repository root.'
}
if ([string]::IsNullOrWhiteSpace($PythonPath)) {
    $PythonPath = Join-Path $env:USERPROFILE '.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\phase7_multimodal_20261118\runtime\Scripts\python.exe'
}
if ([string]::IsNullOrWhiteSpace($VoskModelDir)) {
    $VoskModelDir = Join-Path $env:USERPROFILE '.codex\visualizations\2026\10\21\01a15ef0-828a-7b22-a623-81c0e1ab513b\local_speech_models\vosk-model-small-en-us-0.15'
}
if (-not (Test-Path -LiteralPath $PythonPath -PathType Leaf)) {
    throw 'Python was not found. Supply -PythonPath or ROBOVAANI_PYTHON with the existing configured runtime.'
}
$PythonPath = (Resolve-Path -LiteralPath $PythonPath).Path
foreach ($relative in @('am\final.mdl','conf\model.conf')) {
    if (-not (Test-Path -LiteralPath (Join-Path $VoskModelDir $relative) -PathType Leaf)) {
        throw "The existing Vosk model is incomplete: $relative. Supply -VoskModelDir. Nothing is downloaded automatically."
    }
}
$hasSingleGraph = Test-Path -LiteralPath (Join-Path $VoskModelDir 'graph\HCLG.fst') -PathType Leaf
$hasSplitGraph = (Test-Path -LiteralPath (Join-Path $VoskModelDir 'graph\HCLr.fst') -PathType Leaf) -and (Test-Path -LiteralPath (Join-Path $VoskModelDir 'graph\Gr.fst') -PathType Leaf)
if (-not ($hasSingleGraph -or $hasSplitGraph)) { throw 'The Vosk graph files are missing. Supply the existing English model directory.' }
$env:ROBOVAANI_VOSK_MODEL_DIR = (Resolve-Path -LiteralPath $VoskModelDir).Path
$env:PYTHONDONTWRITEBYTECODE = '1'
$dependencyCheck = "import importlib.util,sys; required=('streamlit','vosk','matplotlib','rdkit','resvg_py'); missing=[name for name in required if importlib.util.find_spec(name) is None]; print('Python: '+sys.executable); print('Missing dependencies: '+(', '.join(missing) if missing else 'none')); sys.exit(bool(missing))"
& $PythonPath -B -c $dependencyCheck
if ($LASTEXITCODE -ne 0) { throw 'Required packages are unavailable in the selected runtime. This script does not install packages or models.' }
Write-Host "Repository: $repoRoot"
Write-Host "Vosk model: $env:ROBOVAANI_VOSK_MODEL_DIR"
Write-Host "Student application: http://127.0.0.1:$Port/"
Write-Host 'The existing Ollama, classifier and speech thresholds are preserved.'
if ($CheckOnly) { Write-Host 'Configuration check passed; no server started.'; return }
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,$Port)
try { $listener.Start() }
catch { throw "Port $Port is already in use. Open the existing page or choose -Port with a free port." }
finally { $listener.Stop() }
$streamlitArgs = @('-B','-m','streamlit','run',$application,'--server.address','127.0.0.1','--server.port',"$Port",'--server.fileWatcherType','none','--browser.gatherUsageStats','false')
Push-Location -LiteralPath $repoRoot
try {
    & $PythonPath @streamlitArgs
    if ($LASTEXITCODE -ne 0) { throw "Streamlit exited with code $LASTEXITCODE." }
}
finally { Pop-Location }
