<#
.SYNOPSIS
  Download all GitHub Actions shard artifact .zip files from a repo using a PAT (secure prompt).

.EXAMPLE
  # 1) Download 66 shards from dannylabs-vn/benchmark_repo
  .\experiments\hybrid_bsz\download_shards.ps1 -Repo "dannylabs-vn/benchmark_repo" -OutDir "shards_1000"

  # 2) Download 34 shards from daokiethong/benchmark_repo (same OutDir!)
  .\experiments\hybrid_bsz\download_shards.ps1 -Repo "daokiethong/benchmark_repo" -OutDir "shards_1000" -Merge
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Repo,

    [string]$Prefix = "shard-btc1000-300s-wave1",
    [string]$OutDir = "shards_1000",
    [switch]$Merge
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$secToken = Read-Host "Nhap GitHub PAT (quyen repo / actions:read) cho $Repo" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secToken)
try {
    $token = [Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}

$headers = @{
    Authorization          = "Bearer $token"
    Accept                 = "application/vnd.github+json"
    "X-GitHub-Api-Version" = "2022-11-28"
    "User-Agent"           = "hybrid-bsz-downloader"
}

$all = @()
$page = 1
while ($true) {
    $url = "https://api.github.com/repos/$Repo/actions/artifacts?per_page=100&page=$page"
    $resp = Invoke-RestMethod -Uri $url -Headers $headers -Method Get
    if (-not $resp.artifacts -or $resp.artifacts.Count -eq 0) { break }
    $all += $resp.artifacts
    if ($resp.artifacts.Count -lt 100) { break }
    $page++
}

$matched = $all | Where-Object { (-not $_.expired) -and ($_.name -like "$Prefix*") }
Write-Host "Tim thay $($matched.Count) artifact khop '$Prefix*' tren $Repo"

$done = 0
foreach ($art in $matched) {
    $safeRepo = $Repo.Replace("/", "_")
    $dest = Join-Path $OutDir "$($safeRepo)__$($art.name)__$($art.id).zip"
    if (-not (Test-Path $dest)) {
        Invoke-WebRequest -Uri $art.archive_download_url -Headers $headers -OutFile $dest
    }
    $done++
    Write-Host "[$done/$($matched.Count)] Saved: $(Split-Path -Leaf $dest)"
}

Write-Host "Hoan tat tai $done artifact tu $Repo vao '$OutDir'."

if ($Merge) {
    $py = Join-Path (Split-Path -Parent (Get-Location)) ".benchmark-env\Scripts\python.exe"
    if (-not (Test-Path $py)) { $py = "python" }
    & $py "experiments/hybrid_bsz/merge_zips.py" $OutDir --out-dir "out_btc1000_wave1" --budget 300
}
