$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$script = Join-Path $PSScriptRoot 'New-TestBackend.ps1'
$tmp = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString())
$candidate = Join-Path $tmp 'candidate'
$hip = Join-Path $tmp 'old-hip'
$pack = Join-Path $tmp '.kpack'
$dest = Join-Path $tmp 'new-backend'
$contract = Join-Path $candidate 'runtime-contract.json'
$payloadNames = @(
    'bin/hip/llama-server.exe','bin/hip/llama-server-impl.dll','bin/hip/llama-common.dll',
    'bin/hip/llama.dll','bin/hip/mtmd.dll','bin/hip/ggml.dll','bin/hip/ggml-base.dll',
    'bin/hip/ggml-cpu.dll','bin/hip/ggml-hip.dll',
    'licenses/NOTICE-Rulith.md','licenses/LICENSE-Rulith','licenses/LICENSE-llama.cpp',
    'licenses/LICENSE-hipfire-APACHE','licenses/NOTICE-hipfire','licenses/LICENSE-exllamav3',
    'licenses/LICENSE-crucible-APACHE','licenses/NOTICE-crucible'
)
function New-Fixture([string]$Path,[string]$Content) {
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($Path)) | Out-Null
    [IO.File]::WriteAllText($Path,$Content)
    return @{bytes=(Get-Item -LiteralPath $Path).Length;sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()}
}
function Save-Contract($Data) {
    $Data | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $contract -Encoding UTF8
}
function Invoke-Assembly([string]$OutputPath,[int]$ExpectedCode,[string]$ExpectedState) {
    $output = & powershell.exe -NoProfile -File $script -Candidate $candidate -ExistingHip $hip -Destination $OutputPath
    $code = $LASTEXITCODE
    $result = $output | Out-String | ConvertFrom-Json
    if ($code -ne $ExpectedCode -or $result.state -ne $ExpectedState) {
        throw "Unexpected assembly result: $code / $($result.state)"
    }
    return $result
}
try {
    New-Item -ItemType Directory -Path $candidate,$hip,$pack | Out-Null
    $data = @{schema=1;state='ENGINE_CANDIDATE_LOCAL_ONLY';project_commit='fixture';payload=@{};local_dependencies=@{}}
    foreach ($name in $payloadNames) {
        $data.payload[$name] = New-Fixture (Join-Path $candidate $name) $name
    }
    $dll = Join-Path $hip 'amdhip64_7.dll'
    $data.local_dependencies['bin/hip/amdhip64_7.dll'] = New-Fixture $dll 'matching DLL'
    $data.local_dependencies['bin/.kpack/blas_lib_gfx1151.kpack'] = New-Fixture (Join-Path $pack 'blas_lib_gfx1151.kpack') 'matching pack'
    $oldServer = New-Fixture (Join-Path $hip 'llama-server.exe') 'original'
    $null = New-Fixture (Join-Path $hip 'unlisted.dll') 'must not copy'
    Save-Contract $data
    $r = Invoke-Assembly $dest 0 'ASSEMBLED_LOCAL_UNTESTED'
    if ($r.payload_files -ne 17 -or $r.dependency_files -ne 2 -or $r.gpu_test -ne 'NOT_RUN') { throw 'Wrong counts' }
    if (@(Get-ChildItem -LiteralPath $dest -Recurse -File).Count -ne 20) { throw 'Unexpected assembled file count' }
    if ((Get-FileHash -LiteralPath (Join-Path $hip 'llama-server.exe')).Hash -ine $oldServer.sha256) { throw 'Original engine changed' }
    if (Test-Path -LiteralPath (Join-Path $dest 'bin/hip/unlisted.dll')) { throw 'Unlisted DLL copied' }
    $null = Invoke-Assembly $dest 1 'ASSEMBLY_FAILED'
    $null = Invoke-Assembly (Join-Path $hip 'nested') 1 'ASSEMBLY_FAILED'
    if (Test-Path -LiteralPath (Join-Path $hip 'nested')) { throw 'Source changed' }
    $bad = Join-Path $tmp 'bad'
    [IO.File]::WriteAllText($dll,'changed DLL')
    $null = Invoke-Assembly $bad 1 'ASSEMBLY_FAILED'
    if (Test-Path -LiteralPath $bad) { throw 'Mismatch produced destination' }
    $null = New-Fixture $dll 'matching DLL'
    $data.local_dependencies['bin/hip/../escape.dll'] = $data.local_dependencies['bin/hip/amdhip64_7.dll']
    Save-Contract $data
    $null = Invoke-Assembly $bad 1 'ASSEMBLY_FAILED'
    $data.local_dependencies.Remove('bin/hip/../escape.dll')
    Save-Contract $data
    [IO.File]::WriteAllText((Join-Path $candidate 'bin/hip/llama-server.exe'),'corrupt')
    $null = Invoke-Assembly $bad 1 'ASSEMBLY_FAILED'
    if (Test-Path -LiteralPath $bad) { throw 'Invalid input produced destination' }
    if (@(Get-ChildItem -LiteralPath $tmp -Directory -Force -Filter '.q4r-stage-*').Count -ne 0) { throw 'Temporary directory left over' }
    $data.payload['bin/hip/llama-server.exe'] = New-Fixture (Join-Path $candidate 'bin/hip/llama-server.exe') 'restored candidate'
    $data.supplemental_notices = @{}
    $name = 'licenses/Q4R-LICENSE-EVIDENCE.json'
    $data.supplemental_notices[$name] = New-Fixture (Join-Path $candidate $name) 'license evidence'
    Save-Contract $data
    $extraDest = Join-Path $tmp 'with-notices'
    $r = Invoke-Assembly $extraDest 0 'ASSEMBLED_LOCAL_UNTESTED'
    if ($r.supplemental_notices -ne 1 -or @(Get-ChildItem -LiteralPath $extraDest -Recurse -File).Count -ne 21) {
        throw 'Supplemental notice not preserved'
    }
    Write-Host 'PASS: isolated assembly, exact allowlist, original preservation, existing destination, nested path, dependency mismatch, traversal, payload mismatch, supplemental notice'
} finally {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
}
exit 0
