$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$script = Join-Path $PSScriptRoot 'Test-Runtime.ps1'
$tmp = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
$hip = Join-Path $tmp 'custom-hip'
$pack = Join-Path $tmp '.kpack'
$contract = Join-Path $tmp 'contract.json'
function Invoke-Check([int]$ExpectedCode, [string]$ExpectedState) {
    $output = & powershell.exe -NoProfile -File $script -HipDirectory $hip -Contract $contract
    $code = $LASTEXITCODE
    $result = $output | Out-String | ConvertFrom-Json
    if ($code -ne $ExpectedCode -or $result.state -ne $ExpectedState) {
        throw "Unexpected preflight result: $code / $($result.state)"
    }
    return $result
}
function Save-Contract($Data) {
    $Data | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $contract -Encoding UTF8
}
try {
    New-Item -ItemType Directory -Path $hip,$pack | Out-Null
    $dll = Join-Path $hip 'amdhip64_7.dll'
    $kp = Join-Path $pack 'blas_lib_gfx1151.kpack'
    [IO.File]::WriteAllBytes($dll, [byte[]](1,2,3))
    [IO.File]::WriteAllBytes($kp, [byte[]](4,5))
    $data = @{
        schema=1;state='ENGINE_CANDIDATE_LOCAL_ONLY';project_commit='fixture'
        local_dependencies=@{
            'bin/hip/amdhip64_7.dll'=@{bytes=3;sha256=(Get-FileHash $dll).Hash.ToLowerInvariant()}
            'bin/.kpack/blas_lib_gfx1151.kpack'=@{bytes=2;sha256=(Get-FileHash $kp).Hash.ToLowerInvariant()}
        }
    }
    Save-Contract $data
    $r = Invoke-Check 0 'EXACT_DEPENDENCY_MATCH'
    if ($r.matched -ne 2 -or $r.gpu_test -ne 'NOT_RUN') { throw 'Incorrect match counts' }
    [IO.File]::WriteAllBytes($dll, [byte[]](9,9,9))
    Remove-Item -LiteralPath $kp
    $r = Invoke-Check 2 'DEPENDENCY_MISMATCH'
    if ($r.mismatches.'bin/hip/amdhip64_7.dll' -ne 'HASH_MISMATCH' -or
        $r.mismatches.'bin/.kpack/blas_lib_gfx1151.kpack' -ne 'MISSING') { throw 'Incorrect mismatch states' }
    $data.local_dependencies['bin/hip/../escape.dll'] = $data.local_dependencies['bin/hip/amdhip64_7.dll']
    Save-Contract $data
    $null = Invoke-Check 1 'PREFLIGHT_ERROR'
    $data.local_dependencies = @{}
    Save-Contract $data
    $null = Invoke-Check 1 'PREFLIGHT_ERROR'
    Write-Host 'PASS: exact match, mismatch, traversal, empty contract'
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}

# Expected nonzero child exits were asserted above; report success only after all checks and cleanup.
exit 0
