import numpy as np
import streamlit as st
from utils.styles import render_kpi_cards


ctx = st.session_state["_ctx"]
df_history = ctx["df_history"]
summary_5gw_df = ctx["summary_5gw_df"].copy()
breakdown_5gw_df = ctx["breakdown_5gw_df"]
pts_col = ctx["pts_col"]
brk_pts_col = ctx["brk_pts_col"]
model_short = ctx["model_short"]
horizon_tag = ctx["horizon_tag"]
is_5gw = ctx["is_5gw"]
start_gw = ctx["start_gw"]

st.markdown("### 🔍 Head-to-Head & Fixture Inspector")
st.markdown(
    f'<div class="page-lead">Inspect any player\'s upcoming 5-GW fixture breakdown alongside their career Premier League match log against those opponents (<b>{horizon_tag}</b>).</div>',
    unsafe_allow_html=True,
)

fix_col = "next5_opponents_run" if is_5gw else "next1_fixture"

with st.container(border=True):
    f1, f2, f3 = st.columns([2, 1.5, 1.5])
    with f1:
        q = st.text_input("🔍 Quick Search Player", placeholder="Type a name (e.g. Saka, Haaland)...")
    with f2:
        pos_sel = st.multiselect("Position", ['GK', 'DEF', 'MID', 'FWD'], default=['GK', 'DEF', 'MID', 'FWD'])
    with f3:
        clubs = sorted(summary_5gw_df['player_team_name'].dropna().unique())
        club_sel = st.multiselect("Club", options=clubs, placeholder="All Clubs")

df_pick = summary_5gw_df[summary_5gw_df['position'].isin(pos_sel)].copy()
if club_sel:
    df_pick = df_pick[df_pick['player_team_name'].isin(club_sel)]
if q.strip():
    q_clean = q.strip()
    df_pick = df_pick[
        df_pick['web_name'].str.contains(q_clean, case=False, na=False, regex=False) |
        df_pick['second_name'].str.contains(q_clean, case=False, na=False, regex=False) |
        df_pick['first_name'].str.contains(q_clean, case=False, na=False, regex=False)
    ]

df_pick = df_pick.sort_values(pts_col, ascending=False).reset_index(drop=True)

if df_pick.empty:
    st.warning("No players match those search filters.")
else:
    df_pick['inspect_label'] = (
        df_pick['web_name'] + " (" + df_pick['position'] + " • " + df_pick['player_team_name'] +
        " • £" + df_pick['price'].round(1).astype(str) + "m) — " + df_pick[fix_col]
    )
    sel_label = st.selectbox("Select Player to Inspect:", df_pick['inspect_label'].tolist())
    sel_plr = df_pick[df_pick['inspect_label'] == sel_label].iloc[0]

    render_kpi_cards([
        (f"Projected ({model_short})", f"{sel_plr[pts_col]:.2f} pts", f"{horizon_tag}", "pos"),
        ("Fitness / Price", f"{int(sel_plr['chance_of_playing'])}% Fit", f"£{sel_plr['price']:.1f}m • {sel_plr['position']}", "pos" if sel_plr['chance_of_playing'] == 100 else "neg"),
        ("Last-9 Active Form", f"{sel_plr['last9_avg_points']:.2f} pts/gm", f"Last-5 Mins: {sel_plr['last5_avg_minutes']:.0f} min/gm", "neu"),
        ("H2H Sample", f"{int(sel_plr['next5_h2h_games_total'] if is_5gw else sel_plr['next1_h2h_games'])} gms", f"Avg: {(sel_plr['next5_h2h_avg_pts'] if is_5gw else sel_plr['next1_h2h_avg_pts']):.2f} pts/gm", "neu"),
    ])

    player_next5 = breakdown_5gw_df[breakdown_5gw_df['player_code'] == sel_plr['player_code']].sort_values('GW').copy()
    if brk_pts_col not in player_next5.columns and not player_next5.empty:
        player_next5[brk_pts_col] = player_next5['likely_fixture_points']

    c_left, c_right = st.columns([1.05, 1.35])
    with c_left:
        st.markdown(f"**🗓️ Upcoming 5-GW Breakdown — {sel_plr['web_name']}**")
        if player_next5.empty:
            st.info("No scheduled fixtures in this 5-GW horizon (all BLANK).")
        else:
            st.dataframe(
                player_next5[['GW', 'fixture_full', 'h2h_matches_played', 'h2h_avg_points', 'h2h_total_goals', 'h2h_total_assists', brk_pts_col]].rename(columns={
                    'fixture_full': 'Opponent',
                    'h2h_matches_played': 'H2H Gms',
                    'h2h_avg_points': 'H2H Avg',
                    'h2h_total_goals': 'G',
                    'h2h_total_assists': 'A',
                    brk_pts_col: f'Proj ({model_short})'
                }),
                hide_index=True,
                width="stretch",
                height=340,
                column_config={
                    "H2H Avg": st.column_config.NumberColumn(format="%.2f"),
                    f"Proj ({model_short})": st.column_config.NumberColumn(format="%.2f ⭐")
                }
            )

    with c_right:
        target_opps = (
            player_next5[player_next5['GW'] == start_gw]['opp_team_code'].unique()
            if (not is_5gw and not player_next5.empty) else player_next5['opp_team_code'].unique()
        )
        past_log = df_history[
            (df_history['player_code'] == sel_plr['player_code']) &
            (df_history['opp_team_code'].isin(target_opps)) &
            (df_history['minutes'] > 0)
        ].sort_values('kickoff_time', ascending=False).copy()

        opp_scope = f"GW {start_gw} ({sel_plr['next1_fixture']})" if not is_5gw else "Next 5 Opponents"
        st.markdown(f"**📜 Past Active Appearances vs {opp_scope} ({len(past_log)} matches)**")
        if past_log.empty:
            st.info(f"No prior Premier League appearances for {sel_plr['web_name']} against {opp_scope}. Projections use their recent form & position priors.")
        else:
            past_log['Venue'] = np.where(past_log['was_home'], "H", "A")
            hist_cols = [c for c in ['season', 'GW', 'opp_team_name', 'Venue', 'minutes', 'goals_scored', 'assists', 'clean_sheets', 'bonus', 'total_points'] if c in past_log.columns]
            st.dataframe(
                past_log[hist_cols].rename(columns={
                    'season': 'Season', 'opp_team_name': 'Opponent', 'minutes': 'Mins',
                    'goals_scored': 'G', 'assists': 'A', 'clean_sheets': 'CS', 'bonus': 'Bon', 'total_points': 'Pts'
                }),
                hide_index=True,
                width="stretch",
                height=340
            )
