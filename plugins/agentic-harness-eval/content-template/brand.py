"""Everything cosmetic and everything naming this engagement.

Read by engine/gen_deck.py, engine/gen_report.py and engine/build_docx.py.
Nothing here is measured; nothing here may state a finding, a level or a count.

BRAND is emitted straight into the deck stylesheet as custom properties, so the
token names are a contract with engine/deck_theme.py: keep all eleven.
"""

# The firm producing the report. Appears in every "<vendor> Recommendation"
# heading in the report and in the deck's complexity legend.
VENDOR = "Your Firm"
# The instrument. Leave as-is unless the engagement is branded differently.
TITLE = "Agentic Solution Health Check"
# The thing assessed: "<system name> - <one-line description>".
SUBJECT = "SYSTEM - what it does"
# Just the system name. SUBJECT belongs on a title block; mid-sentence its
# descriptive half turns the prose into a caption, so the ledes use this.
SUBJECT_SHORT = "SYSTEM"
# The organisation the report is written for.
CLIENT = "Client Name"
# Deck title-slide eyebrow.
KICKER = "Your Firm \u00b7 Independent Assessment"
# Deck footer, every slide.
FOOTMARK = "Your Firm \u00b7 Independent Assessment \u00b7 Commercial in Confidence"
VERSION_LABEL = "version 0.1 Draft"
CONFIDENTIALITY = "Commercial in Confidence"

# Output file names, without extension. The report is written as .md and .docx,
# the deck as .html, into the output directory.
REPORT_BASENAME = "SYSTEM_Agentic_Solution_Review_Report"
DECK_BASENAME = "SYSTEM_Health_Check"

# The Word template the report is poured into. A bare name is resolved inside
# the content pack; an absolute path is used as given.
DOCX_TEMPLATE = "report_template.docx"
# Headings that take the template's Title style rather than Heading 1. These
# must match the first lines of narrative.md exactly.
DOCX_TITLE_LINES = ("INDEPENDENT ASSESSMENT", "Agentic Solution Review Report")

# Eleven tokens, all required. Replace the values with the palette of the
# engagement; do not rename or drop a key.
BRAND = [
    ("--navy", "#051327"),      # headings, dark panels
    ("--red", "#D81F26"),       # gates, Critical, emphasis
    ("--slate", "#3F4F67"),     # body text
    ("--grey", "#F3F3F3"),      # neutral panel fill
    ("--foot", "#9E9E9E"),      # secondary / eyebrow text
    ("--line", "#D9DFE6"),      # rules and borders (== build_docx.py BORDER)
    ("--link", "#3574E3"),      # links, interactive accents
    ("--lblue", "#8CC6ED"),     # accent on dark
    ("--bluefill", "#EEF8FF"),  # tinted panel
    ("--redfill", "#FFF0F1"),   # gate / critical panel tint
    ("--green", "#2C8C6A"),     # at-the-bar / pass
]
# The severity ramp is not a set of new brand colours. It is one emphasis colour
# and one body colour at reducing alpha, so the four bands read as one scale.
# All four keys are required: they are the severity values in the run record.
SEV_INK = {
    "Critical": "rgba(216,31,38,1)",
    "High": "rgba(216,31,38,.62)",
    "Medium": "rgba(63,79,103,.58)",
    "Low": "rgba(63,79,103,.28)",
}
