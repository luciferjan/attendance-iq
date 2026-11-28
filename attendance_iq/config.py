"""Central, non-user-specific configuration constants."""

# Upload guards (checked before any parsing happens).
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PAGES = 200

# A PDF with fewer extractable characters than this (across all pages) is
# treated as having no selectable text (scanned or empty).
MIN_TEXT_CHARS = 30

# A parser must reach at least this confidence to be chosen automatically.
MIN_PARSER_SCORE = 0.5

# Attendance codes every supported format is assumed to know. Parsers add any
# further codes they discover in a report's own legend.
DEFAULT_KNOWN_CODES = frozenset({"P", "A", "AG", "L", "NU"})

# Cap on how many overlap notices are listed individually.
MAX_LISTED_OVERLAPS = 25

# Fonts: the UI loads Playfair Display, Manrope, Inter and JetBrains Mono from Google Fonts.
# That makes the visitor's browser contact Google. Set to False to use system fonts instead.
USE_GOOGLE_FONTS = True

# Palette (single source of truth for CSS, charts and the PDF report).
COLORS = {
    "bg": "#090908", "bg2": "#11100E", "card": "#191714", "elevated": "#211E18",
    "gold": "#E3BD55", "gold2": "#F0D477",
    "text": "#F2EEE5", "text2": "#AAA294", "muted": "#716B60", "border": "#393126",
    "success": "#4CAF79", "warning": "#D6A44C", "danger": "#D66C60",
}
