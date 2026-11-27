# Blender-Environment-Lab

Blender 5.1.2 procedural environment assets. Python + background CLI; no MCP required.

## Layout

- `01_Scripts`: generators, GN maintenance, and the sole path authority `project_paths.py`.
- `02_Assets`: classified models. Different-content duplicates retain hash/version suffixes.
- `04_Renders/Trees`, `04_Renders/Shrubs`: previews.
- `06_Tests`: isolated acceptance, diagnostics, logs and JSON reports.
- `07_Documentation`: root-cause notes and maintenance reports.
- `08_Backups`: source snapshots; never remove migration backups.
- `output`: preserved read-only legacy compatibility input.

## Run safely

From any working directory, run the acceptance script using the absolute script path:

```powershell
# From the repository root; BLENDER_EXE points to the installed executable.
& $env:BLENDER_EXE --background --factory-startup --python-exit-code 1 --python (Resolve-Path './06_Tests/accept_project.py')
```

Each invocation creates a unique `06_Tests/accept_*` sandbox, with isolated
`02_Assets` and `04_Renders`. It runs both real generators, reopens both models,
decodes five PNG previews, tests GN controls and compares original SHA-256.
All subprocess logs are preserved without filtering; ERROR or nonzero exit fails.
`-- --classify` explicitly enables non-overwriting classification after success.
On already-classified projects the scripts stay in place. Historical one-shot
`run_generation_acceptance.py` is retained as evidence; use `accept_project.py`.

Generators refuse existing model destinations. For repeat generation use the
isolated acceptance runner, not an overwrite of an existing canonical asset.
`model_input` prefers the isolated run's model, then formal assets, then legacy
output. `BLENDER_LAB_RUN_DIR` is a child-process-only override constrained to
`06_Tests`. Never change machine/global environment to run this project.

## Thumbnail remediation

`paths.save_model` temporarily selects `file_preview_type=NONE` only around
the save, restoring it afterwards. It never writes user preferences. Cycles PNG
renders are separate and unchanged. See `07_Documentation/thumbnail_diagnosis.md`.
The upstream Windows profile lookup bug remains outside this project's helper.

## Versions and resources

`__validated_<hash>` copies preserve exact tested output. `__catalog_<hash>`
versions additionally point to the classified PNG using a relative render path.
Use catalog versions for portable browsing. Original and legacy models are not
rewritten. Resource validation rejects missing external images or linked libraries
that have not been migrated explicitly. Geometry, shaders and GN design remain
unchanged. Generated variants/backups are gitignored but kept on disk. Two
explicitly selected catalog models and their matching previews are versioned;
see `07_Documentation/asset_catalog.json` and `git_review.md`.

No commits or pushes are made automatically. Review `git status --short` before
deciding which source, documentation and test files to submit.

## Asset index and closing maintenance

Use the portable versioned `07_Documentation/asset_catalog.md` and `asset_catalog.json`.
The local-only `07_Documentation/asset_index.md` and `asset_index.json` retain every classified,
legacy and migration-backup model: role/version, recommended catalog, generation
script and preview. Existing names remain unchanged; the index is authoritative
about which version to use. `__catalog_<hash>` is recommended for scene browsing;
`__validated_<hash>` preserves exact generated evidence; unsuffixed pre-existing
files are retained baselines and are not silently promoted.

The Blender registered-library paths were checked on 2026-11-27 without saving
preferences: both the old project registration and User Library path are missing.
The intended project asset directory is `02_Assets` under this project. See the
closing inventory report for exact paths. User-level registration was not changed.

Closing inventory/documentation changes do not require rerunning the passed full
generation tests. Preserve both successful acceptance runs and all migration backups.
