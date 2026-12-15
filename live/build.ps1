# Windows x64, MinGW-w64. The SDK root must contain pluginterfaces/.
param([string]$SdkRoot = $env:NACRE_VST3_SDK)
$ErrorActionPreference = 'Stop'
if (-not $SdkRoot) { $SdkRoot = $env:VST3_SDK_ROOT }
if (-not $SdkRoot) { throw 'Set NACRE_VST3_SDK or pass -SdkRoot (parent of pluginterfaces).' }
$root = (Resolve-Path -LiteralPath $SdkRoot).Path
if (-not (Test-Path -LiteralPath (Join-Path $root 'pluginterfaces\base\funknown.h') -PathType Leaf)) {
    throw 'Missing Steinberg pluginterfaces headers. Check -SdkRoot.'
}
$compiler = (Get-Command g++.exe -CommandType Application | Select-Object -First 1).Source
$target = & $compiler -dumpmachine
if ($LASTEXITCODE -ne 0 -or $target -notmatch '^x86_64-.*mingw') {
    throw 'Use an x64 MinGW-w64 g++ compiler.'
}
Push-Location -LiteralPath $PSScriptRoot
$oldTemp, $oldTmp, $oldTmpDir = $env:TEMP, $env:TMP, $env:TMPDIR
try {
    $sdk = Resolve-Path -LiteralPath $root -Relative
    New-Item -ItemType Directory -Path '.\bin' -Force | Out-Null
    # Some MinGW assemblers cannot open non-ASCII absolute temporary paths.
    $env:TEMP = $env:TMP = $env:TMPDIR = '.\bin'
    $output = '.\bin\Nacre Live.candidate.vst3'
    $object = '.\bin\' + [guid]::NewGuid().ToString('N') + '.o'
    try {
        & $compiler -std=c++17 -O2 -pipe "-I$sdk" -DNACRE_VIEW -c .\plugin.cpp -o $object
        if ($LASTEXITCODE -ne 0) { throw 'Compile failed' }
        & $compiler -shared -static -s $object -o $output -luser32 -lgdi32
        if ($LASTEXITCODE -ne 0) { throw 'Link failed' }
    } finally {
        if (Test-Path -LiteralPath $object) { Remove-Item -LiteralPath $object }
    }
    Get-FileHash -LiteralPath $output -Algorithm SHA256
} finally {
    $env:TEMP, $env:TMP, $env:TMPDIR = $oldTemp, $oldTmp, $oldTmpDir
    Pop-Location
}
