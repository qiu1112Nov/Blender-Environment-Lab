# Inventory only: does not launch Blender, generate models, or change preferences.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path -LiteralPath (Join-Path $projectRoot '.project-root'))) { throw 'Missing project marker' }
$globalRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $projectRoot))
$roots = @((Join-Path $projectRoot '02_Assets'), (Join-Path $projectRoot 'output'),
    (Join-Path $projectRoot '08_Backups'), (Join-Path $globalRoot '90_Archive\Blender_Project_Backups'))
function Get-SafeModels([string]$dir) {
    if (-not (Test-Path -LiteralPath $dir)) { return }
    $item = Get-Item -LiteralPath $dir -Force
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Inventory won't follow link: $dir" }
    foreach ($child in Get-ChildItem -LiteralPath $dir -Force) {
        if (($child.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Inventory won't follow link: $($child.FullName)" }
        if ($child.PSIsContainer) { Get-SafeModels $child.FullName }
        elseif ($child.Extension -eq '.blend') { $child }
    }
}
$resourceReport = Join-Path $projectRoot '06_Tests\accept_20261127_103930_808107\catalog_resources.json'
$catalogs = @(Get-Content -LiteralPath $resourceReport -Raw | ConvertFrom-Json)
$entries = @()
foreach ($root in $roots) {
    foreach ($file in @(Get-SafeModels $root)) {
        $relative = [IO.Path]::GetRelativePath($projectRoot, $file.FullName).Replace('\','/')
        $model = if ($file.Name.StartsWith('Tree_Japanese_01')) {'Tree_Japanese_01'} elseif ($file.Name.StartsWith('Shrub_Japanese_01')) {'Shrub_Japanese_01'} else {$file.BaseName}
        $kind = if ($model.StartsWith('Tree')) {'Trees'} else {'Shrubs'}
        $status = if ($relative.StartsWith('../../../90_Archive') -or $relative.Contains('PreMigration')) {'Migration backup; retain'} elseif ($relative.StartsWith('08_Backups')) {'Backup; retain'} elseif ($relative.StartsWith('output/')) {'Legacy compatibility original'} elseif ($file.Name.Contains('__catalog_')) {'Recommended catalog'} elseif ($file.Name.Contains('__validated_')) {'Exact validated output'} elseif ($file.BaseName.Contains('__')) {'Preserved historical/content variant'} else {'Retained canonical baseline; not latest by filename alone'}
        $version = if ($file.BaseName.Contains('__')) {($file.BaseName -split '__',2)[1]} else {'unsuffixed-baseline'}
        $script = if ($model -eq 'Tree_Japanese_01') {'01_Scripts/create_tree_japanese_01.py'} elseif ($model -eq 'Shrub_Japanese_01') {'01_Scripts/create_shrub_japanese_01.py; 01_Scripts/upgrade_shrub_geometry_nodes.py'} else {'Unknown legacy producer; not inferred'}
        $preview = $null
        $catalog = $catalogs | Where-Object { $_.catalog -eq $file.FullName } | Select-Object -First 1
        if ($catalog) {
            $resolved = [IO.Path]::GetFullPath((Join-Path $file.DirectoryName ($catalog.preview_relative.Substring(2))))
            $preview = [IO.Path]::GetRelativePath($projectRoot,$resolved).Replace('\','/')
        } elseif ($file.Name.Contains('__validated_')) {
            $candidate = Get-ChildItem -LiteralPath (Join-Path $projectRoot ('04_Renders/'+$kind)) -Filter ($model+'__validated_*.png') | Select-Object -First 1
            if ($candidate) { $preview=[IO.Path]::GetRelativePath($projectRoot,$candidate.FullName).Replace('\','/') }
        } elseif ($model -eq 'Shrub_Japanese_01') { $preview='04_Renders/Shrubs/Shrub_Japanese_01.png' }
        elseif ($model -eq 'Tree_Japanese_01') {
            $candidate=Get-ChildItem -LiteralPath (Join-Path $projectRoot '04_Renders/Trees') -Filter 'Tree_Japanese_01_diagnostic_*.png' | Select-Object -First 1
            if ($candidate) { $preview=[IO.Path]::GetRelativePath($projectRoot,$candidate.FullName).Replace('\','/') }
        }
        $entries += [pscustomobject]@{Model=$model;Location=$relative;Version=$version;Role=$status;
            Purpose= $(if($status -eq 'Recommended catalog'){'Preferred portable scene/browsing asset'}else{'Preserve provenance, baseline or evidence; not automatic promotion'});
            Generator=$script;Preview=$preview;PreviewAssociation=$(if($catalog -or $file.Name.Contains('__validated_')){'Mapped validated preview'}elseif($preview){'Related asset reference preview; not proof of identical historical geometry'}else{'No known preview'});
            Bytes=$file.Length;SHA256=(Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash}
    }
}
$report=[ordered]@{Date='2026-11-27';ProjectRoot=$projectRoot;NoGenerationTestsRun=$true;
    VersionPolicy='Catalog recommended; validated is exact evidence; preserve canonical, legacy and migration variants without renaming.';
    RegisteredLibraries=@(@{Name='User Library';Path=(Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Blender\Assets');Exists=$false},@{Name='Blender-Environment-Lab';Path=(Join-Path $globalRoot 'Blender-Environment-Lab');Exists=$false});
    IntendedLibraryPath=(Join-Path $projectRoot '02_Assets');PreferencesChanged=$false;Assets=$entries}
$doc=Join-Path $projectRoot '07_Documentation'
[IO.File]::WriteAllText((Join-Path $doc 'asset_index.json'),($report | ConvertTo-Json -Depth 8),(New-Object Text.UTF8Encoding($false)))
$lines=@('# Asset index — 2026-11-27','','Inventory only; no regeneration or renaming. Paths are relative to the project root.',
    'Catalog versions are recommended. Canonical filenames are retained baselines. Related historical previews do not certify identical geometry.',
    '', '| Model | Location | Version / role | Purpose | Generator | Preview |','|---|---|---|---|---|---|')
foreach($e in $entries) { $lines += '| '+$e.Model+' | `'+$e.Location+'` | '+$e.Version+' / '+$e.Role+' | '+$e.Purpose+' | `'+$e.Generator+'` | '+$(if($e.Preview){'`'+$e.Preview+'` ('+$e.PreviewAssociation+')'}else{'Unknown / unavailable'})+' |' }
$lines+=@('','Full SHA-256 and sizes are in asset_index.json. Duplicate hashes are retained deliberately.',
    '', '## Library registration', '', 'Both registered paths are missing. Preferences were inspected only, not saved.',
    'The intended library path is `'+$report.IntendedLibraryPath+'`. Registration repair requires separate explicit application-setting authorization.')
[IO.File]::WriteAllText((Join-Path $doc 'asset_index.md'),($lines -join "`n"),(New-Object Text.UTF8Encoding($false)))
Write-Output "INDEXED_MODELS=$($entries.Count)"
$entries | Group-Object Role | Select-Object Name,Count
