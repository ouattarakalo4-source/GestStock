# Interroge les vingt personnes fictives de graine-geststock-v2.md, une requête par personne.
#   powershell -ExecutionPolicy Bypass -File docs\etudes\mirofish\entretiens.ps1
# Lit la clé dans le .env de MiroFish (jamais affichée ni copiée). Relançable : reprend où il s'est arrêté.
param(
    [string]$EnvFile = "$env:USERPROFILE\Documents\MiroFish-main\.env",
    [string[]]$Modeles = @('gemini-3.5-flash-lite', 'gemini-3.6-flash', 'gemini-3.8-flash'),
    [int]$Pause = 8
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Net.Http
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
$utf8 = New-Object Text.UTF8Encoding($false)

$c = @{}
[IO.File]::ReadAllLines($EnvFile) | Where-Object { $_ -match '^\s*(LLM_API_KEY|LLM_BASE_URL)\s*=' } | ForEach-Object { $k, $v = $_ -split '=', 2; $c[$k.Trim()] = $v.Trim() }
if (-not $c.LLM_API_KEY -or -not $c.LLM_BASE_URL) { Write-Host "LLM_API_KEY ou LLM_BASE_URL absent de $EnvFile"; exit 1 }

# Personnes et description de l'appli, lues dans le document de départ
$doc = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'graine-geststock-v2.md'), $utf8) -replace "`r", ''
$appli = [regex]::Match($doc, "(?s)## L'appli\n(.+?)\n## ").Groups[1].Value.Trim()
$personnes = foreach ($bloc in ($doc -split '\n## ' | Select-Object -Skip 2)) {
    $type = if ($bloc -match '^Les patrons') { 'patron' } elseif ($bloc -match '^Les vendeurs') { 'vendeur' } else { 'entourage' }
    foreach ($m in [regex]::Matches($bloc, '(?s)- \*\*(.+?)\*\*, (.+?)(?=\n- \*\*|$)')) {
        [pscustomobject]@{ Nom = $m.Groups[1].Value; Type = $type; Texte = ($m.Groups[2].Value -replace '\s+', ' ').Trim() }
    }
}
if (@($personnes).Count -ne 20) { Write-Host "20 personnes attendues, $(@($personnes).Count) trouvées"; exit 1 }

# Un seul prix par groupe (sondage-v2.md)
$prix = @{}
'Aya Kouassi', "Clarisse N'Guessan", 'Serge Yao', 'Drissa Bamba' | ForEach-Object { $prix[$_] = '2 000' }
'Moussa Traoré', 'Mariam Coulibaly', 'Rosine Gnahoré', 'Adjoua Koffi' | ForEach-Object { $prix[$_] = '5 000' }
'Ibrahim Ouédraogo', 'Lassina Koné', 'Kouamé Brou', 'Fatou Diabaté' | ForEach-Object { $prix[$_] = '10 000' }

function Questions($p) {
    $q = [ordered]@{
        reaction = "Quelle est ta première réaction à cette appli ?"
        decision = "L'essaierais-tu : oui, non ou peut-être ? Pourquoi ?"
        frein    = "Qu'est-ce qui t'empêcherait de l'utiliser demain matin ? Une seule chose, la plus importante."
        cahier   = "Qu'est-ce que le cahier fait mieux qu'elle ?"
    }
    if ($p.Type -eq 'patron') {
        $q.vendeurs = "Chaque vente et annulation porte un nom. Comment l'annoncerais-tu à ceux qui vendent pour toi ? Si tu travailles seul, dis-le."
        $q.prix = "La formule payante coûte $($prix[$p.Nom]) FCFA par mois. La prendrais-tu le mois prochain : oui, non ou peut-être ? Une seule raison."
        $q.paiement = "Comment voudrais-tu payer un abonnement mensuel ?"
        $q.export = "As-tu déjà eu besoin d'envoyer tes chiffres à quelqu'un ? À qui ?"
    }
    if ($p.Type -eq 'vendeur') {
        $q.trace = "Chaque vente et annulation porte ton nom. Qu'est-ce que ça change pour toi, en bien et en mal ?"
        $q.phrases = "Quelle phrase de ton patron te ferait l'accepter, et laquelle te braquerait ?"
    }
    $q
}

