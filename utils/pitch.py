import html
import pandas as pd
from utils.theme import PITCH_THEME, POSITION_COLORS


def render_fpl_pitch_html(squad_df, pts_col, fixture_col, cap_id, tc_active, bb_active, original_ids):
    """
    Renders a clean, compact FPL Football Pitch + Bench in sanitized HTML/CSS.
    All dynamic strings are sanitized via html.escape() to prevent XSS.
    """

    def build_card(row):
        el_id = int(row['current_element_id']) if pd.notna(row['current_element_id']) else 0
        name = html.escape(str(row['web_name']) if pd.notna(row['web_name']) else "Unknown")
        club = html.escape(str(row['player_team_name'])[:11] if pd.notna(row['player_team_name']) else "Unknown")
        pos = html.escape(str(row['position_y']) if pd.notna(row['position_y']) else "MID")
        fix = html.escape(str(row[fixture_col])[:16] if pd.notna(row[fixture_col]) else "BLANK")
        price = float(row['price']) if pd.notna(row['price']) else 0.0
        chance = int(row['chance_of_playing']) if pd.notna(row['chance_of_playing']) else 0
        raw_p = float(row[pts_col]) if pd.notna(row[pts_col]) else 0.0

        is_cap = (el_id == cap_id)
        mult = (3.0 if tc_active else 2.0) if is_cap else 1.0
        eff_pts = raw_p * mult

        is_new_transfer = (el_id not in original_ids)
        card_cls = "player-card"
        if is_cap:
            card_cls += " captain-card"
        elif is_new_transfer:
            card_cls += " transfer-in-card"

        cap_html = ""
        if is_cap:
            cap_label = "3x TC" if tc_active else "C"
            cap_html = f'<div class="cap-badge">{cap_label}</div>'
        elif is_new_transfer:
            cap_html = f'<div class="cap-badge" style="background:{PITCH_THEME["transfer_blue"]};">NEW</div>'

        fit_icon = "🟢" if chance >= 75 else ("🟡" if chance >= 50 else "🔴")
        bg_col = POSITION_COLORS.get(pos, "#475569")

        return (
            f'<div class="{card_cls}">'
            f'{cap_html}'
            f'<div class="fit-dot" title="Fitness: {chance}%">{fit_icon}</div>'
            f'<div class="kit-badge" style="background:{bg_col};">{pos}</div>'
            f'<div class="plr-name" title="{name} (£{price:.1f}m)">{name}</div>'
            f'<div class="plr-meta">{club} • £{price:.1f}m</div>'
            f'<div class="plr-meta" style="color:{PITCH_THEME["fixture_blue"]};font-weight:600;">{fix}</div>'
            f'<div class="plr-pts">{eff_pts:.2f} pts</div>'
            f'</div>'
        )

    starters = squad_df[squad_df['is_starter'] == True]
    bench = squad_df[squad_df['is_starter'] == False]

    pitch_rows_html = []
    for pos_type in ['GK', 'DEF', 'MID', 'FWD']:
        pos_df = starters[starters['position_y'] == pos_type]
        cards = "".join([build_card(r) for _, r in pos_df.iterrows()])
        pitch_rows_html.append(f'<div class="pitch-row">{cards}</div>')

    bench_cards = "".join([build_card(r) for _, r in bench.iterrows()])
    bb_tag = " (⚡ Bench Boost Active)" if bb_active else " (Bench excluded unless Bench Boost active)"

    return (
        f'<div class="fpl-pitch">{"".join(pitch_rows_html)}</div>'
        f'<div class="bench-box">'
        f'<div class="bench-title">🪑 Substitutes Bench{html.escape(bb_tag)}</div>'
        f'<div class="pitch-row">{bench_cards}</div>'
        f'</div>'
    )
