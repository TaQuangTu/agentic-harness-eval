"""What the engine requires of a content pack, derived from the engine itself.

A content pack is a directory of plain Python modules the engine imports by
name. There is no registry and no declared interface, which is cheap to write
and easy to rot: a new `deck_text.PLATFORM_FRAME` read added to gen_deck.py is
invisible to content-template until someone copies the template and the build
dies on `AttributeError` at one name, fixes that one, and dies on the next.
Nine names had rotted out of content-template that way.

So the required-name list is not written down. It is read out of the engine's
own source by walking the AST for `<module>.<NAME>` attribute reads on the
modules the engine imports from the content pack. The list therefore exists in
exactly one place -- the code that does the reading -- and adding a read adds a
requirement automatically.

check() reports EVERY missing name at once and names the module each belongs
to, because the failure this replaces was one AttributeError per build.
"""
import ast
import os

import config

# The modules the engine imports out of the content pack. A name here is a file
# the pack must provide; the attributes are discovered.
CONTENT_MODULES = (
    "actions",
    "brand",
    "candid",
    "deck_text",
    "diagram_data",
    "registers",
    "sweep",
)

# Attribute reads the engine makes that are not content-pack requirements:
# dunders, and anything Python itself puts on a module.
_IGNORE = ("__",)


def required():
    """{module: sorted[name]} -- every content-pack attribute the engine reads."""
    want = {m: set() for m in CONTENT_MODULES}
    for filename in sorted(os.listdir(config.ENGINE_DIR)):
        if not filename.endswith(".py"):
            continue
        path = os.path.join(config.ENGINE_DIR, filename)
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename)

        # Local alias -> content module, e.g. `import gen_report as gen` is not
        # one of ours but `import brand` and `import sweep as sw` are.
        alias = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for item in node.names:
                    if item.name in want:
                        alias[item.asname or item.name] = item.name

        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in alias
                    and not node.attr.startswith(_IGNORE)):
                want[alias[node.value.id]].add(node.attr)

    return {m: sorted(names) for m, names in want.items() if names}


def missing():
    """[(module, name)] the content pack on sys.path does not provide."""
    gaps = []
    for module_name, names in sorted(required().items()):
        try:
            module = __import__(module_name)
        except ImportError:
            gaps.append((module_name, "<the whole module>"))
            continue
        for name in names:
            if not hasattr(module, name):
                gaps.append((module_name, name))
    return gaps


def check():
    """Fail the build naming every gap, before any artefact is written."""
    gaps = missing()
    if not gaps:
        return
    lines = ["the content pack at %s does not satisfy the engine's contract."
             % config.CONTENT_DIR,
             "",
             "Missing (%d):" % len(gaps)]
    lines += ["    %-14s %s" % (module, name) for module, name in gaps]
    lines += [
        "",
        "Every name above is read by the engine at build time. Add it to the",
        "content pack -- content-template/ carries a placeholder for each with",
        "the shape the engine expects. Do not delete the engine's read to make",
        "the build pass: the frame it feeds then renders empty and nobody sees",
        "that in a 60-slide deck.",
    ]
    raise SystemExit("\n".join(lines))
