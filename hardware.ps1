param(
    [ValidateSet('Package','Install','Check','Restore')][string]$Action='Package',
    [ValidateSet('Original','Welcome')][string]$Edition='Original',
    [string]$SD,
    [switch]$Hardware32,
    [switch]$Benchmark
)
$ErrorActionPreference='Stop'
$id=if ($Edition -eq 'Original') {'0004000000086400'} else {'0004000000198F00'}
$variant=if ($Hardware32) {'Hardware32'} else {'Hardware'}
if ($Benchmark) { $variant+='-Benchmark' }
$artifact=Join-Path $PSScriptRoot "local/$variant.3gx"
$package=Join-Path $PSScriptRoot "local/$variant-$Edition/SD"
$repo=Join-Path $PSScriptRoot 'refs/Vapecord-ACNL-Plugin'
$language='8311A6CCDD73CD4056278FBFCFAC6E9B7303B8512C19ACC4610F6B131FB76720'
function Get-OutdoorDigest([string]$File) {
    return (Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash
}
function Copy-OutdoorVerified([string]$Source,[string]$Target) {
    Copy-Item -LiteralPath $Source -Destination $Target -Force
    if ((Get-OutdoorDigest $Source) -ne (Get-OutdoorDigest $Target)) {throw "Copy failed at $Target"}
}
if ($Action -eq 'Package') {
    if ($SD) {throw 'Package writes only under local. Use Install for an SD card.'}
    if ((Get-OutdoorDigest "$repo/tools/localization/language.bin") -ne $language) {throw 'Wrong language data'}
    # Keep all opt-ins outside SD so a normal package copy stays conservative.
    $flags=@('OutdoorWalls.flag')
    if ($Hardware32) {$flags+='OutdoorPool.flag'}
    foreach ($flag in $flags) {
        if (Test-Path -LiteralPath "$package/Vapecord/$flag") {
            throw "Move $flag outside the package SD folder before packaging."
        }
    }
    $dest="$package/luma/plugins/$id"
    New-Item -ItemType Directory -Force $dest,"$package/Vapecord" | Out-Null
    foreach ($flag in $flags) {
        if (!(Test-Path -LiteralPath "$package/../$flag" -PathType Leaf)) {
            New-Item -ItemType File -Path "$package/../$flag" | Out-Null
        }
    }
    Copy-Item -LiteralPath "$repo/assets/Vapecord/Data" -Destination "$package/Vapecord" -Recurse -Force
    Copy-OutdoorVerified "$repo/tools/localization/language.bin" "$package/Vapecord/Data/language.bin"
    Copy-OutdoorVerified $artifact "$dest/Vapecord_Public.3gx"
    Copy-OutdoorVerified "$repo/LICENSE.md" "$package/../VapeCord-LICENSE.md"
    Copy-OutdoorVerified "$PSScriptRoot/docs/hardware.md" "$package/../README.md"
    Copy-OutdoorVerified "$PSScriptRoot/docs/recovery.md" "$package/../recovery.md"
    Copy-OutdoorVerified "$PSScriptRoot/docs/navigation.md" "$package/../navigation.md"
    Copy-OutdoorVerified "$PSScriptRoot/docs/restoration.md" "$package/../restoration.md"
    Copy-OutdoorVerified "$PSScriptRoot/docs/restoration.csv" "$package/../restoration.csv"
    if ($Hardware32) {
        Copy-OutdoorVerified "$PSScriptRoot/docs/hardware32.md" "$package/../hardware32.md"
        Copy-OutdoorVerified "$PSScriptRoot/docs/hardware32.csv" "$package/../hardware32.csv"
        Copy-OutdoorVerified "$PSScriptRoot/docs/fragmentation.csv" "$package/../fragmentation.csv"
        Copy-OutdoorVerified "$PSScriptRoot/docs/developed.md" "$package/../developed.md"
        Copy-OutdoorVerified "$PSScriptRoot/docs/heavy.md" "$package/../heavy.md"
        Copy-OutdoorVerified "$PSScriptRoot/docs/heavy.csv" "$package/../heavy.csv"
        foreach ($file in 'streaming.md','fallback-walk.csv','fallback-house.csv','continue-walk.csv',
                          'walk-direction.csv','walk-turns.csv','routing-recovery.csv') {
            Copy-OutdoorVerified "$PSScriptRoot/docs/$file" "$package/../$file"
        }
        Set-Content -LiteralPath "$package/../OutdoorLimit.txt" -Value '32' -NoNewline -Encoding ascii
    }
    Write-Output "$package ($id, $(Get-OutdoorDigest $artifact))"
    return
}
if (!$SD -or !(Test-Path -LiteralPath "$SD/luma" -PathType Container)) {throw 'Specify the SD root containing luma'}
$root=(Resolve-Path -LiteralPath $SD).Path
$dir=Join-Path $root "luma/plugins/$id"
$path="$dir/Vapecord_Public.3gx"
$prior="$path.before-outdoor"
$marker="$path.outdoor-sha256"
$active=if (Test-Path -LiteralPath $path) {Get-OutdoorDigest $path} else {''}
$known=''
$rollback=if (Test-Path -LiteralPath $prior) {Get-OutdoorDigest $prior} else {'none'}
if (Test-Path -LiteralPath $marker) {
    $record=@(Get-Content -LiteralPath $marker)
    if ($record.Count -notin 1,2 -or $record[0] -notmatch '^[0-9A-F]{64}$') {
        throw 'Invalid installation marker. Preserve the plugin and backup.'
    }
    $known=$record[0]
    if ($record.Count -eq 1) {
        Write-Warning 'Older installation. No original backup hash was recorded. Verify your independent backup.'
    } elseif ($record[1] -ne $rollback) {
        throw 'Rollback copy changed or missing. Preserve the plugin and recover the original backup.'
    }
}
if (Test-Path -LiteralPath $dir) {
    if (@(Get-ChildItem -LiteralPath $dir -Force -Filter '*.3gx' | Where-Object Name -ne 'Vapecord_Public.3gx').Count) {
        throw "Additional plugin in $dir. Leave only one active plugin."
    }
}
if ($Action -eq 'Restore') {
    if (!$known -or $known -ne $active) {throw 'Active file changed or no tracked installation'}
    if (Test-Path -LiteralPath $prior) {
        Copy-OutdoorVerified $prior $path
    } else {
        Rename-Item -LiteralPath $path -NewName "Vapecord_Public.3gx.disabled-$([guid]::NewGuid())"
    }
    Remove-Item -LiteralPath $marker
    Write-Output "Restored plugin state for $id. Shared data and layout files retained."
    return
}
$hash=Get-OutdoorDigest $artifact
$dictionary="$root/Vapecord/Data/language.bin"
if ($Action -eq 'Check') {
    if ($active -ne $hash -or (Get-OutdoorDigest $dictionary) -ne $language) {throw "Plugin or language mismatch for $id"}
    Write-Output "Verified $variant $id $hash"
    return
}
if ($known -and $known -ne $active) {throw 'Active plugin changed since install'}
if ((Test-Path -LiteralPath $dictionary) -and (Get-OutdoorDigest $dictionary) -ne $language) {
    throw 'Shared VapeCord language data differs. Preserve it and use the pinned version for this test.'
}
if ((Get-OutdoorDigest "$package/luma/plugins/$id/Vapecord_Public.3gx") -ne $hash -or
    (Get-OutdoorDigest "$package/Vapecord/Data/language.bin") -ne $language) {throw 'Rebuild this package first'}
if (!$known -and (Test-Path -LiteralPath $prior) -and (!$active -or (Get-OutdoorDigest $prior) -ne $active)) {
    throw 'Existing rollback copy differs. Preserve both files.'
}
New-Item -ItemType Directory -Force $dir | Out-Null
foreach ($entry in Get-ChildItem -LiteralPath "$package/Vapecord/Data" -File -Recurse) {
    $target=Join-Path $root ([IO.Path]::GetRelativePath($package,$entry.FullName))
    if (!(Test-Path -LiteralPath $target)) {
        New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
        Copy-OutdoorVerified $entry.FullName $target
    }
}
if (!$known -and $active -and !(Test-Path -LiteralPath $prior)) {
    Copy-OutdoorVerified $path $prior
    $rollback=$active
}
$stage="$path.staging-$([guid]::NewGuid())"
Copy-OutdoorVerified $artifact $stage
Move-Item -LiteralPath $stage -Destination $path -Force
if ((Get-OutdoorDigest $path) -ne $hash) {throw 'Plugin verification failed'}
Set-Content -LiteralPath $marker -Value @($hash,$rollback) -Encoding ascii
Write-Output "Installed $variant for $id. Retain the rollback files."
