# patch-906: sample Warhammer3's working set every 3 s; one line per sample (time, pid, WS MB, peak WS MB)
param([string]$Out, [string]$Stop)
while (-not (Test-Path $Stop)) {
  $p = Get-Process Warhammer3 -ErrorAction SilentlyContinue
  if ($p) { foreach ($q in $p) { "{0} {1} {2:N0} {3:N0}" -f (Get-Date -Format "HH:mm:ss"), $q.Id, ($q.WorkingSet64/1MB), ($q.PeakWorkingSet64/1MB) | Add-Content $Out } }
  Start-Sleep -Seconds 3
}