$client = New-Object Net.Http.HttpClient
$client.Timeout = [TimeSpan]::FromSeconds(120)
$client.DefaultRequestHeaders.Authorization = New-Object Net.Http.Headers.AuthenticationHeaderValue('Bearer', $c.LLM_API_KEY)

function Demander($modele, $texte) {
    $corps = @{ model = $modele; messages = @(@{ role = 'user'; content = $texte }); response_format = @{ type = 'json_object' } } | ConvertTo-Json -Depth 6
    $contenu = New-Object Net.Http.StringContent($corps, $utf8, 'application/json')
    try {
        $r = $client.PostAsync("$($c.LLM_BASE_URL.TrimEnd('/'))/chat/completions", $contenu).GetAwaiter().GetResult()
        @{ Code = [int]$r.StatusCode; Texte = $utf8.GetString($r.Content.ReadAsByteArrayAsync().GetAwaiter().GetResult()) }
    } catch { @{ Code = 0; Texte = $_.Exception.Message } }
}

# Lit les réponses même si le JSON est entouré de texte, coupé ou contient des retours à la ligne
function Lire([string]$brut, [string[]]$cles) {
    $rep = [ordered]@{}
    $j = $null
    $m = [regex]::Match($brut, '(?s)\{.*\}')
    if ($m.Success) { try { $j = ($m.Value -replace '[\x00-\x1F]', ' ') | ConvertFrom-Json } catch { $j = $null } }
    foreach ($cle in $cles) {
        $v = if ($j) { $j.$cle }
        if (-not $v) {
            $t = [regex]::Match($brut, '(?is)"' + $cle + '"\s*:\s*"((?:[^"\\]|\\.)*)"')
            if ($t.Success) { $v = $t.Groups[1].Value -replace '\\n', ' ' -replace '\\(.)', '$1' }
        }
        $rep[$cle] = if ($v) { ("$v" -replace '\s+', ' ').Trim() } else { '' }
    }
    $rep
}

$dossier = Join-Path $PSScriptRoot 'resultats'
New-Item -ItemType Directory -Force $dossier | Out-Null
$etat = Join-Path $dossier 'entretiens-v2.jsonl'
$faits = @()
if (Test-Path $etat) { $faits = @([IO.File]::ReadAllLines($etat, $utf8) | Where-Object { $_ } | ForEach-Object { $_ | ConvertFrom-Json }) }
$file = New-Object Collections.Generic.List[string]; $Modeles | ForEach-Object { $file.Add($_) }
Write-Host "$($faits.Count) entretien(s) déjà fait(s) sur 20."

