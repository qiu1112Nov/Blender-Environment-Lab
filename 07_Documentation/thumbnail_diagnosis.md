# Blender 5.1.2 Windows thumbnail failure

Observed on this host in isolated minimal saves: AUTO produced a malformed relative
`.thumbnails/large/...png.png` path and an OpenImageIO ERROR, even though save returned
exit 0 and created a blend. A child-only XDG_CACHE_HOME did not help. NONE produced
a saved blend and no error. Raw logs are in 06_Tests/thumbnail_probe_20261127_103455.

Native API probes: SHGetFolderPathW(CSIDL_LOCAL_APPDATA) succeeded, matching the
ASCII LOCALAPPDATA environment path. SHGetSpecialFolderPathW(CSIDL_PROFILE)
returned FALSE with an empty zero-initialized test buffer. TEMP/TMP and user config
paths were readable; successful saved blends and PNGs establish project output
write access. The failure precedes successful cache-directory resolution rather
than demonstrating a denial on the intended project PNG directory.

Blender v5.1.2 authoritative source:
https://raw.githubusercontent.com/blender/blender/v5.1.2/source/blender/imbuf/intern/thumbs.cc
get_thumb_dir declares an uninitialized wchar_t buffer and calls
SHGetSpecialFolderPathW(CSIDL_PROFILE) without checking its result, then converts
the buffer to UTF-8. This explains varying garbage prefixes. Windows ignores the
freedesktop XDG_CACHE_HOME branch. The `.png.png` is an internal thumbnail temporary
filename, not the project's render filename. Its presence alone is not proof of a
project suffix bug. No claim is made about why Windows denies profile resolution
in this process environment, nor is the Blender executable patched.

Project remediation: paths.save_model refuses existing targets and changes
file_preview_type to NONE only around save_as_mainfile, restoring the prior value
in finally. It does not save preferences or filter errors. Explicit Cycles preview
rendering, node graph, leaf instances and geometry algorithms are unchanged.
The optional cache side effect is removed from the core save path. Upstream native
API failure remains; GUI/third-party thumbnail requests outside this helper can
still hit it.
