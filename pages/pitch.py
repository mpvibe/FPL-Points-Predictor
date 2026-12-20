import streamlit as st
from utils.data import merge_picks_with_summary
from utils.pitch import render_fpl_pitch_html
from utils.styles import render_kpi_cards


ctx = st.session_state["_ctx"]
summary_5gw_df = ctx["summary_5gw_df"]
pts_col = ctx["pts_col"]
model_short = ctx["model_short"]
horizon_tag = ctx["horizon_tag"]
is_5gw = ctx["is_5gw"]
manager_id = ctx["manager_id"]
squad_res = ctx["squad_res"]
free_transfers = ctx["free_transfers"]
bank_itb = ctx["bank_itb"]

st.markdown("### 🏟️ My FPL Pitch & Live Simulator")
st.markdown(
    f'<div class="page-lead">Simulate chips, captaincy, transfers, and bench swaps side-by-side without scrolling (<b>{horizon_tag}</b> • <b>{model_short}</b>).</div>',
    unsafe_allow_html=True,
)

if not squad_res.get("success"):
    st.info("👈 Enter your **FPL Manager ID** in the left sidebar, or click below to preview with an offline Demo Squad.")
    if st.button("🎮 Load Offline Demo Squad", type="primary"):
        st.session_state["demo_mode"] = True
        st.rerun()
