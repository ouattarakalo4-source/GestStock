# Copie les résultats de la dernière simulation MiroFish dans resultats\<date>-<simulation>\
#   powershell -ExecutionPolicy Bypass -File docs\etudes\mirofish\recuperer-resultats.ps1
# Ne supprime rien, ne copie aucune clé, n'envoie rien sur GitHub.
param([string]$MiroFish = "$env:USERPROFILE\Documents\MiroFish-main")
$ErrorActionPreference = "Stop"
$uploads = Join-Path $MiroFish "backend\uploads"
# La plus récente = celle dont le journal d'actions a été écrit en dernier
$journal = Get-ChildItem "$uploads\simulations" -Recurse -Filter actions.jsonl -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
$sim = if ($journal) { $journal.Directory.Parent }
if (-not $sim) { Write-Host "Aucune simulation dans $uploads"; exit 1 }
$dest = Join-Path $PSScriptRoot "resultats\$(Get-Date -Format yyyy-MM-dd)-$($sim.Name)"
New-Item -ItemType Directory -Force $dest | Out-Null

foreach ($p in 'twitter', 'reddit') {
    $actions = "$($sim.FullName)\$p\actions.jsonl"
    if (Test-Path $actions) { Copy-Item $actions "$dest\$p-actions.jsonl" }
    # Base de la plateforme : contient les réponses aux sondages de l'étape 5
    $base = "$($sim.FullName)\${p}_simulation.db"
    if (Test-Path $base) { Copy-Item $base $dest }
}
$config = "$($sim.FullName)\simulation_config.json"
if (Test-Path $config) { Copy-Item $config $dest }

# Le rapport de CETTE simulation, pas simplement le plus récent
$trouve = $false
foreach ($r in (Get-ChildItem "$uploads\reports" -Directory -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending)) {
    $meta = "$($r.FullName)\meta.json"
    if ((Test-Path $meta) -and (Select-String -Path $meta -Pattern $sim.Name -SimpleMatch -Quiet)) {
        if (Test-Path "$($r.FullName)\full_report.md") { Copy-Item "$($r.FullName)\full_report.md" "$dest\rapport.md"; $trouve = $true; break }
    }
}
if (-not $trouve) { Write-Host "Pas de rapport terminé pour cette simulation (Generate Report, étape 3)." -ForegroundColor Yellow }
Write-Host "Copié dans $dest" -ForegroundColor Green
Get-ChildItem $dest | Select-Object Name, @{n = 'Ko'; e = { [int]($_.Length / 1KB) } }
