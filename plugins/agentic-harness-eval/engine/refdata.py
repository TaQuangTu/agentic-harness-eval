"""Reference data: dated facts about the world, held outside the code.

The brief's Principle P7 is that the field changes monthly, so every criterion,
statistic, retirement date and regulatory commencement carries an `as_of` and a
source. The reason that has to be *data* and not constants is the failure mode
it prevents: a threshold written into a function is a fact nobody can date, and
a consultancy whose instrument quietly cites last year's law is in a worse
position than one that cites none.

So every file under `engine/reference/` carries three fields and this loader
refuses to return one that does not:

    as_of         the date the contents were last checked against the source
    source_refs   where the contents came from, as keys or URLs
    verification  verified | secondary | unverified -- how hard that check was

`verification` exists because "we read the primary source" and "a vendor blog
said so" are different claims and the difference should survive into the
report. `unverified` is allowed. Pretending is not.

Reference data is engine-level and client-agnostic by the content boundary
rule: nothing here may name a client, a solution or an engagement.

The brief specifies YAML. This uses JSON, because the engine builds with
nothing installed but `python-docx` and adding a parser to read files the
engine reads on every build would cost that property for a syntax preference.
"""
import datetime
import json
import os

REFERENCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "reference")

# The set is versioned as a whole, so a re-render months later scores against
# the same facts the assessment was scored against. A run record names the
# version it used; VC-18 checks it exists.
VERSION = "2026.09"

VERIFICATION_VALUES = ("verified", "secondary", "unverified")
_REQUIRED = ("as_of", "source_refs", "verification")

# Warn at twelve months, and at six for platform facts, which move faster than
# standards do. Both are the brief's inferred values (HD-7), held here rather
# than in a function so that changing them is a data edit.
STALE_DAYS = 365
STALE_DAYS_PLATFORM = 183
PLATFORM_FILES = ("framework_defaults", "lifecycle")

_CACHE = {}


def _parse_date(text, where):
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        raise SystemExit("%s: as_of is not an ISO date: %r" % (where, text))


def load(name):
    """One reference file, validated. `name` has no extension."""
    if name in _CACHE:
        return _CACHE[name]
    path = os.path.join(REFERENCE_DIR, name + ".json")
    if not os.path.isfile(path):
        raise SystemExit("reference data not found: %s" % path)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    missing = [k for k in _REQUIRED if not data.get(k)]
    if missing:
        raise SystemExit(
            "reference/%s.json is missing %s. Every reference file states when "
            "it was last checked, against what, and how hard that check was. A "
            "fact with no date is a fact nobody can retire."
            % (name, " and ".join(missing)))
    if data["verification"] not in VERIFICATION_VALUES:
        raise SystemExit(
            "reference/%s.json: verification is %r, not one of %s"
            % (name, data["verification"], ", ".join(VERIFICATION_VALUES)))
    _parse_date(data["as_of"], "reference/%s.json" % name)
    _CACHE[name] = data
    return data


def names():
    """Every reference file present, without extensions."""
    if not os.path.isdir(REFERENCE_DIR):
        return []
    return sorted(f[:-5] for f in os.listdir(REFERENCE_DIR)
                  if f.endswith(".json"))


def stale(as_at):
    """Files whose `as_of` is older than their window at `as_at`.

    `as_at` is the run's `report_date`, never the build machine's clock: a
    re-render of last quarter's assessment must not start reporting this
    quarter's staleness.
    """
    out = []
    for name in names():
        data = load(name)
        age = (as_at - _parse_date(data["as_of"], name)).days
        window = (STALE_DAYS_PLATFORM if name in PLATFORM_FILES
                  else STALE_DAYS)
        if age > window:
            out.append((name, data["as_of"], age, window))
    return out
