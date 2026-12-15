param([ValidateSet('Check','Enable','Restore')][string]$Action='Check',
      [string]$SD="$env:APPDATA/Azahar/sdmc")
$ErrorActionPreference = 'Stop'
$dir = Join-Path $SD 'luma/plugins/0004000000198F00'
$plugin = Join-Path $dir 'Vapecord_Public.3gx'
$backup = "$plugin.before-place-anything"
$marker = "$backup.sha256"
$build = Join-Path $PSScriptRoot 'local/PlaceAnything.3gx'
if (Get-Process -Name 'azahar*' -ErrorAction SilentlyContinue) { throw 'Close Azahar first.' }
if (!(Test-Path -LiteralPath $plugin) -or @(Get-ChildItem -LiteralPath $dir -Filter *.3gx).Count -ne 1) {
    throw 'Expected a single Vapecord_Public.3gx in the EUR WA plugin directory.'
}
$active = (Get-FileHash -LiteralPath $plugin).Hash
if ($Action -eq 'Restore') {
    if ((Get-Content -LiteralPath $marker) -ne $active) { throw 'Active plugin changed. Preserve it before restoring.' }
    Copy-Item -LiteralPath $backup -Destination $plugin -Force
    if ((Get-FileHash $plugin).Hash -ne (Get-FileHash $backup).Hash) { throw 'Restore failed' }
    Write-Output 'Original plugin restored. Backup retained.'
    return
}
$hash = (Get-FileHash -LiteralPath $build).Hash
if ((Get-FileHash "$SD/Vapecord/Data/language.bin").Hash -ne '8311A6CCDD73CD4056278FBFCFAC6E9B7303B8512C19ACC4610F6B131FB76720') {
    throw 'Expected VapeCord language.bin matching the pinned build.'
}
if ($active -eq $hash) { Write-Output 'Place Anything build already installed.'; return }
if ($Action -eq 'Check') { Write-Output 'Plugin and language files found. No files changed.'; return }
if (Test-Path -LiteralPath $backup) {
    if ((Get-FileHash $backup).Hash -ne $active) { throw 'Existing backup differs. Restore first.' }
} else {
    Copy-Item -LiteralPath $plugin -Destination $backup
    if ((Get-FileHash $backup).Hash -ne $active) { throw 'Backup failed.' }
}
Set-Content -LiteralPath $marker -Value $hash
Copy-Item -LiteralPath $build -Destination $plugin -Force
if ((Get-FileHash $plugin).Hash -ne $hash) { throw 'Install failed.' }
Write-Output 'Place Anything enabled. Run ./azahar.ps1 Restore after testing.'
