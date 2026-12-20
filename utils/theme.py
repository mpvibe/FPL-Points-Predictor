"""
Centralized UI Theme & Palette Configuration (60% / 25% / 10% / 5% Rule).

Edit the 4 core hex values in `THEME` below to restyle the entire app seamlessly.
Note: Keep `.streamlit/config.toml` aligned if you change `bg_60`, `sec_25`, or `sand_10`
so native Streamlit widgets match custom cards.
"""

THEME = {
    "bg_60": "#181D31",       # 60% — Deep Midnight Navy (main canvas)
    "sec_25": "#678983",      # 25% — Sage Teal (secondary surfaces, borders, accents)
    "sand_10": "#E6DDC4",     # 10% — Warm Sand (body text, labels, subtle UI lines)
    "cream_5": "#F0E9D2",     # 5%  — Crisp Cream (headings, KPI values, key highlights)
    "pos_accent": "#678983",  # Positive badge accent
    "neg_accent": "#E06C75",  # Negative / warning accent
}

# Pitch & Football Position Colors (kept classic per user preference, modularized here)
PITCH_THEME = {
    "grass_dark": "#1b6d3e",
    "grass_light": "#1e7a46",
    "card_bg": "rgba(15, 23, 42, 0.94)",
    "captain_gold": "#facc15",
    "transfer_blue": "#38bdf8",
    "fixture_blue": "#93c5fd",
    "pts_green": "#10b981",
    "pts_text": "#052e16",
    "bench_bg_top": "rgba(30, 41, 59, 0.90)",
    "bench_bg_bottom": "rgba(15, 23, 42, 0.95)",
}

POSITION_COLORS = {
    "GK": "#eab308",
    "DEF": "#2563eb",
    "MID": "#16a34a",
    "FWD": "#dc2626",
}


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


def mix_hex(hex_a: str, hex_b: str, weight_b: float) -> str:
    """Linearly blends two hex colors (`weight_b` in [0.0, 1.0])."""
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    r = round(ra * (1.0 - weight_b) + rb * weight_b)
    g = round(ga * (1.0 - weight_b) + gb * weight_b)
    b = round(ba * (1.0 - weight_b) + bb * weight_b)
    return f"#{r:02X}{g:02X}{b:02X}"
