# Lance MiroFish avec l'offre gratuite de Gemini, en une commande :
#   powershell -ExecutionPolicy Bypass -File docs\etudes\mirofish\lancer-gratuit.ps1
# Règle le .env de MiroFish, ouvre le relais, fait UN vrai appel de test, puis démarre MiroFish.
# La clé reste dans le .env : elle n'est ni affichée ni copiée ailleurs. Relançable.
param(
    [string]$Dossier = "$env:USERPROFILE\Documents\MiroFish-main",
    [int]$Port = 8790
)
$ErrorActionPreference = 'Stop'
$utf8 = New-Object Text.UTF8Encoding($false)
$relais = "http://127.0.0.1:$Port"

function Stopper($texte) { Write-Host $texte -ForegroundColor Red; exit 1 }
function Occupe($p) {
    $t = New-Object Net.Sockets.TcpClient
    try { $t.Connect('127.0.0.1', $p); $true } catch { $false } finally { $t.Close() }
}
function EtatRelais { try { Invoke-RestMethod "$relais/" -TimeoutSec 3 } catch { $null } }

# 1. Vérifications
$env_ = Join-Path $Dossier '.env'
$python = Join-Path $Dossier 'backend\.venv\Scripts\python.exe'
$moteur = Join-Path $Dossier 'backend\scripts\run_parallel_simulation.py'
if (-not (Test-Path $env_)) { Stopper "Fichier introuvable : $env_. Ajoutez -Dossier avec le bon chemin." }
if (-not (Test-Path $python)) { Stopper "Moteur Python absent. Dans $Dossier, lancez : npm run setup:backend" }
if (Occupe 5001) { Stopper "MiroFish tourne déjà. Faites Ctrl+C dans sa fenêtre, puis relancez cette commande." }

$texte = [IO.File]::ReadAllText($env_, $utf8)
function Valeur($nom) { [regex]::Match($texte, "(?m)^[ \t]*$nom[ \t]*=[ \t]*([^\r\n]*)").Groups[1].Value.Trim().Trim('"', "'") }
$cle = Valeur 'LLM_API_KEY'
if (-not $cle -or $cle -eq 'your_api_key_here') { Stopper "LLM_API_KEY est vide dans $env_ : mettez-y votre clé Gemini." }
$zep = Valeur 'ZEP_API_KEY'
if (-not $zep -or $zep -eq 'your_zep_api_key_here') { Stopper "ZEP_API_KEY est vide dans $env_." }

# 2. Réglage du .env (une copie de l'original est gardée à côté)
$nouveau = $texte
foreach ($paire in @(@('LLM_BASE_URL', $relais), @('LLM_MODEL_NAME', 'gemini-3.5-flash-lite'))) {
    $motif = "(?m)^[ \t]*$($paire[0])[ \t]*=[^\r\n]*"
    if ([regex]::IsMatch($nouveau, $motif)) { $nouveau = [regex]::Replace($nouveau, $motif, "$($paire[0])=$($paire[1])") }
    else { $nouveau = $nouveau.TrimEnd() + "`r`n$($paire[0])=$($paire[1])`r`n" }
}
$nouveau = [regex]::Replace($nouveau, '(?m)^[ \t]*(LLM_BOOST_)', '# $1')
if ($nouveau -ne $texte) {
    if (-not (Test-Path "$env_.avant-relais")) { [IO.File]::WriteAllText("$env_.avant-relais", $texte, $utf8) }
    [IO.File]::WriteAllText($env_, $nouveau, $utf8)
}
Write-Host "1/4  Réglages prêts" -ForegroundColor Green

# Deux agents à la fois : au-delà, ils attendraient leur tour trop longtemps
$code = [IO.File]::ReadAllText($moteur, $utf8)
$code2 = [regex]::Replace($code, 'semaphore=\d+', 'semaphore=2')
if ($code2 -ne $code) { [IO.File]::WriteAllText($moteur, $code2, $utf8) }

# 3. Relais, dans sa propre fenêtre
if (-not (EtatRelais)) {
    if (Occupe $Port) { Stopper "Le port $Port est pris par un autre programme. Relancez avec -Port 8791" }
    $env:RELAIS_PORT = "$Port"
    Start-Process $python -ArgumentList "`"$(Join-Path $PSScriptRoot 'relais-gemini.py')`""
    $essais = 0
    while (-not (EtatRelais)) { $essais++; if ($essais -gt 15) { Stopper "Le relais n'a pas démarré." }; Start-Sleep 1 }
}
Write-Host "2/4  Relais ouvert (laissez sa fenêtre ouverte)" -ForegroundColor Green

# 4. Un vrai appel, pour ne pas découvrir le problème au milieu de la simulation
Write-Host "3/4  Test de la clé..."
$corps = @{ model = 'x'; messages = @(@{ role = 'user'; content = 'Réponds seulement : ok' }) } | ConvertTo-Json -Depth 5
try {
    $r = Invoke-RestMethod "$relais/chat/completions" -Method Post -Body ($utf8.GetBytes($corps)) -ContentType 'application/json' `
        -Headers @{ Authorization = "Bearer $cle" } -TimeoutSec 200
} catch {
    $statut = 0
    if ($_.Exception.Response) { $statut = [int]$_.Exception.Response.StatusCode }
    switch ($statut) {
        { $_ -in 400, 401, 403 } { Stopper "Google refuse la clé (erreur $statut). Vérifiez LLM_API_KEY dans $env_." }
        404 { Stopper "Google ne trouve pas le modèle (erreur 404)." }
        429 { Stopper "Quota gratuit épuisé. Il revient à zéro à minuit, heure du Pacifique (8 h à Abidjan en hiver). Fermez la fenêtre du relais avant de réessayer." }
        default { Stopper "Pas de réponse de Google (erreur $statut). Regardez la fenêtre du relais et votre connexion." }
    }
}
Write-Host "     Gemini répond : $($r.model)" -ForegroundColor Green

# 5. MiroFish
$vite = [IO.File]::ReadAllText((Join-Path $Dossier 'frontend\vite.config.js'))
$portVite = [regex]::Match($vite, 'port:\s*(\d+)').Groups[1].Value
Write-Host "4/4  MiroFish démarre : http://localhost:$portVite  (Ctrl+C pour arrêter)" -ForegroundColor Green
Set-Location $Dossier
npm run dev
