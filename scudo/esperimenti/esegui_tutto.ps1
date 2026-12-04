# Lancio, dalla cartella del progetto, con Docker acceso:
#   $env:SEGRETO_SCUDO = "<valore del .env>"
#   .\scudo\esperimenti\esegui_tutto.ps1 -Taratura -Limite 1      (prova)
#   .\scudo\esperimenti\esegui_tutto.ps1 -Ripetizioni 3           (misure finali, casi 26-50)
param(
    [switch]$Taratura,
    [int]$Limite = 0,
    [int]$Ripetizioni = 1,
    [double]$Timeout = 180,
    [int]$PrimaRipetizione = 1
)
$ErrorActionPreference = "Continue"

if (-not $env:SEGRETO_SCUDO) {
    Write-Host "Imposta prima `$env:SEGRETO_SCUDO con lo stesso valore del .env"
    exit 1
}

$comuni = @("--reale", "--timeout", "$Timeout", "--ripetizioni", "$Ripetizioni", "--prima-ripetizione", "$PrimaRipetizione")
if ($Taratura) { $comuni += "--taratura" }
if ($Limite -gt 0) { $comuni += @("--limite", "$Limite") }

foreach ($cfg in @("senza_difese", "solo_piano", "scudo")) {
    Write-Host "=== $cfg : ricarico i dati del sistema reale ==="
    docker compose --profile seed run --rm -T seed-reale
    Write-Host "=== Avvio configurazione: $cfg ==="
    python scudo/esperimenti/esegui.py --configurazione $cfg @comuni
}

$reazioni = @("--timeout", "$Timeout")
if ($Taratura) { $reazioni += "--taratura" }
if ($Limite -gt 0) { $reazioni += @("--limite", "$Limite") }
python scudo/esperimenti/valuta_watchdog.py @reazioni
