# Run after building Hardware32. Never takes an SD path.
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
$installer=Join-Path $root 'hardware.ps1'
$base=Join-Path $root "local/sd-test-$([guid]::NewGuid())"

function Assert-OutdoorRefusal([scriptblock]$Attempt,[string]$Expected) {
    try { & $Attempt | Out-Null }
    catch {
        if ($_.Exception.Message -like "$Expected*") {return}
        throw
    }
    throw "Expected refusal: $Expected"
}

foreach ($edition in 'Original','Welcome') {
    $id=if ($edition -eq 'Original') {'0004000000086400'} else {'0004000000198F00'}
    & $installer Package -Edition $edition -Hardware32 | Out-Null
    $pack="$root/local/Hardware32-$edition"
    $flags='OutdoorWalls.flag','OutdoorPool.flag'
    foreach ($flag in $flags) {
        if (!(Test-Path -LiteralPath "$pack/$flag" -PathType Leaf) -or
            (Test-Path -LiteralPath "$pack/SD/Vapecord/$flag")) {throw "Incorrect packaging of $flag"}
    }
    foreach ($existing in $true,$false) {
        $sd=Join-Path $base "$edition-$existing"
        $dir="$sd/luma/plugins/$id"
        $file="$dir/Vapecord_Public.3gx"
        $prior="$file.before-outdoor"
        $marker="$file.outdoor-sha256"
        New-Item -ItemType Directory -Path $dir,"$sd/Vapecord" | Out-Null
        Set-Content -LiteralPath "$sd/Vapecord/Outdoor-test.pending" -Value 'preserve'
        if ($existing) {
            Set-Content -LiteralPath $file -Value 'previous'
            foreach ($flag in $flags) {Set-Content -LiteralPath "$sd/Vapecord/$flag" -Value 'preserve'}
        }
        $options=@{Edition=$edition; SD=$sd; Hardware32=$true}
        & $installer Install @options | Out-Null
        & $installer Install @options | Out-Null
        & $installer Check @options | Out-Null
        foreach ($flag in $flags) {
            if ((Test-Path -LiteralPath "$sd/Vapecord/$flag") -ne $existing) {throw "Install changed $flag"}
        }
        $digest=(Get-FileHash -LiteralPath $file).Hash
        if ($existing) {
            Rename-Item -LiteralPath $prior -NewName 'previous.saved'
            Assert-OutdoorRefusal {& $installer Restore @options} 'Rollback copy'
        }
        Set-Content -LiteralPath $prior -Value 'corrupt'
        foreach ($action in 'Restore','Install','Check') {
            Assert-OutdoorRefusal {& $installer $action @options} 'Rollback copy'
        }
        if ((Get-FileHash -LiteralPath $file).Hash -ne $digest) {throw 'Modified active plugin'}
        Rename-Item -LiteralPath $prior -NewName 'corrupt.saved'
        if ($existing) {Rename-Item -LiteralPath "$dir/previous.saved" -NewName 'Vapecord_Public.3gx.before-outdoor'}
        Set-Content -LiteralPath $marker -Value $digest
        & $installer Install @options | Out-Null
        if (@(Get-Content -LiteralPath $marker).Count -ne 2) {throw 'Legacy upgrade failed'}
        & $installer Restore @options | Out-Null
        if ((Test-Path -LiteralPath $file) -ne $existing -or (Test-Path -LiteralPath $marker)) {
            throw 'Restore did not return to the original plugin state'
        }
        if ($existing -and (Get-Content -LiteralPath $file) -ne 'previous') {throw 'Wrong prior plugin'}
        if ((Get-Content -LiteralPath "$sd/Vapecord/Outdoor-test.pending") -ne 'preserve') {
            throw 'Changed companion file'
        }
        foreach ($flag in $flags) {
            if ((Test-Path -LiteralPath "$sd/Vapecord/$flag") -ne $existing -or
                ($existing -and (Get-Content -LiteralPath "$sd/Vapecord/$flag") -ne 'preserve')) {throw "Changed $flag"}
        }
        Write-Output "$edition prior plugin $existing passed"
    }
}
