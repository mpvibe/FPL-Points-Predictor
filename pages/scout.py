import numpy as np
import altair as alt
import streamlit as st
from utils.styles import render_kpi_cards
from utils.theme import POSITION_COLORS


ctx = st.session_state["_ctx"]
summary_5gw_df = ctx["summary_5gw_df"].copy()
pts_col = ctx["pts_col"]
model_short = ctx["model_short"]
horizon_tag = ctx["horizon_tag"]
is_5gw = ctx["is_5gw"]
start_gw = ctx["start_gw"]

st.markdown(f"### 📊 Player Scouting & Value Matrix")
st.markdown(
    f'<div class="page-lead">Filter players across <b>{horizon_tag}</b> using <b>{model_short}</b>. Switch sub-tabs below between the full table and interactive charts.</div>',
    unsafe_allow_html=True,
)

h2h_gms_col = "next5_h2h_games_total" if is_5gw else "next1_h2h_games"
h2h_avg_col = "next5_h2h_avg_pts" if is_5gw else "next1_h2h_avg_pts"
h2h_gls_col = "next5_h2h_goals_total" if is_5gw else "next1_h2h_goals"
h2h_ast_col = "next5_h2h_assists_total" if is_5gw else "next1_h2h_assists"
fix_col = "next5_opponents_run" if is_5gw else "next1_fixture"

summary_5gw_df['gw1_venue'] = np.where(
    summary_5gw_df['next1_fixture'].str.contains(r"\(H\)", regex=True, na=False), "Home (H)",
    np.where(summary_5gw_df['next1_fixture'].str.contains(r"\(A\)", regex=True, na=False), "Away (A)", "Blank")
)
summary_5gw_df['gw1_opp_short'] = (
    summary_5gw_df['next1_fixture']
    .str.replace(" (H)", "", regex=False)
    .str.replace(" (A)", "", regex=False)
    .str.strip()
)

with st.container(border=True):
    s1, s2, s3, s4 = st.columns([2, 2, 2.2, 1.8])
    with s1:
        search_q = st.text_input("🔍 Player Name", placeholder="e.g. Haaland, Salah...")
    with s2:
        pos_filter = st.multiselect("Position", ['GK', 'DEF', 'MID', 'FWD'], default=['GK', 'DEF', 'MID', 'FWD'])
    with s3:
        all_clubs = sorted(summary_5gw_df['player_team_name'].dropna().unique())
        club_filter = st.multiselect("Club", options=all_clubs, placeholder="All 20 Clubs")
    with s4:
        venue_filter = st.selectbox(f"GW {start_gw} Venue", options=["All Venues", "Home (H) Only", "Away (A) Only"])

    s5, s6, s7, s8 = st.columns([2, 2, 2, 2])
    with s5:
        all_opps = sorted([x for x in summary_5gw_df['gw1_opp_short'].dropna().unique() if x and x != "BLANK"])
        opp_filter = st.multiselect(f"GW {start_gw} Opponent", options=all_opps, placeholder="All Opponents")
    with s6:
        min_p, max_p = float(summary_5gw_df['price'].min()), float(summary_5gw_df['price'].max())
        price_range = st.slider("Price (£m)", min_value=min_p, max_value=max_p, value=(min_p, max_p), step=0.1)
    with s7:
        min_mins = st.slider("Min Avg Mins (Last 5)", 0, 90, 45, 5)
    with s8:
        min_h2h_gms = st.slider("Min Career H2H Games", 0, 20, 0, 1)

df_scout = summary_5gw_df[
    (summary_5gw_df['position'].isin(pos_filter)) &
    (summary_5gw_df['price'] >= price_range[0]) &
    (summary_5gw_df['price'] <= price_range[1]) &
    (summary_5gw_df['last5_avg_minutes'] >= min_mins) &
    (summary_5gw_df[h2h_gms_col] >= min_h2h_gms)
].copy()

if club_filter:
    df_scout = df_scout[df_scout['player_team_name'].isin(club_filter)]
if opp_filter:
    df_scout = df_scout[df_scout['gw1_opp_short'].isin(opp_filter)]
if venue_filter == "Home (H) Only":
    df_scout = df_scout[df_scout['gw1_venue'] == "Home (H)"]
elif venue_filter == "Away (A) Only":
    df_scout = df_scout[df_scout['gw1_venue'] == "Away (A)"]
if search_q.strip():
    q_clean = search_q.strip()
    df_scout = df_scout[
        df_scout['web_name'].str.contains(q_clean, case=False, na=False, regex=False) |
        df_scout['second_name'].str.contains(q_clean, case=False, na=False, regex=False) |
        df_scout['first_name'].str.contains(q_clean, case=False, na=False, regex=False)
    ]

df_scout['value_score'] = (df_scout[pts_col] / np.maximum(df_scout['price'], 4.0)).round(2)
df_scout = df_scout.sort_values(by=[pts_col, h2h_avg_col], ascending=False).reset_index(drop=True)

if df_scout.empty:
    st.warning("No players match your active filters. Try lowering Min Avg Mins or clearing Club/Opponent filters.")
