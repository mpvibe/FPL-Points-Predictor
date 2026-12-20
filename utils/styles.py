import html
import streamlit as st
from utils.theme import PITCH_THEME, THEME, hex_to_rgba, mix_hex


def inject_global_styles():
    """Injects modular, non-clipping CSS derived from utils.theme.THEME."""
    bg_60 = THEME["bg_60"]
    sec_25 = THEME["sec_25"]
    sand_10 = THEME["sand_10"]
    cream_5 = THEME["cream_5"]
    neg = THEME["neg_accent"]

    card_surface = mix_hex(bg_60, sec_25, 0.14)
    card_surface_deep = mix_hex(bg_60, sec_25, 0.06)
    hover_teal = mix_hex(sec_25, cream_5, 0.16)

    st.markdown(f"""
        <style>
        :root {{
            --bg-60: {bg_60};
            --sec-25: {sec_25};
            --sand-10: {sand_10};
            --cream-5: {cream_5};
            --surface-elevated: {card_surface};
        }}
        /* App & Sidebar 60/25/10/5 Palette */
        .stApp {{
            background-color: {bg_60};
            color: {sand_10};
        }}
        header[data-testid="stHeader"] {{
            background: {hex_to_rgba(bg_60, 0.85)};
            backdrop-filter: blur(6px);
        }}
        section[data-testid="stSidebar"] {{
            background-color: {card_surface};
            border-right: 1px solid {hex_to_rgba(sec_25, 0.35)};
        }}
        section[data-testid="stSidebar"] .block-container {{
            padding-top: 1rem;
        }}
        /* Layout & Typography */
        .block-container {{
            padding-top: 3.3rem;
            padding-bottom: 1.8rem;
            max-width: 97%;
        }}
        [data-testid="stAppViewBlockContainer"] {{
            padding-top: 3.3rem;
        }}
        h1, h2, h3, h4 {{
            color: {cream_5} !important;
            letter-spacing: -0.015em;
            line-height: 1.25;
            margin-top: 0.15rem;
        }}
        p, label, .stCaption, [data-testid="stCaptionContainer"] {{
            color: {sand_10};
        }}
        /* Primary CTA Buttons */
        button[kind="primary"] {{
            background-color: {sec_25} !important;
            color: {bg_60} !important;
            border: 1px solid {hex_to_rgba(cream_5, 0.45)} !important;
            font-weight: 700 !important;
        }}
        button[kind="primary"]:hover {{
            background-color: {hover_teal} !important;
            color: {bg_60} !important;
        }}
        /* Responsive Custom KPI Grid (never truncates with ...) */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
            gap: 12px;
            margin: 8px 0 14px 0;
        }}
        .kpi-card {{
            background: linear-gradient(135deg, {card_surface}, {card_surface_deep});
            border: 1px solid {hex_to_rgba(sec_25, 0.45)};
            border-radius: 12px;
            padding: 12px 14px;
            box-shadow: 0 3px 10px rgba(0, 0, 0, 0.22);
            min-width: 0;
        }}
        .kpi-label {{
            font-size: 0.78rem;
            font-weight: 600;
            color: {sand_10};
            opacity: 0.85;
            margin-bottom: 4px;
            line-height: 1.25;
            word-break: break-word;
        }}
        .kpi-value {{
            font-size: clamp(1.15rem, 1.5vw, 1.5rem);
            font-weight: 800;
            color: {cream_5};
            line-height: 1.2;
            margin-bottom: 5px;
            word-break: break-word;
        }}
        .kpi-delta {{
            display: inline-block;
            font-size: 0.73rem;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 999px;
            line-height: 1.3;
            word-break: break-word;
        }}
        .kpi-delta.pos {{
            background: {hex_to_rgba(sec_25, 0.28)};
            color: {cream_5};
            border: 1px solid {hex_to_rgba(sec_25, 0.55)};
        }}
        .kpi-delta.neg {{
            background: {hex_to_rgba(neg, 0.18)};
            color: #f4a3aa;
            border: 1px solid {hex_to_rgba(neg, 0.40)};
        }}
        .kpi-delta.neu {{
            background: {hex_to_rgba(sand_10, 0.12)};
            color: {sand_10};
            border: 1px solid {hex_to_rgba(sand_10, 0.24)};
        }}
        /* Onboarding & Guide Cards */
        .hero-box {{
            background: linear-gradient(120deg, {hex_to_rgba(sec_25, 0.24)}, {hex_to_rgba(card_surface, 0.92)});
            border: 1px solid {hex_to_rgba(sec_25, 0.65)};
            border-radius: 14px;
            padding: 18px 22px;
            margin-bottom: 16px;
        }}
        .hero-sub {{
            font-size: 0.92rem;
            color: {sand_10};
        }}
        .step-card {{
            background: {card_surface};
            border: 1px solid {hex_to_rgba(sec_25, 0.42)};
            border-radius: 12px;
            padding: 14px 16px;
            height: 100%;
        }}
        .step-copy {{
            font-size: 0.86rem;
            color: {sand_10};
            margin-bottom: 0;
        }}
        .step-badge {{
            display: inline-block;
            background: {hex_to_rgba(sec_25, 0.28)};
            color: {cream_5};
            border: 1px solid {hex_to_rgba(sec_25, 0.6)};
            font-weight: 800;
            font-size: 0.75rem;
            padding: 3px 9px;
            border-radius: 999px;
            margin-bottom: 8px;
        }}
        /* Page Subtitle Strip & Sidebar Timestamp Pill */
        .page-lead {{
            color: {sand_10};
            font-size: 0.92rem;
            margin-top: -4px;
            margin-bottom: 12px;
        }}
        .update-pill {{
            background: {hex_to_rgba(sec_25, 0.16)};
            border: 1px solid {hex_to_rgba(sec_25, 0.45)};
            color: {cream_5};
            font-size: 0.76rem;
            font-weight: 600;
            padding: 6px 10px;
            border-radius: 8px;
            margin-top: 10px;
            line-height: 1.35;
        }}
        /* Classic FPL Pitch Styling (preserved per user preference) */
        .fpl-pitch {{
            background: repeating-linear-gradient(
                0deg,
                {PITCH_THEME["grass_dark"]},
                {PITCH_THEME["grass_dark"]} 42px,
                {PITCH_THEME["grass_light"]} 42px,
                {PITCH_THEME["grass_light"]} 84px
            );
            border: 2.5px solid rgba(255, 255, 255, 0.85);
            border-radius: 14px;
            padding: 10px 8px;
            box-shadow: inset 0 0 26px rgba(0, 0, 0, 0.35), 0 4px 14px rgba(0, 0, 0, 0.22);
            margin-bottom: 10px;
        }}
        .pitch-row {{
            display: flex;
            justify-content: space-evenly;
            align-items: center;
            margin: 6px 0;
            flex-wrap: wrap;
            gap: 6px;
        }}
        .bench-box {{
            background: linear-gradient(180deg, {PITCH_THEME["bench_bg_top"]}, {PITCH_THEME["bench_bg_bottom"]});
            border: 1.5px dashed {hex_to_rgba(sec_25, 0.55)};
            border-radius: 12px;
            padding: 10px 8px;
        }}
        .bench-title {{
            text-align: center;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.8px;
            text-transform: uppercase;
            color: {sand_10};
            margin-bottom: 6px;
        }}
        .player-card {{
            background: {PITCH_THEME["card_bg"]};
            border: 1.5px solid rgba(255, 255, 255, 0.22);
            border-radius: 9px;
            width: 104px;
            text-align: center;
            padding: 6px 5px 5px 5px;
            color: #f8fafc;
            position: relative;
            box-shadow: 0 3px 8px rgba(0, 0, 0, 0.32);
        }}
        .player-card.captain-card {{
            border: 2px solid {PITCH_THEME["captain_gold"]};
            box-shadow: 0 0 10px rgba(250, 204, 21, 0.45);
        }}
        .player-card.transfer-in-card {{
            border: 2px solid {PITCH_THEME["transfer_blue"]};
            box-shadow: 0 0 10px rgba(56, 189, 248, 0.45);
        }}
        .kit-badge {{
            width: 28px;
            height: 28px;
            border-radius: 50%;
            margin: 0 auto 4px auto;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 800;
            font-size: 0.66rem;
            color: #ffffff;
            border: 1.5px solid rgba(255, 255, 255, 0.65);
        }}
        .plr-name {{
            font-weight: 700;
            font-size: 0.76rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            margin-bottom: 1px;
        }}
        .plr-meta {{
            font-size: 0.63rem;
            color: #cbd5e1;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            margin-bottom: 2px;
        }}
        .plr-pts {{
            background: {PITCH_THEME["pts_green"]};
            color: {PITCH_THEME["pts_text"]};
            font-weight: 800;
            font-size: 0.72rem;
            border-radius: 5px;
            padding: 1px 4px;
            display: inline-block;
            width: 92%;
        }}
        .cap-badge {{
            position: absolute;
            top: -6px;
            right: -6px;
            background: {PITCH_THEME["captain_gold"]};
            color: #0f172a;
            font-weight: 900;
            font-size: 0.62rem;
            padding: 1px 5px;
            border-radius: 999px;
            border: 1px solid #0f172a;
        }}
        .fit-dot {{
            position: absolute;
            top: 4px;
            left: 5px;
            font-size: 0.6rem;
        }}
        </style>
    """, unsafe_allow_html=True)


def render_kpi_cards(items):
    """
    Renders responsive, auto-wrapping KPI cards without truncation.
    Each item is (label, value, delta_text, tone) where tone in {'pos', 'neg', 'neu'}.
    """
    cards_html = []
    for label, value, delta, tone in items:
        safe_lbl = html.escape(str(label))
        safe_val = html.escape(str(value))
        safe_del = html.escape(str(delta))
        safe_tone = tone if tone in ("pos", "neg", "neu") else "neu"
        cards_html.append(
            f'<div class="kpi-card">'
            f'<div class="kpi-label">{safe_lbl}</div>'
            f'<div class="kpi-value">{safe_val}</div>'
            f'<div class="kpi-delta {safe_tone}">{safe_del}</div>'
            f'</div>'
        )
    st.markdown(f'<div class="kpi-grid">{"".join(cards_html)}</div>', unsafe_allow_html=True)
