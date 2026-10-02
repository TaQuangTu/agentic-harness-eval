"""Builds the two distributions: the internal pack and the client pack.

Both were assembled by hand once, and the result was the defect this repo
exists to resent -- the gap map documenting two canvas defects shipped only
internally, while the canvas carrying them shipped to clients. "We know about
it" travelled with the copy that did not need the warning.

So the client pack is defined as a *subtraction* from the repo rather than as
a second tree somebody keeps in step. Three rules make that safe:

**The file list comes from `git ls-files`.** Not a filesystem walk. A content
pack, a run record, a built report and a design record are all gitignored
precisely because they are client material, and a walk would sweep them into
an archive bound for a different client.

**Every exclusion is named with a reason.** A file is internal because of what
it says, not because somebody forgot to copy it.

**Links into excluded files fail the build.** The root README is shared, so a
new link to the gap map would ship a client a table of contents pointing at a
file we deliberately withheld. verify.py already holds the repo to that; this
holds the subtraction to it too.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OVERRIDES = os.path.join(HERE, "external")
PLUGIN_DIR = "plugins/agentic-harness-eval/"

# The archives are named for the *route*, not the audience. They used to be
# named -internal, -client and -plugin, which reads as though -client is the
# one to give a client -- and the first person to do that uploaded it to the
# desktop app, which rejected it for having no manifest at its root. The name
# was right about who it was for and silent about what to do with it, and the
# thing it is silent about is the only thing the uploader cares about. Both
# client-facing archives carry the same files; only the shape differs.
PACK_UPLOAD = "agentic-harness-eval-desktop-upload"     # plugin archive
PACK_TERMINAL = "agentic-harness-eval-terminal-install"  # marketplace archive
PACK_INTERNAL = "agentic-harness-eval-internal"          # never send this one

# Internal-only, and why. The rationale behind the instrument is how PhoenixDX
# sells and defends it; the instrument itself is what a client runs.
EXTERNAL_EXCLUDE = {
    "docs/vnext/gap-map.md":
        "names unfixed defects in the canvas and what we intend to do about "
        "them -- our working position, not a client deliverable",
    "docs/vnext/decisions.md":
        "open decisions that belong to named PhoenixDX people",
    "docs/vnext/changelog.md":
        "the internal work-package history",
    "docs/vnext/research/PDX_Agentic_Harness_vNext_Build_Brief.md":
        "the methodology brief the instrument was built from",
    "CONTRIBUTING.md":
        "describes the client pack as a subtraction with a named list of "
        "withheld files -- a recipient should not be told there is a list",
}

# Whole trees, same rule. tools/ is how the two packs get built, including the
# list of what a client does not receive -- shipping it would hand them the
# subtraction itself.
EXTERNAL_EXCLUDE_TREES = {
    "tools/": "the pack build, and the record of what is withheld",
    ".github/": "CI and issue forms for developing the instrument, which do "
                "nothing for someone running it",
}


def is_external(rel):
    return (rel not in EXTERNAL_EXCLUDE
            and not any(rel.startswith(t) for t in EXTERNAL_EXCLUDE_TREES))

# A client cannot reach the private GitHub marketplace, so the marketplace
# argument differs: they add the unpacked folder itself. Asserted rather than
# assumed -- if the README is reworded and this stops matching, the build fails
# instead of shipping a client a URL that 404s for them.
#
# Everything else about the install is deliberately identical, including the
# warning not to run it inside a session. The first client to test this pasted
# both slash commands at once, `/plugin marketplace add` opened its dialog and
# read the second line as the answer, and the install failed on a message about
# GitHub shorthand that had nothing to do with what they had done wrong.
_INSTALL_FROM = (
    "In an ordinary terminal \u2014 **not** inside a Claude Code session "
    "\u2014 paste this one line:\n\n"
    "```\nclaude plugin marketplace add Phoenix-DX/agentic-harness-eval && "
    "claude plugin install agentic-harness-eval@phoenixdx-agentic-plugins\n")
_INSTALL_TO = (
    "Unpack the archive anywhere. It expands to a folder called "
    "`agentic-harness-eval`\n\u2014 the one holding "
    "`.claude-plugin/marketplace.json`. In an ordinary terminal \u2014 **not**"
    "\ninside a Claude Code session \u2014 `cd` into that folder and paste "
    "this one line:\n\n"
    "```\nclaude plugin marketplace add ./ && "
    "claude plugin install agentic-harness-eval@phoenixdx-agentic-plugins\n")


def tracked():
    out = subprocess.run(["git", "ls-files"], cwd=REPO, check=True,
                         capture_output=True, text=True).stdout
    return sorted(p for p in out.splitlines() if p)


def external_readme(text):
    if _INSTALL_FROM not in text:
        raise SystemExit(
            "the README's install block no longer matches what this script "
            "rewrites for clients. A client cannot install from the private "
            "marketplace, so fix the pattern in tools/make_packs.py rather "
            "than shipping the GitHub line.")
    # The README tells a desktop user which archive to upload, by name. If that
    # name is not one this script emits, the instruction is worse than absent:
    # it is confidently wrong, and the only feedback is a rejected upload with
    # a message about a manifest, which names the symptom and not the cause.
    # This is how the filenames and the page drifted apart the first time.
    if PACK_UPLOAD + ".zip" not in text:
        raise SystemExit(
            "the README does not name %s.zip, which is the archive the desktop "
            "uploader accepts. Either this script renamed it or the README "
            "names an archive nobody builds -- a reader following that page "
            "uploads the wrong file and is told only that a manifest is "
            "missing." % PACK_UPLOAD)
    return text.replace(_INSTALL_FROM, _INSTALL_TO, 1)


def check_no_links_into_excluded(paths, dest):
    """A shared page must not point a client at a file we withheld."""
    broken = []
    for rel in paths:
        if not rel.endswith(".md"):
            continue
        with open(os.path.join(dest, rel), encoding="utf-8") as h:
            body = h.read()
        for target in re.findall(r"\]\(([^)#:\s]+)[^)]*\)", body):
            if target.startswith(("#", "/", "http")):
                continue
            resolved = os.path.normpath(
                os.path.join(os.path.dirname(rel), target)).replace("\\", "/")
            if resolved in EXTERNAL_EXCLUDE:
                broken.append("%s -> %s" % (rel, resolved))
    if broken:
        raise SystemExit(
            "the client pack links to files it does not contain:\n  "
            + "\n  ".join(broken)
            + "\nEither ship the file or stop linking to it. A table of "
              "contents pointing at a withheld page reads as a broken repo.")


def build(name, out_dir, paths, transform=None, overrides=(), root=None,
          strip=""):
    """`name` distinguishes the two archives; `root` is the folder a recipient
    ends up with after unpacking.

    They differ on purpose. The README tells a client to point Claude Code at
    the directory holding `.claude-plugin/marketplace.json` and shows the path
    ending `agentic-harness-eval` -- so that is what unpacking has to produce.
    An archive that expands to `ahe-external/` makes the first instruction in
    the document wrong, which is a poor first thirty seconds for an instrument
    whose whole claim is that it does not contradict itself.

    The staging tree is built in a temp directory and deleted. An earlier
    version staged beside the archives, and the first person to test the client
    pack opened Claude Code in the *staging* copy rather than unpacking the zip
    -- which also meant the build could not re-run while their session held the
    directory open. Only the zips belong in the output folder.

    `strip` drops a leading path from every entry, which is how the plugin
    archive gets `.claude-plugin/plugin.json` at its own root rather than six
    directories down. `root=""` then leaves it at the top of the zip, because
    that archive is read by a program, not unpacked by a person.
    """
    root = name if root is None else root
    stage = tempfile.mkdtemp(prefix="ahe-pack-")
    dest = os.path.join(stage, name)
    try:
        for rel in paths:
            target = os.path.join(dest, rel[len(strip):] if strip else rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(os.path.join(REPO, rel), target)
        for rel in overrides:
            shutil.copy2(os.path.join(OVERRIDES, rel), os.path.join(dest, rel))
        if transform:
            transform(dest, paths)
        archive = os.path.join(out_dir, name + ".zip")
        if os.path.exists(archive):
            os.remove(archive)
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for base, _, files in os.walk(dest):
                for f in files:
                    full = os.path.join(base, f)
                    z.write(full, os.path.join(
                        root, os.path.relpath(full, dest)))
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    print("%-36s %4d files  %7.1f KB"
          % (os.path.basename(archive), len(paths) + len(overrides),
             os.path.getsize(archive) / 1024.0))
    return archive


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "dist")
    os.makedirs(out_dir, exist_ok=True)
    paths = tracked()

    build(PACK_INTERNAL, out_dir, paths, root="agentic-harness-eval")

    # An exclusion that matches nothing is the dangerous kind: it reads as a
    # file being withheld while the file ships under its real name.
    stale = [p for p in EXTERNAL_EXCLUDE if p not in paths]
    if stale:
        raise SystemExit(
            "these exclusions match no tracked file, so they are withholding "
            "nothing: %s" % ", ".join(sorted(stale)))
    ext_paths = [p for p in paths if is_external(p)]
    overrides = [os.path.relpath(os.path.join(b, f), OVERRIDES).replace(
                     "\\", "/")
                 for b, _, fs in os.walk(OVERRIDES) for f in fs]

    def _transform(dest, kept):
        readme = os.path.join(dest, "README.md")
        with open(readme, encoding="utf-8") as h:
            body = h.read()
        with open(readme, "w", encoding="utf-8", newline="") as h:
            h.write(external_readme(body))
        check_no_links_into_excluded(kept, dest)

    build(PACK_TERMINAL, out_dir, ext_paths, _transform,
          overrides, root="agentic-harness-eval")

    # The third archive exists because the desktop app has its own front door:
    # Settings -> Plugins -> Upload local plugin, which takes a .zip and needs
    # no terminal at all. It wants a *plugin* archive -- `.claude-plugin/
    # plugin.json` at the root -- and the two packs above are *marketplace*
    # archives, so uploading one is rejected with "missing .claude-plugin/
    # plugin.json". Same tree, re-rooted: nothing here is a second copy of the
    # plugin, it is the same tracked files with the prefix taken off.
    plug = [p for p in ext_paths if p.startswith(PLUGIN_DIR)]
    if not any(p.endswith(".claude-plugin/plugin.json") for p in plug):
        raise SystemExit(
            "no plugin manifest under %s, so the uploadable archive would be "
            "rejected by the desktop app for the exact reason it exists to "
            "fix." % PLUGIN_DIR)
    build(PACK_UPLOAD, out_dir, plug, root="", strip=PLUGIN_DIR)

    print("\nwithheld from the client pack:")
    for p, why in sorted(EXTERNAL_EXCLUDE.items()):
        print("  %-56s %s" % (p, why))
    for t, why in sorted(EXTERNAL_EXCLUDE_TREES.items()):
        print("  %-56s %s" % (t + "*", why))


if __name__ == "__main__":
    main()
