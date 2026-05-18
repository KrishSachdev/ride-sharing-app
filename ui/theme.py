"""
╔══════════════════════════════════════════════════════════════════════╗
║  UI Theme — Premium Dark Mode Design System                        ║
║                                                                    ║
║  Centralized color palette, font definitions, and styling          ║
║  utilities for a consistent, professional UI appearance.           ║
╚══════════════════════════════════════════════════════════════════════╝
"""

# ═══════════════════════════════════════════════════════════════════════
#  COLOR PALETTE  (Premium Dark Mode)
# ═══════════════════════════════════════════════════════════════════════

# Backgrounds
BG_PRIMARY       = "#0d1117"     # deepest background
BG_SECONDARY     = "#161b22"     # panels / cards
BG_TERTIARY      = "#1a1f2e"     # canvas / elevated surfaces
BG_HOVER         = "#21262d"     # hover states

# Accent Colors
ACCENT_PRIMARY   = "#7f5af0"     # vibrant purple (primary actions)
ACCENT_SECONDARY = "#2cb67d"     # emerald green (success / confirm)
ACCENT_TERTIARY  = "#00d2ff"     # electric cyan (info / highlight)

# Text
TEXT_PRIMARY      = "#e6edf3"    # headings, primary text
TEXT_SECONDARY    = "#8b949e"    # secondary / muted text
TEXT_MUTED        = "#484f58"    # disabled / hint text

# Semantic Colors
SUCCESS          = "#3fb950"     # success states
WARNING          = "#d29922"     # warnings
DANGER           = "#f85149"     # errors / danger
INFO             = "#58a6ff"     # informational

# Map-specific Colors
ROAD_CLEAR       = "#2ea043"     # free-flow traffic (green)
ROAD_MODERATE    = "#d29922"     # moderate traffic (amber)
ROAD_CONGESTED   = "#f85149"     # heavy traffic (red)
NODE_DEFAULT     = "#4a6fa5"     # intersection dots
DRIVER_COLOR     = "#00d2ff"     # driver markers
RIDER_COLOR      = "#ff6b6b"     # rider markers
PATH_COLOR       = "#ffd93d"     # highlighted path
MATCH_COLOR      = "#6bcb77"     # matched pair
KD_CANDIDATE     = "#f39c12"     # KD-Tree candidate ring

# Button
BTN_BG           = "#21262d"
BTN_FG           = "#e6edf3"
BTN_ACTIVE_BG    = ACCENT_PRIMARY
BTN_ACTIVE_FG    = "#ffffff"

# Panel
PANEL_BG         = "#161b22"
PANEL_BORDER     = "#30363d"

# Console
CONSOLE_BG       = "#0d1117"
CONSOLE_FG       = "#c9d1d9"

# ═══════════════════════════════════════════════════════════════════════
#  MATCHING COLORS — For bipartite matching path visualization
# ═══════════════════════════════════════════════════════════════════════

MATCH_COLORS = [
    "#6bcb77", "#ffd93d", "#ff6b6b", "#00d2ff",
    "#c084fc", "#fb923c", "#38bdf8", "#f472b6",
    "#a3e635", "#e879f9", "#facc15", "#34d399",
    "#f87171", "#818cf8", "#22d3ee", "#fbbf24",
]

# ═══════════════════════════════════════════════════════════════════════
#  FONTS
# ═══════════════════════════════════════════════════════════════════════

FONT_HEADING     = ("Segoe UI", 18, "bold")
FONT_SUBHEADING  = ("Segoe UI", 13, "bold")
FONT_BODY        = ("Segoe UI", 10)
FONT_BODY_BOLD   = ("Segoe UI", 10, "bold")
FONT_SMALL       = ("Segoe UI", 9)
FONT_SMALL_ITALIC = ("Segoe UI", 9, "italic")
FONT_TINY        = ("Segoe UI", 8)
FONT_CONSOLE     = ("Consolas", 9)
FONT_BUTTON      = ("Segoe UI", 9, "bold")

# ═══════════════════════════════════════════════════════════════════════
#  MATPLOTLIB CHART STYLE
# ═══════════════════════════════════════════════════════════════════════

MPL_STYLE = {
    'figure.facecolor': BG_SECONDARY,
    'axes.facecolor': BG_TERTIARY,
    'axes.edgecolor': PANEL_BORDER,
    'axes.labelcolor': TEXT_PRIMARY,
    'text.color': TEXT_PRIMARY,
    'xtick.color': TEXT_SECONDARY,
    'ytick.color': TEXT_SECONDARY,
    'grid.color': '#30363d',
    'grid.alpha': 0.3,
    'legend.facecolor': BG_SECONDARY,
    'legend.edgecolor': PANEL_BORDER,
    'font.family': 'Segoe UI',
    'font.size': 9,
}

CHART_COLORS = [ACCENT_PRIMARY, ACCENT_SECONDARY, ACCENT_TERTIARY,
                DANGER, WARNING, "#c084fc", "#fb923c"]

# ═══════════════════════════════════════════════════════════════════════
#  UTILITY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════

def get_button_style():
    """Return a dict of common button styling kwargs for tk.Button."""
    return dict(
        font=FONT_BUTTON,
        bg=BTN_BG,
        fg=BTN_FG,
        activebackground=BTN_ACTIVE_BG,
        activeforeground=BTN_ACTIVE_FG,
        relief="flat",
        padx=12,
        pady=5,
        cursor="hand2",
        borderwidth=0,
        highlightthickness=0,
    )


def apply_mpl_style():
    """Apply the project's dark theme to matplotlib globally."""
    import matplotlib as mpl
    for key, val in MPL_STYLE.items():
        mpl.rcParams[key] = val
