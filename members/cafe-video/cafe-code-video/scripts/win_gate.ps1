# Run the bundled verification gates on Windows.
# The .sh gates are POSIX sh; they run under Git Bash. Their python is picked automatically
# (python3 if present, else python), and you can force one with -Python.
#
#   powershell -File scripts\win_gate.ps1 -Video out\final.mp4 -W 1920 -H 1080 -Fps 30 -MinDur 10 -MaxDur 15
#   powershell -File scripts\win_gate.ps1 -Video out\final.mp4 -Audio 1 -Events build\events.json
#
# Exits non-zero if any gate fails, so it can be used as a build step.

param(
  [Parameter(Mandatory = $true)][string]$Video,
  [int]$W = 1920, [int]$H = 1080, [double]$Fps = 30,
  [double]$MinDur = 0, [double]$MaxDur = 60,
  [string]$Audio = "any",           # any | 0 | 1
  [string]$Lufs = "-14",
  [string]$Events = "",             # build/events.json -> also run sync_check
  [string]$Python = "",             # force an interpreter, e.g. python
  [double]$Thr = 0, [double]$Window = 0
)

$ErrorActionPreference = "Stop"
$SkillDir = Split-Path -Parent (Split-Path -Parent $PSCommandPath)
$Bash = @("C:\Program Files\Git\bin\bash.exe", "C:\Program Files (x86)\Git\bin\bash.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Bash) { Write-Error "Git Bash not found. Install Git for Windows, or run the gates inside WSL." }

# --- interpreter self-check: `python` and `python3` are both Python 3; a Microsoft Store `python3`
# stub exists on PATH, exits 0 and prints nothing, so probe for real output instead of Get-Command.
if (-not $Python) {
  foreach ($c in @("python3", "python")) {
    if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { continue }
    $major = & $c -c 'import sys;print(sys.version_info[0])' 2>$null
    if ("$major".Trim() -eq "3") { $Python = $c; break }
  }
}
if (-not $Python) { Write-Error "No working Python 3 found. Install Python 3, or pass -Python <path>." }
$ver = & $Python -c "import sys; print('%d.%d.%d' % sys.version_info[:3])"
if (-not $ver) { Write-Error "'$Python' produced no output; it may be a Microsoft Store stub. Pass -Python <full path>." }
Write-Host "python  $Python ($ver)" -ForegroundColor DarkGray
$deps = & $Python -c "import PIL, numpy; print('ok')" 2>&1
if ($deps -notmatch 'ok') { Write-Warning "PIL/numpy missing for '$Python': $deps" }

# Hand the resolved absolute path to the .sh gates so they skip their own probing.
$env:PYTHON = (Get-Command $Python).Source
$proj = (Get-Location).Path
$v = (Resolve-Path $Video).Path

function Invoke-Gate([string]$label, [string]$cmd) {
  Write-Host "`n== $label ==" -ForegroundColor Cyan
  & $Bash -c "cd '$($proj -replace '\\','/')' && $cmd" | Out-Host
  $code = $LASTEXITCODE
  if ($code -ne 0) { Write-Host "FAILED ($label) exit=$code" -ForegroundColor Red }
  return $code
}

$fails = 0
$fails += Invoke-Gate "check_video" "sh '$($SkillDir -replace '\\','/')/scripts/check_video.sh' '$($v -replace '\\','/')' $W $H $Fps $MinDur $MaxDur $Audio"
if ($Audio -ne "0") {
  $fails += Invoke-Gate "audio_check" "sh '$($SkillDir -replace '\\','/')/scripts/audio_check.sh' '$($v -replace '\\','/')' $Lufs"
}
if ($Events) {
  $extra = ""
  if ($Thr -gt 0) { $extra += " --thr $Thr" }
  if ($Window -gt 0) { $extra += " --window $Window" }
  $fails += Invoke-Gate "sync_check" "$Python '$($SkillDir -replace '\\','/')/scripts/sync_check.py' '$($v -replace '\\','/')' '$($Events -replace '\\','/')'$extra"
}

Write-Host ""
if ($fails -eq 0) { Write-Host "ALL GATES PASSED" -ForegroundColor Green; exit 0 }
Write-Host "$fails gate(s) failed" -ForegroundColor Red; exit 1
