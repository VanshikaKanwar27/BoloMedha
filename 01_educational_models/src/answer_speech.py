"""Local answer synthesis for the browser's native audio player."""
from dataclasses import dataclass
import base64
import json
import os
import re
import shutil
import subprocess


@dataclass(frozen=True)
class SpeechResult:
    audio: bytes
    language: str


class SpeechUnavailable(RuntimeError):
    pass


def answer_text(answer):
    from ui_design.answer_view import learning_view
    view = learning_view(answer)
    concept = view.get("concept", "")
    if concept == "RoboVaani supports educational questions in five subjects.":
        from branding import NAME
        concept = NAME + " supports educational questions in five subjects."
    return "\n\n".join(str(x) for x in
        [concept, *view.get("steps", []), view.get("final_answer", "")]
        if isinstance(x, str) and x.strip())


def plain_text(text):
    # Remove presentation markers without evaluating or rewriting formulas.
    text = re.sub(r"(?m)^\s*(?:#{1,6}\s+|[-*]\s+|\d+\.\s+)", "", text)
    text = re.sub(r"\*\*|__|\`|\$\$?|\\\(|\\\)|\\\[|\\\]", "", text)
    return text.strip()


def synthesize(text, language="en"):
    if language not in ("en", "hi"):
        raise SpeechUnavailable("No matching local voice is configured for this language.")
    text = plain_text(text)
    if not text or len(text) > 24000:
        raise SpeechUnavailable("The displayed answer is empty or exceeds the speech limit.")
    if os.name == "nt":
        executable = shutil.which("powershell.exe")
        if not executable:
            raise SpeechUnavailable("Windows speech synthesis is unavailable.")
        # Text is passed as data on stdin. The command itself is fixed.
        script = r"""
[Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.Speech
$inputData = [Console]::In.ReadToEnd() | ConvertFrom-Json
$synth = [System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
    $voice = $synth.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $inputData.language
    } | Select-Object -First 1
    if (-not $voice) { throw 'No matching installed voice' }
    $synth.SelectVoice($voice.VoiceInfo.Name)
    $stream = [IO.MemoryStream]::new()
    $synth.SetOutputToWaveStream($stream)
    $synth.Speak([string]$inputData.text)
    $synth.SetOutputToNull()
    [Console]::Write([Convert]::ToBase64String($stream.ToArray()))
} finally { $synth.Dispose() }
"""
        try:
            proc = subprocess.run([executable, "-NoProfile", "-NonInteractive", "-Command", script],
                input=json.dumps({"text": text, "language": language}, ensure_ascii=True).encode("ascii"),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=True)
            audio = base64.b64decode(proc.stdout.strip(), validate=True)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise SpeechUnavailable("A matching installed Windows voice could not synthesize this answer.") from exc
    else:
        executable = shutil.which("espeak-ng")
        if not executable:
            raise SpeechUnavailable("Install a local speech engine with a matching voice to enable playback.")
        try:
            proc = subprocess.run([executable, "--stdout", "-v", language, "--stdin"],
                input=text.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=120, check=True)
            audio = proc.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise SpeechUnavailable("Local speech synthesis failed.") from exc
    if len(audio) < 44 or audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
        raise SpeechUnavailable("The speech engine did not return a valid WAV recording.")
    return SpeechResult(audio, language)
