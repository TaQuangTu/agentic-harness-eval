"""Where the content pack, the run record and the output directory are.

Three settings, each resolvable three ways, in this order:

    --content DIR   CONTENT_DIR   ./content
    --run FILE      RUN_FILE      <content>/run.json
    --out DIR       OUT_DIR       ./out

Importing this module puts the content pack and the engine on sys.path, which
is the whole of the plugin mechanism: a content pack is a directory of Python
modules the engine imports by name. There is no registry and no plugin API.
"""
import os
import sys

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))


def _flag(name):
    argv = sys.argv[1:]
    for i, arg in enumerate(argv):
        if arg == name and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith(name + "="):
            return arg.split("=", 1)[1]
    return None


def _resolve(flag, env, default):
    return os.path.abspath(_flag(flag) or os.environ.get(env) or default)


CONTENT_DIR = _resolve("--content", "CONTENT_DIR", "content")
OUT_DIR = _resolve("--out", "OUT_DIR", "out")
RUN_FILE = _resolve("--run", "RUN_FILE", os.path.join(CONTENT_DIR, "run.json"))

if not os.path.isdir(CONTENT_DIR):
    raise SystemExit("content pack not found: %s" % CONTENT_DIR)
if not os.path.isfile(RUN_FILE):
    raise SystemExit("run record not found: %s" % RUN_FILE)

# The content pack is imported by module name, so it goes on the path ahead of
# the engine. Nothing else about it is special.
for _d in (ENGINE_DIR, CONTENT_DIR):
    if _d not in sys.path:
        sys.path.insert(0, _d)


def content_path(name):
    """A file inside the content pack. Absolute names are returned untouched."""
    return name if os.path.isabs(name) else os.path.join(CONTENT_DIR, name)


def out_path(name):
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    return os.path.join(OUT_DIR, name)
