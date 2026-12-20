param([string]$Drive = 'Q',
      [ValidateSet('inside','outside')][string]$Comparison,
      [switch]$Follow, [switch]$Matched, [switch]$Review, [switch]$Motion, [switch]$SeatTrace, [switch]$Benchmark, [switch]$Hardware, [switch]$Hardware32, [switch]$CapacityTrial, [switch]$WallTrial, [switch]$PoolTrial, [switch]$SpareTrial, [switch]$LightTrial, [int]$StartIndex=0)
$ErrorActionPreference = 'Stop'
if ($Hardware32) { $Hardware = $true }
if ($SpareTrial) {
    if ($WallTrial) { throw 'SpareTrial is a separate Azahar test' }
    $PoolTrial = $true
}
if ($LightTrial -and ($Hardware -or $Benchmark -or $SeatTrace -or $Comparison -or $CapacityTrial -or $PoolTrial -or $WallTrial)) {
    throw 'LightTrial is a separate Azahar test'
}
if (($WallTrial -or $PoolTrial) -and ($Hardware -or $Benchmark -or $SeatTrace -or $Comparison -or $CapacityTrial)) {
    throw 'WallTrial and PoolTrial are separate Azahar tests'
}
if ($CapacityTrial) {
    if ($Hardware -or $Comparison -or $SeatTrace) { throw 'CapacityTrial is a separate Azahar benchmark' }
    $Benchmark = $true
}
if ($Drive -notmatch '^[A-Za-z]$') { throw 'Expected a single drive letter' }
$driveName = "${Drive}:"
$repo = Join-Path $PSScriptRoot 'refs/Vapecord-ACNL-Plugin'
$env:Path = "C:\Program Files\Git\cmd;$env:Path"
if ((git -C $repo rev-parse HEAD) -ne '31257966100051f3ae134f6dea3786f400d310d2') { throw 'See README for required VapeCord revision' }
if (Test-Path "$driveName\") { throw 'Choose a free drive letter with -Drive' }
subst $driveName $PSScriptRoot
if ($LASTEXITCODE) { throw 'Could not map build directory' }
try {
    $overlay = "$PSScriptRoot/plugin"
    $artifact = 'PlaceAnything.3gx'
    if (($SeatTrace -and $Comparison) -or ($Benchmark -and ($SeatTrace -or $Comparison))) { throw 'Choose one diagnostic build' }
    if ($Hardware -and ($Comparison -or $SeatTrace)) { throw "Hardware supports only the optional benchmark" }
    if ($Comparison) {
        $options = @($Comparison,'--start',$StartIndex)
        if ($Follow) { $options += '--follow' }
        if ($Motion) { $options += '--motion' }
        if ($Review) { $options += '--review' }
        if ($Matched) { $options += '--matched' }
        python "$PSScriptRoot/tools/make_comparison.py" @options
        if ($LASTEXITCODE) { throw 'Comparison overlay generation failed' }
        $overlay = "$PSScriptRoot/local/comparison"
        $artifact = "Comparison-$Comparison.3gx"
    } elseif ($Follow -or $Matched -or $Review -or $Motion -or $StartIndex) { throw 'Select a comparison scene first' }
    if ($SeatTrace) {
        $source = Get-Content "$overlay/Outdoor.cpp" -Raw
        $probe = Get-Content "$PSScriptRoot/tools/comparison/seat_trace.inc" -Raw
        $entry = 'void modelMatrix(u32 node,const Transform* source) {'
        $site = '    auto tracked=findPreview(actor);'
        if (!$source.Contains($entry) -or !$source.Contains($site)) { throw 'Unknown model callback' }
        $source.Replace($entry, "$probe`n$entry").Replace($site, "    seat_trace::sample(actor,node);`n$site") |
            Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $artifact = 'SeatTrace.3gx'
    } else {
        Copy-Item "$overlay/Outdoor.cpp" "$repo/src/Outdoor.cpp" -Force
    }
    if ($Benchmark) {
        Copy-Item "$PSScriptRoot/tools/comparison/benchmark.inc" "$repo/include/benchmark.inc" -Force
        $source = Get-Content "$overlay/Outdoor.cpp" -Raw
        "#define OUTDOOR_BENCHMARK 1`n$source" | Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $artifact = 'Benchmark.3gx'
    }
    if ($LightTrial) {
        Copy-Item "$PSScriptRoot/tools/comparison/light_trial.inc" "$repo/include/light_trial.inc" -Force
        $source = Get-Content "$repo/src/Outdoor.cpp" -Raw
        "#define OUTDOOR_LIGHT_TRIAL 1`n$source" | Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $artifact = 'LightTrial.3gx'
    }
    if ($WallTrial) {
        $source = Get-Content "$repo/src/Outdoor.cpp" -Raw
        "#define OUTDOOR_WALL_TRIAL 1`n$source" | Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $artifact = 'WallTrial.3gx'
    }
    if ($PoolTrial) {
        $source = Get-Content "$repo/src/Outdoor.cpp" -Raw
        if ($SpareTrial) { $source = "#define OUTDOOR_SPARE_TRIAL 1`n$source" }
        "#define OUTDOOR_HARDWARE32 1`n#define OUTDOOR_POOL_TRIAL 1`n$source" | Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $artifact = if ($SpareTrial) { 'SpareTrial.3gx' } elseif ($WallTrial) { 'WallPoolTrial.3gx' } else { 'PoolTrial.3gx' }
    }
    if ($CapacityTrial) {
        $source = Get-Content "$repo/src/Outdoor.cpp" -Raw
        "#define OUTDOOR_CAPACITY_TRIAL 1`n$source" | Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $artifact = 'CapacityTrial.3gx'
    }
    if ($Hardware) {
        $source = Get-Content "$repo/src/Outdoor.cpp" -Raw
        if ($Hardware32) { $source = "#define OUTDOOR_HARDWARE32 1`n$source" }
        "#define OUTDOOR_HARDWARE 1`n$source" | Set-Content "$repo/src/Outdoor.cpp" -Encoding utf8NoBOM
        $variant = if ($Hardware32) { 'Hardware32' } else { 'Hardware' }
        $artifact = if ($Benchmark) { "$variant-Benchmark.3gx" } else { "$variant.3gx" }
    }
    # Copy-Item preserves timestamps. A newer object from a different
    # overlay must never survive a switch back to the normal source.
    (Get-Item "$repo/src/Outdoor.cpp").LastWriteTimeUtc = [DateTime]::UtcNow
    Copy-Item "$PSScriptRoot/core/families.def" "$repo/include/families.def" -Force
    Copy-Item "$PSScriptRoot/core/interaction.hpp" "$repo/include/interaction.hpp" -Force
    Copy-Item "$PSScriptRoot/core/placement.hpp" "$repo/include/placement.hpp" -Force
    Copy-Item "$PSScriptRoot/core/pocket.hpp" "$repo/include/pocket.hpp" -Force
    Copy-Item "$PSScriptRoot/core/profile.hpp" "$repo/include/profile.hpp" -Force
    Copy-Item "$PSScriptRoot/core/stage.hpp" "$repo/include/stage.hpp" -Force
    Copy-Item "$PSScriptRoot/core/navigation.hpp" "$repo/include/navigation.hpp" -Force
    Copy-Item "$PSScriptRoot/core/module.hpp" "$repo/include/module.hpp" -Force
    Copy-Item "$PSScriptRoot/core/render.hpp" "$repo/include/render.hpp" -Force
    Copy-Item "$PSScriptRoot/core/preview.hpp" "$repo/include/preview.hpp" -Force
    Copy-Item "$PSScriptRoot/core/loan.hpp" "$repo/include/loan.hpp" -Force
    Copy-Item "$PSScriptRoot/core/layout.hpp" "$repo/include/layout.hpp" -Force
    Copy-Item "$PSScriptRoot/core/music.hpp" "$repo/include/music.hpp" -Force
    Copy-Item "$PSScriptRoot/core/playlist.hpp" "$repo/include/playlist.hpp" -Force
    Copy-Item "$PSScriptRoot/core/record_text.hpp" "$repo/include/record_text.hpp" -Force
    Copy-Item "$PSScriptRoot/core/motion.hpp" "$repo/include/motion.hpp" -Force
    Copy-Item "$PSScriptRoot/plugin/Services.inc" "$repo/include/Services.inc" -Force
    Copy-Item "$overlay/Playlist.inc" "$repo/include/Playlist.inc" -Force
    Copy-Item "$PSScriptRoot/plugin/Motion.inc" "$repo/include/Motion.inc" -Force
    $patchPath = 'src/platform/ctrpf/Plugin_Patches.cpp'
    $patches = (git -C $repo show "HEAD:$patchPath") -join "`n"
    if (!$patches.Contains('Address::LoadRegion();')) { throw 'Missing pre-start callback' }
    $patches.Replace('Address::LoadRegion();', "Address::LoadRegion();`n        extern void PrepareOutdoorMemory();`n        PrepareOutdoorMemory();") | Set-Content "$repo/$patchPath" -Encoding utf8NoBOM
    $main = (git -C $repo show HEAD:src/main.cpp) -join "`n"
    if (!$main.Contains('InitMenu(menu);')) { throw 'Unexpected VapeCord entry point' }
    $main.Replace('InitMenu(menu);', "InitMenu(menu);`n        extern void AddOutdoor(PluginMenu*);`n        AddOutdoor(menu);") | Set-Content "$repo/src/main.cpp" -Encoding utf8NoBOM
    $makefile = (git -C $repo show HEAD:Makefile) -join "`n"
    ($makefile -replace '(?m)^\s*@3gxtool .*$', "`n`t@echo Packaging in PowerShell") | Set-Content "$repo/Makefile" -Encoding utf8NoBOM
    Push-Location $repo
    try {
        python tools/localization/json_to_bin.py
        if ($LASTEXITCODE) { throw 'Localization failed' }
        $env:DEVKITPRO = '/opt/devkitpro'
        $env:DEVKITARM = '/opt/devkitpro/devkitARM'
        $path = '/' + $Drive.ToLower() + '/refs/Vapecord-ACNL-Plugin'
        # Package via the native executable so MSYS need not invoke 3gxtool.
        & C:/devkitPro/msys2/usr/bin/bash.exe -lc "export PATH=/opt/devkitpro/tools/bin:/opt/devkitpro/devkitARM/bin:`$PATH; cd $path && make DEVMODE=0 -j8"
        if ($LASTEXITCODE -or !(Test-Path Vapecord_Public.elf)) { throw 'Compilation failed' }
        $symbols = & C:/devkitPro/devkitARM/bin/arm-none-eabi-nm.exe -C Vapecord_Public.elf
        $elfText = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Resolve-Path Vapecord_Public.elf)))
        if ($elfText.Contains('Outdoor HW32') -ne [bool]$Hardware32) { throw 'Wrong hardware density build' }
        if ($elfText.Contains('Outdoor HW1') -ne ($Hardware -and !$Hardware32)) { throw 'Wrong hardware build' }
        if ($elfText.Contains('Outdoor density trial') -ne [bool]$CapacityTrial) { throw 'Wrong capacity build' }
        if ($elfText.Contains('Outdoor pool trial') -ne [bool]$PoolTrial) { throw 'Wrong model pool build' }
        if ([bool]($symbols -match 'createPoints\(') -ne [bool]$LightTrial) { throw 'Wrong lighting build' }
        if ($elfText.Contains('Outdoor pool trial + spare') -ne [bool]$SpareTrial) { throw 'Wrong spare bank build' }
        $hasBench = [bool]($symbols -match 'benchmark::window')
        if ($hasBench -ne [bool]$Benchmark) { throw 'Wrong benchmark build' }
        $hasSeats = [bool]($symbols -match 'seat_trace::sample')
        if ($hasSeats -ne [bool]$SeatTrace) { throw 'Wrong seat trace build' }
        $hasSampler = [bool]($symbols -match 'comparison::step\(')
        if ($hasSampler -ne [bool]$Comparison) { throw 'Wrong comparison build' }
        if ($LASTEXITCODE -or !($symbols -match 'CTRPluginFramework::AddOutdoor\(') -or
            ($symbols -match 'labTouch|testTouch') -or
            ($symbols -match 'labStart')) { throw 'Unexpected outdoor build symbols' }
        & C:/devkitPro/tools/bin/3gxtool.exe -s -d Vapecord_Public.elf Vapecord-ACNL-Plugin.plgInfo PlaceAnything.3gx
        if ($LASTEXITCODE) { throw 'Packaging failed' }
        New-Item -ItemType Directory -Force "$PSScriptRoot/local" | Out-Null
        Copy-Item PlaceAnything.3gx "$PSScriptRoot/local/$artifact" -Force
    } finally { Pop-Location }
} finally { subst $driveName /D }
