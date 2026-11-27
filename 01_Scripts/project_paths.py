from pathlib import Path

def find_project_root(start):
    """Resolve from a file/directory, never from the process working directory."""
    location = Path(start).resolve()
    directory = location if location.is_dir() else location.parent
    for candidate in (directory, *directory.parents):
        if (candidate / '.project-root').is_file():
            return candidate
    raise RuntimeError(f'No .project-root found above {location}')


PROJECT_ROOT = find_project_root(__file__)

# Protect against incorrect project locations.
ROOT_MARKER = PROJECT_ROOT / ".project-root"

if not ROOT_MARKER.is_file():
    raise RuntimeError(
        f"Invalid project root: {PROJECT_ROOT}"
    )

# Centralized project directories.
SCRIPTS_DIR = PROJECT_ROOT / "01_Scripts"
ASSETS_DIR = PROJECT_ROOT / "02_Assets"
TEXTURES_DIR = PROJECT_ROOT / "03_Textures"
RENDERS_DIR = PROJECT_ROOT / "04_Renders"
REFERENCES_DIR = PROJECT_ROOT / "05_References"
TESTS_DIR = PROJECT_ROOT / "06_Tests"
DOCUMENTATION_DIR = PROJECT_ROOT / "07_Documentation"
BACKUPS_DIR = PROJECT_ROOT / "08_Backups"
ARCHIVE_DIR = PROJECT_ROOT / "99_Archive"

# Preserve access to existing files during migration.
LEGACY_OUTPUT_DIR = PROJECT_ROOT / "output"
TREE_RENDERS_DIR = RENDERS_DIR / 'Trees'
SHRUB_RENDERS_DIR = RENDERS_DIR / 'Shrubs'
import os
FORMAL_ASSETS_DIR = ASSETS_DIR
if os.environ.get('BLENDER_LAB_RUN_DIR'):
    RUN_DIR = Path(os.environ['BLENDER_LAB_RUN_DIR']).resolve()
    if not RUN_DIR.is_relative_to(TESTS_DIR.resolve()):
        raise RuntimeError('Isolated runs must remain inside 06_Tests')
    ASSETS_DIR = RUN_DIR / '02_Assets'
    RENDERS_DIR = RUN_DIR / '04_Renders'
    TREE_RENDERS_DIR = RENDERS_DIR / 'Trees'
    SHRUB_RENDERS_DIR = RENDERS_DIR / 'Shrubs'


def save_model(filepath):
    """Exclusive output; optional thumbnail disabled only during this save."""
    import bpy
    target = Path(filepath).resolve()
    if target.exists():
        raise FileExistsError(f'Refusing to overwrite: {target}')
    if not target.is_relative_to(ASSETS_DIR.resolve()):
        raise ValueError(f'Model save outside asset directory: {target}')
    previous = bpy.context.preferences.filepaths.file_preview_type
    try:
        bpy.context.preferences.filepaths.file_preview_type = 'NONE'
        return bpy.ops.wm.save_as_mainfile(filepath=str(target))
    finally:
        bpy.context.preferences.filepaths.file_preview_type = previous


def model_input(name):
    """Prefer migrated assets; legacy files are read-only fallback inputs."""
    for p in (asset_path(name), FORMAL_ASSETS_DIR / name, legacy_output_path(name)):
        if p.is_file():
            return p
    return asset_path(name)


def _prefer_existing(primary, fallback):
    return primary if primary.is_file() or not fallback.is_file() else fallback


def script_path(name):
    """Support scripts in 01_Scripts and the existing root-level layout."""
    for p in (SCRIPTS_DIR / name, TESTS_DIR / name, PROJECT_ROOT / name):
        if p.is_file():
            return p
    return SCRIPTS_DIR / name


def render_dir(category):
    return {'Trees': TREE_RENDERS_DIR, 'Shrubs': SHRUB_RENDERS_DIR}[category]


def prepare_asset_dirs(category):
    """Called by generation paths only, never on module import."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    render_dir(category).mkdir(parents=True, exist_ok=True)


def ensure_project_dirs():
    """Create standard project directories when explicitly requested."""
    directories = (
        SCRIPTS_DIR,
        ASSETS_DIR,
        TEXTURES_DIR,
        RENDERS_DIR,
        REFERENCES_DIR,
        TESTS_DIR,
        DOCUMENTATION_DIR,
        BACKUPS_DIR,
        ARCHIVE_DIR,
    )

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


def asset_path(*parts):
    return ASSETS_DIR.joinpath(*parts)


def render_path(*parts):
    return RENDERS_DIR.joinpath(*parts)


def legacy_output_path(*parts):
    return LEGACY_OUTPUT_DIR.joinpath(*parts)


if __name__ == "__main__":
    print("PROJECT PATH SYSTEM: OK")
    print(f"Project root: {PROJECT_ROOT}")

    for name in (
        "SCRIPTS_DIR",
        "ASSETS_DIR",
        "TEXTURES_DIR",
        "RENDERS_DIR",
        "REFERENCES_DIR",
        "TESTS_DIR",
        "DOCUMENTATION_DIR",
        "BACKUPS_DIR",
        "ARCHIVE_DIR",
        "LEGACY_OUTPUT_DIR",
    ):
        print(f"{name}: {globals()[name]}")
