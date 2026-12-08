# Windows PowerShell 5.1+. Local assembly only; never launches the engine.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Candidate,
    [Parameter(Mandatory=$true)][string]$ExistingHip,
    [Parameter(Mandatory=$true)][string]$Destination
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$payloadNames = @(
    'bin/hip/llama-server.exe','bin/hip/llama-server-impl.dll','bin/hip/llama-common.dll',
    'bin/hip/llama.dll','bin/hip/mtmd.dll','bin/hip/ggml.dll','bin/hip/ggml-base.dll',
    'bin/hip/ggml-cpu.dll','bin/hip/ggml-hip.dll',
    'licenses/NOTICE-Rulith.md','licenses/LICENSE-Rulith','licenses/LICENSE-llama.cpp',
    'licenses/LICENSE-hipfire-APACHE','licenses/NOTICE-hipfire','licenses/LICENSE-exllamav3',
    'licenses/LICENSE-crucible-APACHE','licenses/NOTICE-crucible'
)

function Assert-RegularPath([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSProvider.Name -ne 'FileSystem') { throw 'Expected filesystem path' }
    $p = $item.FullName
    while ($p) {
        $ancestor = Get-Item -LiteralPath $p -Force
        if ($ancestor.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point not supported' }
        $p = [IO.Path]::GetDirectoryName($p)
    }
    return $item
}

function Assert-Component([string]$Part) {
    if ($Part -cnotmatch '^[A-Za-z0-9_.+-]+$' -or $Part -in @('.', '..') -or
        $Part.EndsWith('.') -or $Part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') {
        throw 'Invalid inventory path component'
    }
}
function Join-Relative([string]$Root, [string]$Relative) {
    $path = $Root
    foreach ($part in $Relative.Split('/')) {
        Assert-Component $part
        $path = Join-Path $path $part
    }
    return $path
}
function Test-Within([string]$Child, [string]$Parent) {
    $c = $Child.TrimEnd('\','/')
    $p = $Parent.TrimEnd('\','/')
    return ($c.Equals($p,[StringComparison]::OrdinalIgnoreCase) -or
        $c.StartsWith($p+'\',[StringComparison]::OrdinalIgnoreCase))
}
function Assert-Match([string]$Path, $Entry) {
    if ($Entry.sha256 -isnot [string] -or $Entry.sha256 -cnotmatch '^[0-9a-f]{64}$' -or
        ($Entry.bytes -isnot [int] -and $Entry.bytes -isnot [long]) -or $Entry.bytes -lt 0) {
        throw 'Invalid hash or size'
    }
    $item = Assert-RegularPath $Path
    if ($item.PSIsContainer -or $item.Length -ne $Entry.bytes -or
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ine $Entry.sha256) {
        throw 'Candidate or dependency does not match contract'
    }
}

$stage = $null
try {
    $source = Assert-RegularPath $Candidate
    $hip = Assert-RegularPath $ExistingHip
    if (-not $source.PSIsContainer -or -not $hip.PSIsContainer -or $null -eq $hip.Parent) {
        throw 'Expected candidate and HIP directories'
    }
    $contractPath = Join-Path $source.FullName 'runtime-contract.json'
    $contractItem = Assert-RegularPath $contractPath
    if ($contractItem.PSIsContainer) { throw 'Contract must be a file' }
    $contractHash = (Get-FileHash -LiteralPath $contractPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $data = Get-Content -LiteralPath $contractPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($data.schema -ne 1 -or $data.state -cne 'ENGINE_CANDIDATE_LOCAL_ONLY') {
        throw 'Unsupported candidate contract'
    }

    $dest = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination))
    if (Test-Path -LiteralPath $dest) { throw 'Destination already exists' }
    $parent = Assert-RegularPath ([IO.Path]::GetDirectoryName($dest))
    if (-not $parent.PSIsContainer) { throw 'Destination parent must exist' }
    Assert-Component ([IO.Path]::GetFileName($dest))
    # No writes anywhere in the candidate or existing HIP/.kpack tree.
    $packRoot = Join-Path $hip.Parent.FullName '.kpack'
    foreach ($protected in @($source.FullName,$hip.FullName,$packRoot)) {
        if ((Test-Within $dest $protected) -or (Test-Within $protected $dest)) { throw 'Overlapping source and destination' }
    }

    $payload = @($data.payload.PSObject.Properties)
    $deps = @($data.local_dependencies.PSObject.Properties)
    if ($payload.Count -ne $payloadNames.Count -or $deps.Count -eq 0) { throw 'Incomplete contract' }
    $seen = @{}
    $plan = @()
    foreach ($prop in $payload) {
        $name = $prop.Name
        if ($name -cnotin $payloadNames -or $seen.ContainsKey($name)) { throw 'Unexpected payload' }
        $seen[$name] = $true
        $path = Join-Relative $source.FullName $name
        Assert-Match $path $prop.Value
        $plan += [pscustomobject]@{name=$name;source=$path;entry=$prop.Value}
    }
    # Optional fixed supplemental notice in a gated diagnostic delivery.
    $supp = @()
    if ($data.PSObject.Properties.Name -contains 'supplemental_notices') {
        $supp = @($data.supplemental_notices.PSObject.Properties)
        if ($supp.Count -ne 1) { throw 'Incomplete supplemental notices' }
        foreach ($prop in $supp) {
            $name = $prop.Name
            if ($name -cne 'licenses/Q4R-LICENSE-EVIDENCE.json' -or $seen.ContainsKey($name)) { throw 'Unexpected supplemental notice' }
            $seen[$name] = $true
            $path = Join-Relative $source.FullName $name
            Assert-Match $path $prop.Value
            $plan += [pscustomobject]@{name=$name;source=$path;entry=$prop.Value}
        }
    }
    foreach ($prop in $deps) {
        $name = $prop.Name
        if ($seen.ContainsKey($name)) { throw 'Overlapping dependency' }
        $seen[$name] = $true
        if ($name -cmatch '^bin/hip/[^/]+\.dll$' -or
            $name -cmatch '^bin/hip/(rocblas|hipblaslt)/library/.+$') {
            $path = Join-Relative $hip.FullName $name.Substring(8)
        } elseif ($name -cmatch '^bin/\.kpack/[A-Za-z0-9_]+_gfx1151\.kpack$') {
            $path = Join-Relative $hip.Parent.FullName $name.Substring(4)
        } else { throw 'Unexpected dependency path' }
        Assert-Match $path $prop.Value
        $plan += [pscustomobject]@{name=$name;source=$path;entry=$prop.Value}
    }

    # Validate all sources before any write. Copy only explicitly contracted files.
    $stage = Join-Path $parent.FullName ('.q4r-stage-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $stage | Out-Null
    foreach ($file in $plan) {
        $target = Join-Relative $stage $file.name
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
        [IO.File]::Copy($file.source,$target,$false)
        Assert-Match $target $file.entry
    }
    $copyContract = Join-Path $stage 'runtime-contract.json'
    [IO.File]::Copy($contractPath,$copyContract,$false)
    if ((Get-FileHash -LiteralPath $copyContract -Algorithm SHA256).Hash -ine $contractHash) { throw 'Contract changed' }
    # Directory.Move fails if destination appeared meanwhile; never replace it.
    [IO.Directory]::Move($stage,$dest)
    $stage = $null
    [ordered]@{
        schema=1;state='ASSEMBLED_LOCAL_UNTESTED';project_commit=$data.project_commit
        contract_sha256=$contractHash;payload_files=$payload.Count;dependency_files=$deps.Count;supplemental_notices=$supp.Count
        gpu_test='NOT_RUN';redistribution='NOT_AUTHORIZED_BY_ASSEMBLY'
        note='New directory created; original unchanged. No ABI, GPU or Unsloth test performed.'
    } | ConvertTo-Json
    exit 0
} catch {
    [ordered]@{schema=1;state='ASSEMBLY_FAILED';gpu_test='NOT_RUN';note='Check paths, exact hashes, contract and new destination. No engine launched.'} | ConvertTo-Json
    exit 1
} finally {
    if ($null -ne $stage -and (Test-Path -LiteralPath $stage)) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
}