else:
    base_squad = merge_picks_with_summary(squad_res["picks_df"], summary_5gw_df, pts_col)
    original_ids = set(base_squad['current_element_id'].dropna().astype(int).tolist())

    state_key = f"sim_squad_{int(manager_id)}" if manager_id else "sim_squad_demo"
    if state_key not in st.session_state:
        st.session_state[state_key] = base_squad.copy()

    sim_squad = st.session_state[state_key].copy()
    proj_refresh_cols = [pts_col, 'next1_fixture', 'next5_opponents_run', 'next1_h2h_avg_pts', 'next5_h2h_avg_pts', 'last5_avg_points', 'chance_of_playing', 'price']
    sim_squad = sim_squad.drop(columns=[c for c in proj_refresh_cols if c in sim_squad.columns], errors='ignore')
    sim_squad = sim_squad.merge(summary_5gw_df[['current_element_id'] + proj_refresh_cols], on='current_element_id', how='left')
    sim_squad['next1_fixture'] = sim_squad['next1_fixture'].fillna("BLANK")
    sim_squad['next5_opponents_run'] = sim_squad['next5_opponents_run'].fillna("BLANK")
    for num_col in [pts_col, 'price', 'chance_of_playing', 'last5_avg_points', 'next1_h2h_avg_pts', 'next5_h2h_avg_pts']:
        if num_col in sim_squad.columns:
            sim_squad[num_col] = sim_squad[num_col].fillna(0.0)

    # Baseline expected points
    orig_starters = base_squad[base_squad['is_starter'] == True]
    orig_cap_rows = base_squad[base_squad['is_captain'] == True]
    orig_cap_pts = float(orig_cap_rows[pts_col].iloc[0]) if not orig_cap_rows.empty else float(orig_starters[pts_col].max())
    baseline_expected_pts = float(orig_starters[pts_col].sum() + orig_cap_pts)

    # Read chip/captain state stored in session_state
    tc_key = f"{state_key}_tc"
    bb_key = f"{state_key}_bb"
    fh_key = f"{state_key}_fh"
    cap_key = f"{state_key}_cap"

    starters_now = sim_squad[sim_squad['is_starter'] == True].copy()
    default_cap_row = starters_now[starters_now['is_captain'] == True]
    default_cap_id = int(default_cap_row['current_element_id'].iloc[0]) if not default_cap_row.empty else int(starters_now.sort_values(pts_col, ascending=False)['current_element_id'].iloc[0])
    chosen_cap_id = st.session_state.get(cap_key, default_cap_id)
    if chosen_cap_id not in starters_now['current_element_id'].astype(int).tolist():
        chosen_cap_id = default_cap_id

    tc_active = bool(st.session_state.get(tc_key, False))
    bb_active = bool(st.session_state.get(bb_key, False))
    fh_active = bool(st.session_state.get(fh_key, False))

    current_ids = set(sim_squad['current_element_id'].dropna().astype(int).tolist())
    transfers_made_count = len(current_ids - original_ids)
    extra_hits_count = 0 if fh_active else max(0, transfers_made_count - int(free_transfers))
    hit_penalty_pts = -4 * extra_hits_count

    spent_diff = float(sim_squad['price'].sum() - base_squad['price'].sum())
    sim_bank_remaining = float(bank_itb - spent_diff)

    xi_sum = float(sim_squad[sim_squad['is_starter'] == True][pts_col].sum())
    bench_sum = float(sim_squad[sim_squad['is_starter'] == False][pts_col].sum())
    cap_base_pts = float(sim_squad[sim_squad['current_element_id'] == chosen_cap_id][pts_col].iloc[0])
    cap_bonus_pts = cap_base_pts * (2.0 if tc_active else 1.0)

    gross_sim_pts = xi_sum + cap_bonus_pts + (bench_sum if bb_active else 0.0)
    net_sim_pts = gross_sim_pts + hit_penalty_pts
    net_delta_vs_orig = net_sim_pts - baseline_expected_pts

    render_kpi_cards([
        ("Original Baseline", f"{baseline_expected_pts:.2f} pts", f"GW {squad_res['gw_fetched']} Official XI", "neu"),
        ("Simulated Gross", f"{gross_sim_pts:.2f} pts", f"Bench: {bench_sum:.1f} {'(Included)' if bb_active else '(Excluded)'}", "pos" if bb_active else "neu"),
        ("Moves & Hits", f"{transfers_made_count} Transfer(s)", "Free Hit (0 pts)" if fh_active else f"{hit_penalty_pts} pt Hit Penalty", "neg" if hit_penalty_pts < 0 else "neu"),
        ("Net Expected / Bank", f"{net_sim_pts:.2f} pts", f"{net_delta_vs_orig:+.2f} vs Orig • £{sim_bank_remaining:.1f}m ITB", "pos" if (net_delta_vs_orig >= 0 and sim_bank_remaining >= -1e-4) else "neg"),
    ])

    club_counts = sim_squad['player_team_name'].value_counts()
    over_limit_clubs = club_counts[club_counts > 3].index.tolist()
    if over_limit_clubs:
        st.error(f"⚠️ **Club Limit Exceeded (>3):** {', '.join(over_limit_clubs)}")
    if tc_active and bb_active:
        st.warning("💡 In official FPL, only one chip can be active per Gameweek (both are enabled for simulation).")

    # Side-by-side workspace: Pitch Left | Control Dock Right
    col_pitch, col_ctrl = st.columns([1.48, 1.05], gap="medium")

    with col_pitch:
        fixture_col = "next5_opponents_run" if is_5gw else "next1_fixture"
        pitch_html = render_fpl_pitch_html(
            sim_squad, pts_col, fixture_col, chosen_cap_id, tc_active, bb_active, original_ids
        )
        st.markdown(pitch_html, unsafe_allow_html=True)

    with col_ctrl:
        with st.container(border=True):
            st.markdown("#### 🎛️ Squad Control Dock")
            dock_chips, dock_tr, dock_sub = st.tabs(["⚡ Chips & Capt", "🔄 Transfer", "🪑 Bench Swap"])

            with dock_chips:
                starters_now['cap_label'] = starters_now['web_name'] + " (" + starters_now['player_team_name'] + " • " + starters_now[pts_col].round(2).astype(str) + " pts)"
                cap_id_list = starters_now['current_element_id'].astype(int).tolist()
                cap_idx = cap_id_list.index(chosen_cap_id) if chosen_cap_id in cap_id_list else 0

                chosen_cap_label = st.selectbox("👑 Captain", starters_now['cap_label'].tolist(), index=cap_idx)
                new_cap_id = int(starters_now[starters_now['cap_label'] == chosen_cap_label]['current_element_id'].iloc[0])
                if new_cap_id != st.session_state.get(cap_key):
                    st.session_state[cap_key] = new_cap_id
                    st.rerun()

                st.write("")
                new_tc = st.checkbox("⚡ Triple Captain (3x)", value=tc_active, key=f"{state_key}_tc_w")
                new_bb = st.checkbox("🪑 Bench Boost", value=bb_active, key=f"{state_key}_bb_w")
                new_fh = st.checkbox("🔄 Free Hit (0 Hits)", value=fh_active, key=f"{state_key}_fh_w")
                if (new_tc != tc_active) or (new_bb != bb_active) or (new_fh != fh_active):
                    st.session_state[tc_key] = new_tc
                    st.session_state[bb_key] = new_bb
                    st.session_state[fh_key] = new_fh
                    st.rerun()

                st.write("")
                if st.button("🔄 Reset Squad", width="stretch"):
                    st.session_state[state_key] = base_squad.copy()
                    st.session_state[tc_key] = False
                    st.session_state[bb_key] = False
                    st.session_state[fh_key] = False
                    st.session_state.pop(f"{state_key}_tc_w", None)
                    st.session_state.pop(f"{state_key}_bb_w", None)
                    st.session_state.pop(f"{state_key}_fh_w", None)
                    st.session_state.pop(cap_key, None)
                    st.rerun()

            with dock_tr:
                sim_squad['sell_label'] = (
                    sim_squad['web_name'] + " (" + sim_squad['position_y'] + " • £" +
                    sim_squad['price'].round(1).astype(str) + "m • " + sim_squad[pts_col].round(2).astype(str) + " pts)"
                )
                plr_to_sell_label = st.selectbox("📤 Transfer OUT:", sim_squad['sell_label'].tolist())
                sell_row = sim_squad[sim_squad['sell_label'] == plr_to_sell_label].iloc[0]
                sell_pos = sell_row['position_y']
                max_afford = float(sell_row['price']) + max(0.0, sim_bank_remaining)

                filter_affordable = st.checkbox(f"Affordable only (≤ £{max_afford:.1f}m)", value=True)
                filter_fit_only = st.checkbox("100% Fit players only", value=True)

                buy_pool = summary_5gw_df[
                    (summary_5gw_df['position'] == sell_pos) &
                    (~summary_5gw_df['current_element_id'].isin(current_ids))
                ].copy()
                if filter_affordable:
                    buy_pool = buy_pool[buy_pool['price'] <= max_afford + 1e-4]
                if filter_fit_only:
                    buy_pool = buy_pool[buy_pool['chance_of_playing'] == 100]
                buy_pool = buy_pool.sort_values(pts_col, ascending=False)

                if buy_pool.empty:
                    st.warning("No matching replacements found. Relax budget or fitness filters.")
                else:
                    buy_pool['buy_label'] = (
                        buy_pool['web_name'] + " (" + buy_pool['player_team_name'] + " • £" +
                        buy_pool['price'].round(1).astype(str) + "m • " + buy_pool[pts_col].round(2).astype(str) + " pts)"
                    )
                    plr_to_buy_label = st.selectbox("📥 Transfer IN:", buy_pool['buy_label'].tolist())
                    buy_row = buy_pool[buy_pool['buy_label'] == plr_to_buy_label].iloc[0]
                    pt_diff = float(buy_row[pts_col] - sell_row[pts_col])

                    if st.button(f"⚡ Apply Transfer ({pt_diff:+.2f} raw pts)", type="primary", width="stretch"):
                        updated = st.session_state[state_key].copy()
                        idx_replace = updated[updated['current_element_id'] == sell_row['current_element_id']].index[0]
                        for col in buy_row.index:
                            if col in updated.columns:
                                updated.loc[idx_replace, col] = buy_row[col]
                        updated.loc[idx_replace, 'element'] = int(buy_row['current_element_id'])
                        updated.loc[idx_replace, 'current_element_id'] = int(buy_row['current_element_id'])
                        updated.loc[idx_replace, 'position_y'] = buy_row['position']
                        if int(sell_row['current_element_id']) == chosen_cap_id:
                            st.session_state[cap_key] = int(buy_row['current_element_id'])
                        st.session_state[state_key] = updated
                        st.rerun()

            with dock_sub:
                xi_df = sim_squad[sim_squad['is_starter'] == True].copy()
                bn_df = sim_squad[sim_squad['is_starter'] == False].copy()

                xi_df['xi_lbl'] = xi_df['web_name'] + " (" + xi_df['position_y'] + " • " + xi_df[pts_col].round(2).astype(str) + " pts)"
                bn_df['bn_lbl'] = bn_df['web_name'] + " (" + bn_df['position_y'] + " • " + bn_df[pts_col].round(2).astype(str) + " pts)"

                sel_xi = st.selectbox("🟢 Starter to Bench:", xi_df['xi_lbl'].tolist())
                sel_bn = st.selectbox("🪑 Bench to Start:", bn_df['bn_lbl'].tolist())

                xi_r = xi_df[xi_df['xi_lbl'] == sel_xi].iloc[0]
                bn_r = bn_df[bn_df['bn_lbl'] == sel_bn].iloc[0]

                if st.button("🔄 Swap Starter & Sub", width="stretch"):
                    test_sq = st.session_state[state_key].copy()
                    i_xi = test_sq[test_sq['current_element_id'] == xi_r['current_element_id']].index[0]
                    i_bn = test_sq[test_sq['current_element_id'] == bn_r['current_element_id']].index[0]
                    test_sq.loc[i_xi, 'is_starter'] = False
                    test_sq.loc[i_bn, 'is_starter'] = True

                    new_st = test_sq[test_sq['is_starter'] == True]['position_y'].value_counts().to_dict()
                    valid_form = (
                        new_st.get('GK', 0) == 1 and
                        3 <= new_st.get('DEF', 0) <= 5 and
                        2 <= new_st.get('MID', 0) <= 5 and
                        1 <= new_st.get('FWD', 0) <= 3
                    )
                    if valid_form:
                        if int(xi_r['current_element_id']) == chosen_cap_id:
                            st.session_state[cap_key] = int(bn_r['current_element_id'])
                        st.session_state[state_key] = test_sq
                        st.rerun()
                    else:
                        st.error("❌ Invalid Formation! Must keep 1 GK, 3–5 DEF, 2–5 MID, 1–3 FWD.")
