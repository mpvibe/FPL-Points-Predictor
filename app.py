import html
import streamlit as st
from utils.data import (
    ENGINE_DESCRIPTIONS,
    ENGINE_OPTIONS,
    build_demo_squad,
    fetch_manager_squad,
    load_all_data,
    load_last_updated,
    resolve_model_columns,
)
from utils.styles import inject_global_styles


st.set_page_config(
    page_title="FPL Analytics & Transfer Hub",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_global_styles()

try:
    df_history, summary_5gw_df, breakdown_5gw_df = load_all_data()
except Exception as e:
    st.error(f"⚠️ Could not load dataset files from `data/`. Details: {e}")
    st.stop()

start_gw = int(summary_5gw_df['start_gw'].iloc[0])
end_gw = int(summary_5gw_df['end_gw'].iloc[0])
update_info = load_last_updated(start_gw, df_history)

# Define clean multi-page navigation (placed at top of sidebar cleanly)
pages = [
    st.Page("pages/home.py", title="Start Here", icon="🏠", default=True),
    st.Page("pages/scout.py", title="Player Scouting", icon="📊"),
    st.Page("pages/h2h.py", title="H2H Inspector", icon="🔍"),
    st.Page("pages/pitch.py", title="Pitch & Simulator", icon="🏟️"),
    st.Page("pages/planner.py", title="AI Transfer Planner", icon="🧠"),
]
nav = st.navigation(pages)

with st.sidebar:
    st.markdown("### ⚙️ Control Panel")
    horizon_mode = st.radio(
        "Planning Horizon",
        options=[f"Next 1 GW (GW {start_gw})", f"Next 5 GWs (GW {start_gw}–{end_gw})"],
        index=0,
        help="Switch between immediate matchweek and 5-GW cumulative projections.",
    )
    is_5gw = horizon_mode.startswith("Next 5")
    horizon_tag = f"GW {start_gw}–{end_gw}" if is_5gw else f"GW {start_gw}"

    model_mode = st.selectbox(
        "AI Prediction Engine",
        options=ENGINE_OPTIONS,
        index=0,
        help="Select which model powers projections across all pages.",
    )
    st.caption(ENGINE_DESCRIPTIONS.get(model_mode, ""))
    pts_col, brk_pts_col, model_short = resolve_model_columns(model_mode, is_5gw, summary_5gw_df)

    st.markdown("---")
    st.markdown("### 🏟️ Squad Setup")
    manager_id = st.number_input(
        "FPL Manager ID",
        min_value=1,
        max_value=20_000_000,
        value=None,
        step=1,
        placeholder="e.g. 4829104",
        help="Found in your FPL Points URL after /entry/.",
    )
    free_transfers = st.number_input(
        "Free Transfers",
        min_value=0,
        max_value=5,
        value=1,
        step=1,
        help="Transfers beyond Free Transfers cost -4 pts unless Free Hit is active.",
    )

    if manager_id:
        st.session_state["demo_mode"] = False
        squad_res = fetch_manager_squad(int(manager_id), start_gw)
    elif st.session_state.get("demo_mode"):
        squad_res = build_demo_squad(summary_5gw_df, start_gw)
    else:
        squad_res = {"success": False}

    default_bank = float(squad_res["bank"]) if squad_res.get("success") else 0.0
    default_bank = min(max(0.0, default_bank), 100.0)
    bank_itb = st.number_input(
        "Bank (£m)",
        min_value=0.0,
        max_value=100.0,
        value=default_bank,
        step=0.1,
        help="Auto-detected from your last GW (or Demo Squad).",
    )

    if manager_id and squad_res.get("success"):
        st.success(f"✅ {squad_res['team_name']}")
    elif manager_id and not squad_res.get("success"):
        st.error(squad_res.get("error", "Could not load Manager ID."))
    elif st.session_state.get("demo_mode"):
        st.info("🎮 Demo Preview XI active")

    st.markdown(
        f'<div class="update-pill">'
        f'<div>📊 {html.escape(update_info["gw_status"])}</div>'
        f'<div style="opacity:0.85;margin-top:2px;">🕒 {html.escape(update_info["time_label"])}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

st.session_state["_ctx"] = {
    "df_history": df_history,
    "summary_5gw_df": summary_5gw_df,
    "breakdown_5gw_df": breakdown_5gw_df,
    "start_gw": start_gw,
    "end_gw": end_gw,
    "is_5gw": is_5gw,
    "horizon_tag": horizon_tag,
    "pts_col": pts_col,
    "brk_pts_col": brk_pts_col,
    "model_short": model_short,
    "update_info": update_info,
    "manager_id": manager_id,
    "free_transfers": free_transfers,
    "bank_itb": bank_itb,
    "squad_res": squad_res,
}

nav.run()