foreach ($p in $personnes) {
    if ($faits.nom -contains $p.Nom) { continue }
    $q = Questions $p
    $liste = ($q.Keys | ForEach-Object { "- $_ : $($q[$_])" }) -join "`n"
    $texte = @"
Tu joues une personne inventée : $($p.Nom), $($p.Texte)
Elle vit en Côte d'Ivoire. Elle vient d'entendre parler de l'appli ci-dessous et n'a rien à y gagner.

$appli

Réponds à sa place, à la première personne, en français courant, une à trois phrases par question, à partir de sa situation. Elle a le droit de refuser, d'être indifférente ou de ne pas savoir. Ne fais pas de publicité, n'invente aucune fonction de l'appli.

$liste

Réponds uniquement par un objet JSON dont les clés sont exactement : $($q.Keys -join ', '). Chaque valeur est un texte.
"@
    $ok = $false; $essais = 0
    while (-not $ok -and $file.Count -gt 0) {
        $modele = $file[0]
        $r = Demander $modele $texte
        if ($r.Code -eq 200) {
            try {
                $brut = "$(($r.Texte | ConvertFrom-Json).choices[0].message.content)"
                $rep = Lire $brut @($q.Keys)
                $trouvees = @($q.Keys | Where-Object { $rep[$_] }).Count
                if ($trouvees * 2 -lt $q.Count) { throw "$trouvees réponse(s) reconnue(s) sur $($q.Count)" }
                # Une question sautée ne vaut pas une requête de plus : on la note comme telle
                $q.Keys | ForEach-Object { if (-not $rep[$_]) { $rep[$_] = '(pas de réponse)' } }
                $fait = [pscustomobject]@{ nom = $p.Nom; type = $p.Type; prix_montre = $prix[$p.Nom]; modele = $modele; reponses = [pscustomobject]$rep }
                [IO.File]::AppendAllText($etat, (($fait | ConvertTo-Json -Depth 5 -Compress) + "`n"), $utf8)
                $faits += $fait; $ok = $true
                Write-Host "`n=== $($p.Nom) ($($p.Type)) [$($faits.Count)/20]" -ForegroundColor Green
                $rep.Keys | ForEach-Object { Write-Host "  $_ : $($rep[$_])" }
            } catch {
                $essais++
                Write-Host "  réponse illisible de $modele : $($_.Exception.Message)" -ForegroundColor Yellow
                [IO.File]::WriteAllText((Join-Path ([IO.Path]::GetTempPath()) 'entretien-illisible.txt'), "$($_ | Out-String)`n$($r.Texte)", $utf8)
            }
        } elseif ($r.Code -in 401, 403) { Write-Host "Clé refusée ($($r.Code)) : vérifiez $EnvFile" -ForegroundColor Red; exit 1 }
        elseif ($r.Code -eq 404 -or ($r.Code -eq 429 -and $r.Texte -match 'per day|PerDay')) {
            Write-Host "  $modele : $(if ($r.Code -eq 404) { 'introuvable' } else { 'quota du jour épuisé' }), modèle suivant" -ForegroundColor Yellow
            $file.RemoveAt(0); $essais = 0; continue
        } elseif ($r.Code -eq 400) { Write-Host "  $modele refuse la requête : $($r.Texte.Substring(0, [Math]::Min(200, $r.Texte.Length)))" -ForegroundColor Red; $file.RemoveAt(0); $essais = 0; continue }
        else { $essais++; Write-Host "  $modele : erreur $($r.Code), nouvel essai" -ForegroundColor Yellow; Start-Sleep -Seconds ($Pause * 3) }
        if (-not $ok -and $essais -ge 3) { Write-Host "  $modele abandonné après 3 essais" -ForegroundColor Yellow; $file.RemoveAt(0); $essais = 0 }
        Start-Sleep -Seconds $Pause
    }
    if (-not $ok) { break }
}

# Version lisible
$t = New-Object Text.StringBuilder
[void]$t.AppendLine("# Entretiens simulés, version 2`n`n$($faits.Count) personnes sur 20. Personnes inventées, réponses écrites par une IA : des raisons à vérifier sur le terrain, pas des chiffres.`n")
foreach ($f in $faits) {
    [void]$t.AppendLine("## $($f.nom) ($($f.type)$(if ($f.prix_montre) { ", prix montré : $($f.prix_montre) FCFA" }))`n`nModèle : $($f.modele)`n")
    foreach ($x in $f.reponses.PSObject.Properties) { [void]$t.AppendLine("- **$($x.Name)** : $($x.Value)") }
    [void]$t.AppendLine('')
}
[IO.File]::WriteAllText((Join-Path $dossier 'entretiens-v2.md'), $t.ToString(), $utf8)
if ($faits.Count -eq 20) { Write-Host "`nTerminé : 20 entretiens dans $dossier\entretiens-v2.md" -ForegroundColor Green }
else { Write-Host "`n$($faits.Count)/20 faits. Quotas ou serveurs indisponibles : relancez la même commande plus tard, il reprendra ici." -ForegroundColor Yellow }
