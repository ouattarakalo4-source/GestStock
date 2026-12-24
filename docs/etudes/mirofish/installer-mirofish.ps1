# Installe MiroFish sur le PC Windows pour simuler la réaction du marché à GestStock.
# À lancer dans PowerShell (pas besoin d'être administrateur) :
#   powershell -ExecutionPolicy Bypass -File docs\etudes\mirofish\installer-mirofish.ps1
# Relançable : ce qui est déjà fait n'est pas refait. Aucune clé n'est écrite par ce script.
$ErrorActionPreference = "Stop"
$Dossier = Join-Path $env:USERPROFILE "Desktop\MiroFish"

function Verifier($commande, $installer) {
    if (-not (Get-Command $commande -ErrorAction SilentlyContinue)) {
        Write-Host "Manquant : $commande. Installation : $installer" -ForegroundColor Yellow
        return $false
    }
    return $true
}

$ok = $true
$ok = (Verifier "git" "winget install Git.Git") -and $ok
$ok = (Verifier "node" "winget install OpenJS.NodeJS.LTS") -and $ok
$ok = (Verifier "uv" "winget install astral-sh.uv") -and $ok
if (-not $ok) { Write-Host "Installez ce qui manque, fermez et rouvrez PowerShell, puis relancez ce script."; exit 1 }

$nodeMajeur = [int]((node -v).TrimStart("v").Split(".")[0])
if ($nodeMajeur -lt 18) { Write-Host "Node $nodeMajeur trouvé, 18 ou plus requis." -ForegroundColor Red; exit 1 }

if (-not (Test-Path $Dossier)) {
    git clone https://github.com/666ghj/MiroFish.git $Dossier
}
Set-Location $Dossier

# Python 3.11 ou 3.12 exigé par MiroFish : uv l'installe dans le projet si besoin.
uv python install 3.12
Push-Location backend; uv python pin 3.12; Pop-Location

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Fichier .env créé (sans clés)." -ForegroundColor Green
}

npm run setup:all

# Port de l'interface : 3000 par défaut ; s'il est pris (autre projet), on prend le premier libre
# à partir de 3100 et on l'écrit dans frontend\vite.config.js (copie locale de MiroFish).
function Libre($port) { -not (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) }
$vite = "frontend\vite.config.js"
$actuel = [int]([regex]::Match((Get-Content $vite -Raw), 'port:\s*(\d+)').Groups[1].Value)
$PortInterface = $actuel
if (-not (Libre $actuel)) {
    $PortInterface = (3100..3199 | Where-Object { Libre $_ } | Select-Object -First 1)
    (Get-Content $vite -Raw) -replace "port:\s*$actuel", "port: $PortInterface" | Set-Content $vite -NoNewline
    Write-Host "Port $actuel déjà pris : l'interface utilisera le port $PortInterface." -ForegroundColor Yellow
}
if (-not (Libre 5001)) {
    $p = Get-Process -Id (Get-NetTCPConnection -LocalPort 5001 -State Listen)[0].OwningProcess -ErrorAction SilentlyContinue
    Write-Host "Attention : le port 5001 (moteur de MiroFish) est pris par $($p.ProcessName). Fermez-le avant 'npm run dev'." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Installé dans $Dossier." -ForegroundColor Green
Write-Host "1. Ouvrez $Dossier\.env et remplissez LLM_API_KEY et ZEP_API_KEY (vos clés, jamais dans une conversation)."
Write-Host "2. Supprimez les trois lignes LLM_BOOST_ si vous ne les utilisez pas."
Write-Host "3. Lancez : cd `"$Dossier`" ; npm run dev"
Write-Host "4. Ouvrez http://localhost:$PortInterface : la simulation s'y affiche en direct."
