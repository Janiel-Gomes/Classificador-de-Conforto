# Script de build para Windows - IA Embarcada e Modelos Compactos
# Uso: .\iniciar.ps1           (build incremental)
#      .\iniciar.ps1 -Limpar   (limpa e recompila do zero)

param(
    [switch]$Limpar
)

$IDF_PATH      = "C:\esp\v6.0.1\esp-idf"
$TOOLS_PATH    = "C:\Espressif"
$PYTHON_ENV    = "C:\Espressif\python_env\idf6.0_py3.13_env"
$IDF_PY        = "$PYTHON_ENV\Scripts\python.exe"
$IDF_SCRIPT    = "$IDF_PATH\tools\idf.py"

$env:IDF_PATH           = $IDF_PATH
$env:IDF_TOOLS_PATH     = $TOOLS_PATH
$env:IDF_PYTHON_ENV_PATH = $PYTHON_ENV
$env:ESP_IDF_VERSION    = "6.0"
$env:PYTHONIOENCODING   = "utf-8"
$env:PATH = "$PYTHON_ENV\Scripts;" +
            "$TOOLS_PATH\tools\xtensa-esp-elf\esp-15.2.0_20251204\xtensa-esp-elf\bin;" +
            "$TOOLS_PATH\tools\cmake\4.0.3\bin;" +
            "$TOOLS_PATH\tools\ninja\1.12.1;" +
            "$TOOLS_PATH\tools\idf-exe\1.0.3;" +
            "$IDF_PATH\tools;" +
            $env:PATH

Set-Location $PSScriptRoot

if ($Limpar -and (Test-Path "build")) {
    Write-Host "==> Limpando build antigo..." -ForegroundColor Cyan
    & $IDF_PY $IDF_SCRIPT fullclean
}

Write-Host "==> Compilando..." -ForegroundColor Cyan
& $IDF_PY $IDF_SCRIPT build
if ($LASTEXITCODE -eq 0) {
    Write-Host "`nBuild concluido. Execute 'Wokwi: Start Simulator' no VS Code." -ForegroundColor Green
} else {
    Write-Host "`nErro no build." -ForegroundColor Red
    exit 1
}