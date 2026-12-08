# Windows PowerShell 5.1 / PowerShell 7; read-only. No model or executable is launched.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$HipDirectory,
    [Parameter(Mandatory=$true)][string]$Contract
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-SafeFileState([string]$Base, [string[]]$Parts, $Entry) {
    $path = $Base
    foreach ($part in $Parts) {
        if ($part -cnotmatch '^[A-Za-z0-9_.+-]+$' -or $part -in @('.', '..') -or
            $part.EndsWith('.') -or $part -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)') {
            throw 'Invalid inventory path component'
        }
        $path = Join-Path $path $part
    }
    # Walk every component, including intermediate directories; no junction traversal.
    $path = $Base
    foreach ($part in $Parts) {
        $path = Join-Path $path $part
        if (-not (Test-Path -LiteralPath $path)) { return 'MISSING' }
        $item = Get-Item -LiteralPath $path -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { return 'REPARSE_POINT' }
    }
    if ($item.PSIsContainer) { return 'NOT_A_FILE' }
    if ($item.Length -ne $Entry.bytes) { return 'SIZE_MISMATCH' }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ine $Entry.sha256) { return 'HASH_MISMATCH' }
    return 'MATCH'
}

try {
    $hip = Get-Item -LiteralPath $HipDirectory -Force
    if (-not $hip.PSIsContainer -or $hip.PSProvider.Name -ne 'FileSystem' -or
        ($hip.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'HIP directory must be a regular filesystem directory'
    }
    if ($null -eq $hip.Parent) { throw 'HIP directory needs a parent for .kpack' }
    $contractData = Get-Content -LiteralPath $Contract -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($contractData.schema -ne 1 -or $contractData.state -cne 'ENGINE_CANDIDATE_LOCAL_ONLY') {
        throw 'Unsupported runtime contract'
    }
    $deps = @($contractData.local_dependencies.PSObject.Properties)
    if ($deps.Count -eq 0) { throw 'Empty runtime dependency inventory' }
    $seen = @{}
    $results = [ordered]@{}
    foreach ($dep in $deps) {
        $name = $dep.Name
        if ($seen.ContainsKey($name)) { throw 'Duplicate dependency path' }
        $seen[$name] = $true
        $entry = $dep.Value
        if ($entry.sha256 -isnot [string] -or $entry.sha256 -cnotmatch '^[0-9a-f]{64}$' -or
            ($entry.bytes -isnot [int] -and $entry.bytes -isnot [long]) -or $entry.bytes -lt 0) {
            throw 'Invalid dependency hash or size'
        }
        if ($name.StartsWith('bin/hip/', [StringComparison]::Ordinal)) {
            $parts = $name.Substring(8).Split('/')
            $results[$name] = Get-SafeFileState $hip.FullName $parts $entry
        } elseif ($name.StartsWith('bin/.kpack/', [StringComparison]::Ordinal)) {
            $parts = $name.Substring(4).Split('/')
            $results[$name] = Get-SafeFileState $hip.Parent.FullName $parts $entry
        } else {
            throw 'Unexpected dependency path prefix'
        }
    }
    $mismatches = [ordered]@{}
    foreach ($name in $results.Keys) {
        if ($results[$name] -ne 'MATCH') { $mismatches[$name] = $results[$name] }
    }
    $engineHash = $null
    $server = Join-Path $hip.FullName 'llama-server.exe'
    if (Test-Path -LiteralPath $server -PathType Leaf) {
        $serverItem = Get-Item -LiteralPath $server -Force
        if (-not ($serverItem.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            $engineHash = (Get-FileHash -LiteralPath $server -Algorithm SHA256).Hash.ToLowerInvariant()
        }
    }
    $state = if ($mismatches.Count -eq 0) { 'EXACT_DEPENDENCY_MATCH' } else { 'DEPENDENCY_MISMATCH' }
    [ordered]@{
        schema = 1
        state = $state
        project_commit = $contractData.project_commit
        checked = $results.Count
        matched = $results.Count - $mismatches.Count
        mismatches = $mismatches
        installed_server_sha256 = $engineHash
        gpu_test = 'NOT_RUN'
        note = 'Exact hashes do not establish ABI, GPU startup or redistribution rights.'
    } | ConvertTo-Json -Depth 6
    if ($mismatches.Count -ne 0) { exit 2 }
    exit 0
} catch {
    # Do not expose machine-local paths or raw exception messages in shareable output.
    [ordered]@{schema=1;state='PREFLIGHT_ERROR';gpu_test='NOT_RUN';note='Invalid input or unreadable local file. Check directory, contract and access permissions.'} | ConvertTo-Json
    exit 1
}