else:
    top_proj_plr = df_scout.iloc[0]
    h2h_qualified = df_scout[df_scout[h2h_gms_col] >= 2]
    top_h2h_plr = h2h_qualified.sort_values(h2h_avg_col, ascending=False).iloc[0] if not h2h_qualified.empty else top_proj_plr
    top_val_plr = df_scout.sort_values('value_score', ascending=False).iloc[0]
    top_form_plr = df_scout.sort_values('last9_avg_points', ascending=False).iloc[0]

    render_kpi_cards([
        ("Matching Players", f"{len(df_scout)}", f"{len(df_scout[df_scout['chance_of_playing'] == 100])} are 100% Fit", "neu"),
        (f"#1 Projected ({model_short})", f"{top_proj_plr['web_name']}", f"{top_proj_plr[pts_col]:.2f} pts • £{top_proj_plr['price']:.1f}m", "pos"),
        ("Top H2H Specialist", f"{top_h2h_plr['web_name']}", f"{top_h2h_plr[h2h_avg_col]:.2f} avg ({int(top_h2h_plr[h2h_gms_col])} gms)", "pos"),
        ("Hottest Form9 / Value", f"{top_form_plr['web_name']} / {top_val_plr['web_name']}", f"Form9: {top_form_plr['last9_avg_points']:.2f} • Val: {top_val_plr['value_score']:.2f}", "pos"),
    ])

    tab_tbl, tab_charts = st.tabs(["📋 Projections & Form Table", "📈 Value Matrix & Top 12 Charts"])

    with tab_tbl:
        scout_display = df_scout[[
            'web_name', 'position', 'player_team_name', 'price', 'chance_of_playing', fix_col,
            pts_col, h2h_avg_col, 'last9_avg_points', 'last5_avg_points', h2h_gms_col, h2h_gls_col, h2h_ast_col, 'value_score'
        ]].rename(columns={
            'web_name': 'Player',
            'position': 'Pos',
            'player_team_name': 'Club',
            'price': 'Price',
            'chance_of_playing': 'Fit %',
            fix_col: 'Upcoming Opponent(s)',
            pts_col: f'Proj ({model_short})',
            h2h_avg_col: 'H2H Avg',
            'last9_avg_points': 'Last 9 Avg',
            'last5_avg_points': 'Last 5 Avg',
            h2h_gms_col: 'H2H Gms',
            h2h_gls_col: 'H2H G',
            h2h_ast_col: 'H2H A',
            'value_score': 'Pts/£m'
        })
        st.dataframe(
            scout_display,
            hide_index=True,
            width="stretch",
            height=430,
            column_config={
                "Price": st.column_config.NumberColumn(format="£%.1fm"),
                "Fit %": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100),
                f"Proj ({model_short})": st.column_config.NumberColumn(format="%.2f ⭐"),
                "H2H Avg": st.column_config.NumberColumn(format="%.2f"),
                "Last 9 Avg": st.column_config.NumberColumn(format="%.2f"),
                "Last 5 Avg": st.column_config.NumberColumn(format="%.2f"),
                "Pts/£m": st.column_config.NumberColumn(format="%.2f"),
            }
        )

    with tab_charts:
        ch_left, ch_right = st.columns([1.15, 1])
        chart_df = df_scout.head(60).copy()

        with ch_left:
            st.markdown(f"**Price (£m) vs. Projected Points ({model_short}) — Top 60**")
            scatter = alt.Chart(chart_df).mark_circle(size=110, opacity=0.85).encode(
                x=alt.X('price:Q', title='Player Price (£m)', scale=alt.Scale(zero=False)),
                y=alt.Y(f'{pts_col}:Q', title=f'Projected Points ({model_short})'),
                color=alt.Color('position:N', title='Pos', scale=alt.Scale(
                    domain=['GK', 'DEF', 'MID', 'FWD'],
                    range=[POSITION_COLORS[p] for p in ['GK', 'DEF', 'MID', 'FWD']]
                )),
                tooltip=[
                    alt.Tooltip('web_name:N', title='Player'),
                    alt.Tooltip('player_team_name:N', title='Club'),
                    alt.Tooltip('position:N', title='Pos'),
                    alt.Tooltip('price:Q', title='Price (£m)', format='.1f'),
                    alt.Tooltip(f'{fix_col}:N', title='Opponent(s)'),
                    alt.Tooltip(f'{pts_col}:Q', title=f'Projected ({model_short})', format='.2f'),
                    alt.Tooltip(f'{h2h_avg_col}:Q', title='H2H Avg', format='.2f'),
                    alt.Tooltip('last9_avg_points:Q', title='Last 9 Avg', format='.2f')
                ]
            ).properties(height=360).interactive()
            st.altair_chart(scatter, width="stretch")

        with ch_right:
            st.markdown(f"**Top 12 Projected Performers ({model_short})**")
            top12 = df_scout.head(12).copy()
            bar_chart = alt.Chart(top12).mark_bar(cornerRadiusTopRight=4, cornerRadiusBottomRight=4).encode(
                x=alt.X(f'{pts_col}:Q', title=f'Projected Points ({model_short})'),
                y=alt.Y('web_name:N', sort='-x', title=None),
                color=alt.Color('position:N', legend=None, scale=alt.Scale(
                    domain=['GK', 'DEF', 'MID', 'FWD'],
                    range=[POSITION_COLORS[p] for p in ['GK', 'DEF', 'MID', 'FWD']]
                )),
                tooltip=[
                    alt.Tooltip('web_name:N', title='Player'),
                    alt.Tooltip('player_team_name:N', title='Club'),
                    alt.Tooltip(f'{pts_col}:Q', title='Projected Pts', format='.2f'),
                    alt.Tooltip(f'{h2h_avg_col}:Q', title='H2H Avg', format='.2f'),
                    alt.Tooltip(f'{h2h_gms_col}:Q', title='H2H Games')
                ]
            ).properties(height=360)
            st.altair_chart(bar_chart, width="stretch")
