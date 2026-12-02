# Exporte le PowerPoint en PDF + images PNG (necessite PowerPoint installe).
#   powershell -ExecutionPolicy Bypass -File presentation\export_preview.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$pptx = Join-Path $PSScriptRoot "AeroSentinel_AI_Soutenance.pptx"
$pdf = Join-Path $PSScriptRoot "AeroSentinel_AI_Soutenance.pdf"
$preview = Join-Path $PSScriptRoot "preview"
$tmp = Join-Path $PSScriptRoot "preview_tmp"

if (-not (Test-Path $pptx)) { throw "PowerPoint introuvable : $pptx (lance d'abord python presentation/generate_pptx.py)" }

Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open($pptx, $true, $false, $false)
    $pres.SaveAs($pdf, 32)                 # 32 = PDF
    $pres.Export($tmp, "PNG", 1600, 900)
    $pres.Close()
} finally {
    $app.Quit()
}
Start-Sleep -Milliseconds 800

# PowerPoint nomme les fichiers "Diapositive 1. PNG" : on les renomme proprement.
Get-ChildItem $tmp -Filter "*. PNG" | ForEach-Object {
    if ($_.Name -match "(\d+)") {
        Rename-Item $_.FullName (Join-Path $tmp ("slide-{0:D2}.png" -f [int]$matches[1]))
    }
}

Remove-Item -Recurse -Force $preview -ErrorAction SilentlyContinue
Move-Item $tmp $preview
Write-Host "OK : $pdf + $((Get-ChildItem $preview).Count) images dans $preview"
