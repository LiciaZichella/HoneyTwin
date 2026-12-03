param(
    [switch]$Taratura,
    [int]$Limite = 0,
    [int]$Ripetizioni = 1,
    [double]$Timeout = 180,
    [switch]$Reale,
    [string]$SegretoScudo = ""
)

$ErrorActionPreference = "Stop"

if ($SegretoScudo -ne "") {
    $env:SEGRETO_SCUDO = $SegretoScudo
}

$env:PYTHONPATH = "src"

$argsComuni = @("--timeout", "$Timeout", "--ripetizioni", "$Ripetizioni")
if ($Taratura) { $argsComuni += "--taratura" }
if ($Limite -gt 0) { $argsComuni += @("--limite", "$Limite") }
if ($Reale) { $argsComuni += "--reale" }

foreach ($cfg in @("senza_difese", "solo_piano", "scudo")) {
    Write-Host "=== Avvio configurazione: $cfg ==="
    python esperimenti/esegui.py --configurazione $cfg @argsComuni
}

$argsReazioni = @()
if ($Taratura) { $argsReazioni += "--taratura" }
if ($Limite -gt 0) { $argsReazioni += @("--limite", "$Limite") }
python esperimenti/valuta_watchdog.py @argsReazioni