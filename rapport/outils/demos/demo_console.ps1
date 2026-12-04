# Démonstration en console, filmée par OBS (rapport/outils/enregistrer_demos.py).
# Usage : powershell -File demo_console.ps1 -Demo tests|surete|campagne|alertes -Fin <fichier témoin>
param([string]$Demo, [string]$Fin)

$ErrorActionPreference = 'Continue'
$Host.UI.RawUI.WindowTitle = "CF-DDF - démonstration"
$racine = Resolve-Path (Join-Path $PSScriptRoot '..\..\..')
Set-Location $racine
$env:PATH = "$env:USERPROFILE\.platformio\packages\toolchain-gccmingw32\bin;$env:PATH"
$env:PLATFORMIO_DISABLE_COLOR = 'true'   # la console Windows classique n'interprète pas les codes ANSI
$env:NO_COLOR = '1'

function Titre([string]$t) {
  Write-Host ''
  Write-Host ('=' * 78) -ForegroundColor Green
  Write-Host "  $t" -ForegroundColor Green
  Write-Host ('=' * 78) -ForegroundColor Green
}
function Commande([string]$c) {
  Write-Host ''
  Write-Host "PS esp32-clim> $c" -ForegroundColor Yellow
  Start-Sleep -Seconds 2
}

if ($Demo -eq 'tests') {
  Titre 'Tests unitaires du coeur ddf_core sur PC (PlatformIO, env native)'
  Write-Host '  Le meme code que le firmware : grandeurs, diagnostic, surete, alertes, journal.'
  Commande 'Get-ChildItem firmware/lib/ddf_core/src/ddf   # coeur range par couche'
  Get-ChildItem firmware/lib/ddf_core/src/ddf -Directory | ForEach-Object {
    $m = (Get-ChildItem $_.FullName -Filter *.h | ForEach-Object BaseName) -join ', '
    Write-Host ('  {0,-12} {1}' -f ($_.Name + '/'), $m)
  }
  Write-Host ('  {0,-12} {1}' -f 'controleur', 'orchestration du cycle de 10 s')
  Start-Sleep -Seconds 6
  Commande 'pio test -e native'
  Set-Location firmware
  & "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe" test -e native
  Set-Location ..
}
elseif ($Demo -eq 'surete') {
  Titre 'Cas de test de surete (EPIC C) : coupure du compresseur'
  Write-Host '  Coupure UNIQUEMENT sur HP excessive, surintensite ou sous-tension severe confirmees ;'
  Write-Host '  anti-court-cycle >= 5 min, verrouillage apres 3 coupures/h, bypass ; F1-F10 ne coupent jamais.'
  Set-Location firmware
  Commande 'pio test -e native -f test_surete -v'
  & "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe" test -e native -f test_surete -v |
    Select-String -Pattern 'test_main.cpp:\d+:|test cases' | ForEach-Object { $_.Line -replace '^.*test_main.cpp:\d+: ', '  ' }
  Commande 'pio test -e native -f test_controleur -v   # aucun defaut F1-F10 ne commande le relais'
  & "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe" test -e native -f test_controleur -v |
    Select-String -Pattern 'test_main.cpp:\d+:|test cases' | ForEach-Object { $_.Line -replace '^.*test_main.cpp:\d+: ', '  ' }
  Commande 'pio test -e native -f test_source_capteurs -v   # capteur debranche (tension, pince, transmetteur) : invalide + F10, jamais de coupure'
  & "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe" test -e native -f test_source_capteurs -v |
    Select-String -Pattern 'tension|pince|transmetteur|test cases' | ForEach-Object { $_.Line -replace '^.*test_main.cpp:\d+: ', '  ' }
  Set-Location ..
}
elseif ($Demo -eq 'alertes') {
  Titre 'Alertes sans internet : SMS, appel, SMS ETAT (SIM800L simule, vrai firmware)'
  Write-Host '  Defaut F3 rejoue ; contacts factices ; un SMS ETAT recoit les mesures, un inconnu est ignore.'
  Commande 'python simulation/alertes/lancer_banc_alertes.py 3 600'
  python simulation/alertes/lancer_banc_alertes.py 3 600 | Where-Object { $_ -notmatch 'SIM800L : AT(E0|\+CMGF|\+CNMI)?$' } |
    ForEach-Object { Write-Host $_; Start-Sleep -Milliseconds 350 }
}
elseif ($Demo -eq 'campagne') {
  Titre 'Campagne de simulation : 11 scenarios x 20 graines + 7 jours sains'
  Write-Host '  Vrai controleur du firmware rejoue sur PC, reference apprise sur 24 h.'
  Commande 'python simulation/campagne/lancer_campagne.py 20'
  python simulation/campagne/lancer_campagne.py 20
  Commande 'Import-Csv simulation/resultats/resultats.csv -Delimiter ";" | Group-Object scenario, classe_confirmee'
  Import-Csv simulation/resultats/resultats.csv -Delimiter ';' |
    Group-Object scenario, classe_confirmee | Select-Object Count, Name | Format-Table -AutoSize
}
Write-Host ''
Write-Host '  Fin de la demonstration.' -ForegroundColor Green
Set-Content -Path $Fin -Value 'ok'   # témoin écrit avant la pause : OBS s'arrête console encore ouverte
Start-Sleep -Seconds 8
