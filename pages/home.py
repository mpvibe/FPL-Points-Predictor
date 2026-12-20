import html
import streamlit as st
from utils.styles import render_kpi_cards


ctx = st.session_state["_ctx"]
sum_df = ctx["summary_5gw_df"]
pts_col = ctx["pts_col"]
model_short = ctx["model_short"]
horizon_tag = ctx["horizon_tag"]
update_info = ctx["update_info"]
start_gw = ctx["start_gw"]
squad_res = ctx["squad_res"]
manager_id = ctx["manager_id"]

st.markdown(f"## ⚽ FPL Intelligence & Transfer Hub")
st.markdown(
    f'<div class="page-lead">Planning Window: <b>{html.escape(horizon_tag)}</b> &nbsp;•&nbsp; Active Engine: <b>{html.escape(model_short)}</b> &nbsp;•&nbsp; <b>{html.escape(update_info["gw_status"])}</b> &nbsp;•&nbsp; 🕒 {html.escape(update_info["time_label"])}</div>',
    unsafe_allow_html=True,
)

st.markdown("""
<div class="hero-box">
    <h4 style="margin:0 0 6px 0;">👋 Welcome! Start Here in 3 Easy Steps</h4>
    <div class="hero-sub">
        Use the left sidebar anytime to switch your <b>Planning Horizon</b> (Next 1 GW vs. Next 5 GWs), choose a <b>Forecast Mode</b>, or load your <b>FPL Squad</b>.
    </div>
</div>
""", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
with c1:
    st.markdown("""
    <div class="step-card">
        <div class="step-badge">STEP 1 • SCOUT PLAYERS</div>
        <h4 style="margin:0 0 6px 0;">📊 Scouting & H2H</h4>
        <p class="step-copy">
            Filter all Premier League players by position, club, price, minutes, and fixture difficulty, then inspect match-by-match Head-to-Head logs.
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    if st.button("Open Player Scouting →", width="stretch"):
        st.switch_page("pages/scout.py")

with c2:
    st.markdown("""
    <div class="step-card">
        <div class="step-badge">STEP 2 • SIMULATE SQUAD</div>
        <h4 style="margin:0 0 6px 0;">🏟️ Pitch & Chip Lab</h4>
        <p class="step-copy">
            View your 15-man squad on a live pitch, toggle Triple Captain / Bench Boost / Free Hit, and test hypothetical transfers side-by-side.
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    if st.button("Open Pitch Simulator →", width="stretch"):
        st.switch_page("pages/pitch.py")

with c3:
    st.markdown("""
    <div class="step-card">
        <div class="step-badge">STEP 3 • OPTIMIZE MOVES</div>
        <h4 style="margin:0 0 6px 0;">🧠 AI Transfer Optimizer</h4>
        <p class="step-copy">
            Run our AI transfer optimizer across Standard (0–4) or Free Hit / Wildcard moves (only 100%-fit targets) to maximize net points, then load the plan onto your pitch.
        </p>
    </div>
    """, unsafe_allow_html=True)
    st.write("")
    if st.button("Open AI Planner →", width="stretch"):
        st.switch_page("pages/planner.py")

st.markdown("---")
st.markdown("#### 🚀 Quick Squad Setup & Live Preview")

q_left, q_right = st.columns([1.3, 1])
with q_left:
    with st.container(border=True):
        st.markdown("**Load Your Official FPL Team (or Try Demo Mode)**")
        st.caption("No login or password needed — only your public FPL Manager ID from `fantasy.premierleague.com/entry/<ID>/`.")
        b1, b2 = st.columns(2)
        with b1:
            if not manager_id:
                if st.button("🎮 Load Offline Demo Squad", type="primary", width="stretch"):
                    st.session_state["demo_mode"] = True
                    st.rerun()
            else:
                st.success(f"Active Manager ID: **{int(manager_id)}**")
        with b2:
            if st.session_state.get("demo_mode") and not manager_id:
                if st.button("Clear Demo Squad", width="stretch"):
                    st.session_state["demo_mode"] = False
                    st.session_state.pop("sim_squad_demo", None)
                    st.rerun()
            elif squad_res.get("success"):
                if st.button("Go to My Pitch →", type="primary", width="stretch"):
                    st.switch_page("pages/pitch.py")

with q_right:
    fit_100 = sum_df[(sum_df["chance_of_playing"] == 100) & (sum_df["last5_avg_minutes"] >= 45)].sort_values(pts_col, ascending=False)
    top_plr = fit_100.iloc[0] if not fit_100.empty else sum_df.sort_values(pts_col, ascending=False).iloc[0]
    render_kpi_cards([
        ("Active Player Pool", f"{len(sum_df)}", f"{len(fit_100)} Fit & Regular (100%)", "pos"),
        (f"#1 Pick ({model_short})", f"{top_plr['web_name']}", f"{top_plr[pts_col]:.2f} pts • £{top_plr['price']:.1f}m", "pos"),
    ])
