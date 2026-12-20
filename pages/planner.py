import numpy as np
import pandas as pd
import streamlit as st
from utils.data import merge_picks_with_summary
from utils.solver import solve_fpl_transfers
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

st.markdown("### 🧠 AI Transfer Optimizer")
st.markdown(
    f'<div class="page-lead">Optimizes squad, formation, captaincy, and -4 hits for <b>{horizon_tag}</b> (<b>{model_short}</b>). Only <b>100%-fit</b> regulars (≥45 mins) are eligible as transfer-IN picks.</div>',
    unsafe_allow_html=True,
)

if not squad_res.get("success"):
    st.info("👈 Enter your **FPL Manager ID** in the left sidebar, or click below to test the optimizer with our offline Demo Squad.")
    if st.button("🎮 Load Offline Demo Squad", type="primary"):
        st.session_state["demo_mode"] = True
        st.rerun()
else:
    state_key = f"sim_squad_{int(manager_id)}" if manager_id else "sim_squad_demo"
    planner_mode = st.radio(
        "Planner Mode",
        options=["Standard (0–4 Transfers)", "⚡ Free Hit / Wildcard (Unlimited Transfers, 0 Hits)"],
        index=1 if st.session_state.get(f"{state_key}_fh", False) else 0,
        horizontal=True,
        help="Free Hit / Wildcard unlocks up to 15 moves with 0 hit penalties while keeping any optimal players you already own.",
    )
    is_free_hit = planner_mode.startswith("⚡")

    if is_free_hit and is_5gw:
        st.info("💡 **FPL Rule Note:** In official FPL, **Free Hit** applies to 1 Gameweek only (your squad reverts next GW). Over a 5-GW window, this unlimited 0-hit plan acts like a **Wildcard**.")

    my_squad = merge_picks_with_summary(squad_res["picks_df"], summary_5gw_df, pts_col)
    bench_w = (0.08 if is_5gw else 0.01) if is_free_hit else 0.10
    best_plan, all_plans = solve_fpl_transfers(
        my_squad,
        summary_5gw_df,
        bank_itb,
        free_transfers,
        pts_col,
        min_gain_per_transfer=0.0 if is_free_hit else 1.5,
        free_hit=is_free_hit,
        bench_weight=bench_w,
    )

    if best_plan is None or not all_plans:
        st.warning("⚠️ Could not find a feasible transfer solution for this squad under current FPL rules/budget.")
    else:
        opt_k = best_plan['k']
        hold_plan = next((p for p in all_plans if p['mode'] == 'hold' or p['k'] == 0), all_plans[0])
        chip_label = "Free Hit" if (is_free_hit and not is_5gw) else ("Wildcard" if is_free_hit else "Standard")

        render_kpi_cards([
            ("Current Optimal XI", f"{hold_plan['xi_pts']:.1f} pts", "0 Moves (Roll Transfer)", "neu"),
            (f"Recommended ({chip_label})", "Hold / Roll" if opt_k == 0 else f"Make {opt_k} Transfer(s)", "Free Hit / 0 Hits" if is_free_hit else ("Free Move(s)" if best_plan['hit_penalty'] == 0 else f"{best_plan['hit_penalty']} pt Hit"), "pos"),
            ("New Optimal XI", f"{best_plan['xi_pts']:.1f} pts", f"Raw Gain: {best_plan['raw_gain_vs_hold']:+.1f} pts", "pos"),
            ("Net Gain After Hits", f"{best_plan['net_gain_vs_hold']:+.2f} pts", f"Bank Left: £{best_plan['rem_bank']:.1f}m", "pos" if best_plan['net_gain_vs_hold'] >= 0 else "neg"),
        ])

        if opt_k == 0:
            st.success(
                "✅ **VERDICT — HOLD / KEEP CURRENT SQUAD:** Your current 15-man squad is already optimal for this horizon."
            )
        else:
            mode_tag = f" ({chip_label} — {15 - opt_k} kept)" if is_free_hit else ""
            st.success(
                f"🏆 **VERDICT — MAKE {opt_k} TRANSFER(S){mode_tag}:** Boosts your Starting XI by "
                f"**+{best_plan['raw_gain_vs_hold']:.2f} raw points** (**+{best_plan['net_gain_vs_hold']:.2f} net points** after hits)."
            )

            move_count = min(len(best_plan['out_df']), len(best_plan['in_df']))
            opt_rows = []
            for idx in range(move_count):
                o_p = best_plan['out_df'].iloc[idx]
                i_p = best_plan['in_df'].iloc[idx]
                opt_rows.append({
                    "Move": f"#{idx + 1}",
                    "Pos": i_p['position'],
                    "📤 Transfer OUT": f"{o_p['web_name']} ({o_p['player_team_name']} • £{o_p['price']:.1f}m)",
                    "OUT Pts": round(o_p[pts_col], 2),
                    "📥 Transfer IN": f"{i_p['web_name']} ({i_p['player_team_name']} • £{i_p['price']:.1f}m)",
                    "IN Opponent(s)": i_p['next5_opponents_run'] if is_5gw else i_p['next1_fixture'],
                    "IN Pts": round(i_p[pts_col], 2),
                    "Price Diff": f"{i_p['price'] - o_p['price']:+.1f}m",
                    "Gain": round(i_p[pts_col] - o_p[pts_col], 2)
                })
            st.dataframe(
                pd.DataFrame(opt_rows),
                hide_index=True,
                width="stretch",
                column_config={
                    "OUT Pts": st.column_config.NumberColumn(format="%.2f"),
                    "IN Pts": st.column_config.NumberColumn(format="%.2f ⭐"),
                    "Gain": st.column_config.NumberColumn(format="%+.2f")
                }
            )

            if st.button("🏟️ Load This Optimal Squad onto Pitch Simulator →", type="primary"):
                opt_sq = best_plan['chosen_squad'].copy()
                opt_sq['position_y'] = opt_sq['position']
                opt_sq['element'] = opt_sq['current_element_id']
                opt_sq['is_starter'] = opt_sq['is_starter'] == 1
                opt_sq['is_captain'] = opt_sq['is_captain'] == 1
                pos_ord = {'GK': 1, 'DEF': 2, 'MID': 3, 'FWD': 4}
                opt_sq['p_ord'] = opt_sq['position_y'].map(pos_ord)
                opt_sq = opt_sq.sort_values(['is_starter', 'p_ord'], ascending=[False, True]).reset_index(drop=True)
                opt_sq['position_x'] = np.arange(1, len(opt_sq) + 1)

                st.session_state[state_key] = opt_sq
                st.session_state[f"{state_key}_fh"] = is_free_hit
                st.session_state.pop(f"{state_key}_fh_w", None)
                cap_rows = opt_sq[opt_sq['is_captain'] == True]
                if not cap_rows.empty:
                    st.session_state[f"{state_key}_cap"] = int(cap_rows['current_element_id'].iloc[0])
                st.switch_page("pages/pitch.py")

        st.markdown("---")
        st.markdown("#### 📊 Scenario Comparison" + (" (Hold vs Unlimited Free Hit)" if is_free_hit else " (0 vs 1 vs 2 vs 3 vs 4 Transfers)"))
        summary_rows = []
        for p in all_plans:
            n_moves = min(len(p['out_df']), len(p['in_df']))
            if p['k'] == 0 or n_moves == 0:
                moves_str = "Roll Transfer (Keep Current 15)"
            elif n_moves > 5:
                preview = "  |  ".join([f"{p['out_df'].iloc[i]['web_name']} ➔ {p['in_df'].iloc[i]['web_name']}" for i in range(4)])
                moves_str = f"{preview}  (+{n_moves - 4} more)"
            else:
                moves_str = "  |  ".join([f"{p['out_df'].iloc[i]['web_name']} ➔ {p['in_df'].iloc[i]['web_name']}" for i in range(n_moves)])

            lbl = f"{chip_label} ({p['k']} Moves)" if p['mode'] == 'free_hit' else f"{p['k']} Transfer(s)"
            if p['mode'] == best_plan['mode'] and p['k'] == opt_k:
                lbl += " ⭐ OPTIMAL"
            summary_rows.append({
                "Scenario": lbl,
                "Move Package": moves_str,
                "XI Pts (w/ Capt)": p['xi_pts'],
                "Raw Gain": p['raw_gain_vs_hold'],
                "Hit Cost": p['hit_penalty'],
                "Net Gain": p['net_gain_vs_hold'],
                "Bank Left": f"£{p['rem_bank']:.1f}m"
            })
        st.dataframe(
            pd.DataFrame(summary_rows),
            hide_index=True,
            width="stretch",
            column_config={
                "XI Pts (w/ Capt)": st.column_config.NumberColumn(format="%.2f"),
                "Raw Gain": st.column_config.NumberColumn(format="%+.2f"),
                "Hit Cost": st.column_config.NumberColumn(format="%d"),
                "Net Gain": st.column_config.NumberColumn(format="%+.2f")
            }
        )
