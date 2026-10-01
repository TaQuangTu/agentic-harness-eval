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
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OVERRIDES = os.path.join(HERE, "external")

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
}

# Whole trees, same rule. tools/ is how the two packs get built, including the
# list of what a client does not receive -- shipping it would hand them the
# subtraction itself.
EXTERNAL_EXCLUDE_TREES = {
    "tools/": "the pack build, and the record of what is withheld",
}


def is_external(rel):
    return (rel not in EXTERNAL_EXCLUDE
            and not any(rel.startswith(t) for t in EXTERNAL_EXCLUDE_TREES))

# A client cannot reach the private GitHub marketplace, so the one install
# line differs. Asserted rather than assumed: if the README is reworded and
# this stops matching, the build fails instead of shipping a client a URL
# that 404s for them.
_INSTALL_FROM = "```\n/plugin marketplace add Phoenix-DX/agentic-harness-eval\n"
_INSTALL_TO = (
    "Unpack this archive anywhere, then point Claude Code at the directory "
    "you unpacked it\ninto \u2014 the one holding "
    "`.claude-plugin/marketplace.json`:\n\n"
    "```\n/plugin marketplace add /path/to/agentic-harness-eval\n")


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


def build(name, out_dir, paths, transform=None, overrides=()):
    dest = os.path.join(out_dir, name)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    for rel in paths:
        target = os.path.join(dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(REPO, rel), target)
    for rel in overrides:
        shutil.copy2(os.path.join(OVERRIDES, rel), os.path.join(dest, rel))
    if transform:
        transform(dest, paths)
    archive = dest + ".zip"
    if os.path.exists(archive):
        os.remove(archive)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(dest):
            for f in files:
                full = os.path.join(base, f)
                z.write(full, os.path.join(
                    name, os.path.relpath(full, dest)))
    print("%-28s %4d files  %7.1f KB"
          % (os.path.basename(archive), len(paths) + len(overrides),
             os.path.getsize(archive) / 1024.0))
    return dest


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "dist")
    os.makedirs(out_dir, exist_ok=True)
    paths = tracked()

    build("agentic-harness-eval", out_dir, paths)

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

    build("ahe-external", out_dir, ext_paths, _transform, overrides)
    print("\nwithheld from the client pack:")
    for p, why in sorted(EXTERNAL_EXCLUDE.items()):
        print("  %-56s %s" % (p, why))
    for t, why in sorted(EXTERNAL_EXCLUDE_TREES.items()):
        print("  %-56s %s" % (t + "*", why))


if __name__ == "__main__":
    main()
