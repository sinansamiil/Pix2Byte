"""
ui/theme.py
Design system, theme palettes, and hardware display colors for Pix2Byte.
"""

# Brand & General Theme Colors
BG_DARK = "#0B0F19"             # Deep space dark navy-black
SURFACE_CARD = "#111827"        # Dark card container
SURFACE_CARD_HOVER = "#1E293B"  # Elevated card / hover state
SURFACE_INPUT = "#0F172A"       # Textbox & input field background
BORDER_SUBTLE = "#1F2937"       # Subtle card border
BORDER_ACCENT = "#38BDF8"       # Accent highlight border

ACCENT_BLUE = "#0EA5E9"         # Electric blue
ACCENT_BLUE_HOVER = "#0284C7"
ACCENT_ORANGE = "#F97316"       # Pix orange
ACCENT_ORANGE_HOVER = "#EA580C"
ACCENT_GREEN = "#10B981"        # Emerald green success
ACCENT_RED = "#EF4444"          # Danger/error red

TEXT_PRIMARY = "#F8FAFC"        # Pure bright white
TEXT_SECONDARY = "#94A3B8"      # Slate muted text
TEXT_MUTED = "#64748B"          # Deep muted text

# OLED Hardware Simulation Color Schemes
OLED_THEMES = {
    "Beyaz (White OLED)": {
        "on": "#FFFFFF",
        "off": "#0A0D14",
        "glow": "#E2E8F0",
        "dual": False
    },
    "Buz Mavisi (Ice Blue)": {
        "on": "#38BDF8",
        "off": "#04101A",
        "glow": "#0284C7",
        "dual": False
    },
    "Sarı-Mavi (SSD1306 Çift Bölge)": {
        "on_top": "#FACC15",      # Yellow for rows 0..15
        "off_top": "#1C1805",
        "on_bottom": "#38BDF8",   # Ice blue for rows 16+
        "off_bottom": "#04101A",
        "divider": "#EAB308",
        "dual": True
    },
    "Matris Yeşili (Matrix Green)": {
        "on": "#22C55E",
        "off": "#031408",
        "glow": "#16A34A",
        "dual": False
    }
}
