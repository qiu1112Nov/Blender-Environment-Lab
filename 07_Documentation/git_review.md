# Git review — 2026-11-27

No commits, pushes, fetches, branch changes or history rewrites were performed.
Local branch main tracks origin/main at 7775fe0 (Initial commit). Remote:
https://github.com/qiu1112Nov/Blender-Environment-Lab.git . Remote state is based
on locally cached refs; no claim is made that the server was contacted.

## Candidate commit content

- .project-root, .gitignore, .gitattributes, AGENTS.md and README.md.
- Four formal Python modules in 01_Scripts (generators, upgrade and path manager).
- Verification/acceptance/diagnostic/catalog/index-maintenance scripts in 06_Tests,
  plus the path-refactor static summary (no machine paths).
- This review, thumbnail diagnosis and portable asset_catalog.md/json.
- Exactly two explicitly allowlisted catalog blend files and their two matching
  preview PNGs. These are curated publishable model versions, not every generated
  variant. The catalog marks which other inventory entries remain local only.

Curated files total approximately 12.2 MB (two blends ~9.1 MB plus two previews
~3.1 MB). They use ordinary Git binary storage for this small initial release;
no Git LFS filters or server requirements were silently introduced. .gitattributes
marks these files binary and normalizes source/document line endings.

## Excluded but preserved

- 02_Assets: all non-allowlisted canonical, validated and historic variants.
- 04_Renders: other previews and diagnostic/generated views.
- output, 08_Backups, isolated accept_* and thumbnail_probe_* results: legacy
  originals, migration evidence and backups; none are deleted.
- Full local asset_index, engineering/closing inventories, historical run JSON/logs
  and local integrity manifests: contain machine paths or duplicated local evidence.
- Python caches, Blender backup suffixes, editor/OS temporary files and local
  credentials/configuration patterns. No blanket *.blend ignore rule is used.

## Security and portability

Curated text candidates were checked for private-key blocks, credential/token
patterns and personal absolute paths. No real credentials were identified. Public
GitHub/source-document URLs and schematic environment-variable names are not secrets.
README uses a caller-supplied BLENDER_EXE and a repository-relative test script.
The portable catalog contains relative paths only; full private-path inventories
remain untouched and local. The index-maintenance script derives user paths instead
of hardcoding a username.

Both curated blends were read-only inspected: no linked libraries, external image
references or embedded text blocks, and their preview destinations are relative
paths to the two included PNGs. This is a scoped review, not a guarantee that any
future asset is safe to upload. No auth/session stores were accessed.

## Backup and future releases

Keep three copies across at least two storage media, with one offline/off-site.
Back up formal models, original output, pre-migration snapshots and their SHA-256
manifests. Periodically verify restore/readability without overwriting originals.
Git source history and .gitignore are not backups; a local second folder alone
does not protect against disk failure. The binary catalog in this candidate commit
becomes remote protection only after an explicitly authorized commit/push.

For growing asset revisions, choose Git LFS or versioned external asset storage
before adding many binary iterations, retain content hashes/provenance in the
catalog, and document restoration locations. Do not silently migrate existing
Git history to LFS. Licensing/provenance for Nature_Assets is unknown, so it remains
local and is not included as a curated release.

Known Blender-native thumbnail issue and stale library registrations remain as
previously documented; neither requires repeating modelling/rendering tests for
this Git review. Assets and backups are checked by file hashes rather than rebuilt.

## Final review results

- 25 files staged: 5 root policy/config/docs files, 4 formal Python modules,
  8 test/index-maintenance/static-summary files, 4 technical/catalog documents,
  2 curated blends and 2 matching preview PNGs.
- Staged-text credential-pattern and personal-absolute-path findings: zero.
  The four binary candidates also had zero ASCII Windows user-path markers;
  this supplements, rather than replaces, the read-only Blender reference review.
- 33 protected model/render/backup/legacy files checked: SHA-256 unchanged.
- PowerShell index-maintenance parser errors: zero. Git cached whitespace check: pass.
- HEAD remains 7775fe0f0164f525b39b75c26b030abb209ec4e1 on main. No fetch,
  commit or push; locally cached origin/main equals HEAD.
- No full generation/rendering tests repeated, model saves, backup deletion or
  unrelated-project operations. No licensing claim is made for unknown legacy assets.
- Local detailed integrity manifest: 06_Tests/git_review_integrity_before.local.json
  (excluded from Git). Existing host-specific evidence remains intact locally.
