# Blender Environment Lab maintenance

- Scope work to this project. Never modify sibling projects, external migration backups or Git history. Do not commit/push without a request.
- Discover `.project-root` from `__file__`; import `01_Scripts/project_paths.py`. Never depend on shell cwd or hardcode a project drive path.
- Generation/maintenance scripts live in `01_Scripts`; read-only checks and acceptance runners in `06_Tests`. README remains at root.
- Models: `02_Assets`. Preview PNGs: `04_Renders/Trees` or `04_Renders/Shrubs`. Use unique asset-prefixed object/material names and metre-scale ground-centred origins.
- Preserve `output` as read-only compatibility input. Never overwrite existing models or migration backups. Same-name/different-content files require distinct hash/version suffixes. Preserve source backups in `08_Backups` before relocation.
- Use `paths.save_model` for exclusive saves; it disables optional blend thumbnails only during that operation and restores session preferences. Never call save_userpref or change Windows/global Blender configuration.
- Preserve shape, shaders, GN graph, controls and instances unless explicitly requested. Prefer shared leaf instances and avoid unnecessary realization.
- Run Blender background with `--python-exit-code 1`. Success requires exit 0, unfiltered log inspection, existing nonempty outputs, reopen checks and PNG inspection; errors in logs are failures even if exit code is zero.
- Run `06_Tests/accept_project.py` in Blender for isolated complete acceptance. It creates a unique run directory, launches the real scripts from an unrelated cwd, verifies GN functionality and compares original SHA-256. Classification is opt-in `-- --classify` and occurs only after successful acceptance.
- Set `BLENDER_LAB_RUN_DIR` only on child-process environments, strictly beneath `06_Tests`. Do not change global environment variables.
- Do not run historical one-shot runners blindly. Inspect their paths and overwrite behaviour first. Store full logs and JSON results, report limitations candidly.
- Follow applicable ancestor AGENTS.md policies for global classification; this project's specialized layout stays in place.
- Consult 07_Documentation/asset_index.json before choosing an asset version. Catalog copies are preferred for browsing; do not rename or delete retained baselines/validated/legacy versions.
- Update the asset index after authorized new asset generation or version classification. Do not repeat successful full generation for inventory/doc-only changes.
- Asset-library registration is user configuration: inspect and report stale paths, never silently save preferences to repair it.
- Maintain portable asset_catalog.json for Git and keep machine-specific asset_index files local. Update the explicit model/preview allowlist only for deliberate releases.
