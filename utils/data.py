import json
import os
from datetime import datetime, timedelta, timezone
import numpy as np
import pandas as pd
import requests
import streamlit as st

try:
    from zoneinfo import ZoneInfo
    _TORONTO_TZ = ZoneInfo("America/Toronto")
except Exception:
    _TORONTO_TZ = timezone(timedelta(hours=-5), "EST")


ENGINE_OPTIONS = [
    "Balanced Forecast (Recommended)",
    "Core Forecast",
    "Form-Focused",
    "Matchup-Focused",
    "Classic Baseline",
]

ENGINE_DESCRIPTIONS = {
    "Balanced Forecast (Recommended)": "Blends recent player form, head-to-head history, and AI projections",
    "Core Forecast": "AI projection driven by match sequences and upcoming fixture context",
    "Form-Focused": "Adaptive projection tuned to recent scoring momentum and opponent history",
    "Matchup-Focused": "Sequential forecast weighted toward opponent strength and venue",
    "Classic Baseline": "Statistical baseline built on historical head-to-head and recent form",
}


@st.cache_data(ttl=300, max_entries=4)
def load_all_data():
    """Loads pre-computed CSVs from the repository's data/ directory."""
    hist_cols = [
        'player_code', 'opp_team_code', 'season', 'GW', 'kickoff_time',
        'was_home', 'player_team_name', 'opp_team_name', 'minutes',
        'goals_scored', 'assists', 'clean_sheets', 'goals_conceded',
        'bonus', 'total_points'
    ]
    hist_path = "data/fpl_2016_2026_stats.csv" if os.path.exists("data/fpl_2016_2026_stats.csv") else "fpl_2016_2026.csv"
    sum_path = "data/upcoming_5gw_summary.csv" if os.path.exists("data/upcoming_5gw_summary.csv") else "upcoming_5gw_summary.csv"
    brk_path = "data/upcoming_5gw_breakdown.csv" if os.path.exists("data/upcoming_5gw_breakdown.csv") else "upcoming_5gw_breakdown.csv"

    hist_df = pd.read_csv(hist_path, usecols=lambda c: c in hist_cols, low_memory=False)
    sum_5gw = pd.read_csv(sum_path, low_memory=False)
    brk_5gw = pd.read_csv(brk_path, low_memory=False)

    gw_cols = [c for c in sum_5gw.columns if c.startswith("GW") and c[2:].isdigit()]
    numeric_defaults = [
        'last9_avg_points', 'next1_likely_pts', 'next1_h2h_avg_pts', 'next1_h2h_games',
        'next1_h2h_goals', 'next1_h2h_assists', 'next1_h2h_cleansheets',
        'next5_h2h_cleansheets_total', 'lstm_next1_pts', 'ensemble_next1_pts',
        'lstm_next5_total_pts', 'ensemble_next5_total_pts', 'tft_next1_pts',
        'tft_ensemble_next1_pts', 'tft_next5_total_pts', 'tft_ensemble_next5_total_pts'
    ]
    for col in numeric_defaults:
        if col not in sum_5gw.columns:
            sum_5gw[col] = 0.0
        else:
            sum_5gw[col] = sum_5gw[col].fillna(0.0)

    if 'next1_fixture' not in sum_5gw.columns:
        sum_5gw['next1_fixture'] = sum_5gw[gw_cols[0]] if gw_cols else "BLANK"
    else:
        sum_5gw['next1_fixture'] = sum_5gw['next1_fixture'].fillna("BLANK")

    return hist_df, sum_5gw, brk_5gw


def resolve_model_columns(model_mode: str, is_5gw: bool, summary_5gw_df: pd.DataFrame):
    """Maps the public-facing engine selector to internal CSV projection columns with fallback."""
    if model_mode == "Core Forecast":
        pts_col = "tft_next5_total_pts" if is_5gw else "tft_next1_pts"
        brk_pts_col = "tft_predicted_pts"
        model_short = "Core AI"
    elif model_mode == "Balanced Forecast (Recommended)":
        pts_col = "tft_ensemble_next5_total_pts" if is_5gw else "tft_ensemble_next1_pts"
        brk_pts_col = "tft_ensemble_pts"
        model_short = "Balanced AI"
    elif model_mode == "Matchup-Focused":
        pts_col = "lstm_next5_total_pts" if is_5gw else "lstm_next1_pts"
        brk_pts_col = "lstm_predicted_pts"
        model_short = "Matchup AI"
    elif model_mode == "Form-Focused":
        pts_col = "ensemble_next5_total_pts" if is_5gw else "ensemble_next1_pts"
        brk_pts_col = "ensemble_pts"
        model_short = "Form AI"
    else:
        pts_col = "next5_likely_total_pts" if is_5gw else "next1_likely_pts"
        brk_pts_col = "likely_fixture_points"
        model_short = "Baseline"

    if summary_5gw_df[pts_col].abs().sum() == 0:
        fallback_col = "ensemble_next5_total_pts" if is_5gw else "ensemble_next1_pts"
        if summary_5gw_df[fallback_col].abs().sum() > 0:
            pts_col = fallback_col
            brk_pts_col = "ensemble_pts"
            model_short = "Form AI"
        else:
            pts_col = "next5_likely_total_pts" if is_5gw else "next1_likely_pts"
            brk_pts_col = "likely_fixture_points"
            model_short = "Baseline"

    return pts_col, brk_pts_col, model_short


@st.cache_data(ttl=300, max_entries=256)
def fetch_manager_squad(manager_id: int, upcoming_gw: int):
    """
    Safely fetches a manager's public 15-man squad from the official FPL API.
    Strictly validates integer bounds and enforces timeouts to prevent abuse.
    """
    manager_id = int(manager_id)
    if manager_id < 1 or manager_id > 20_000_000:
        return {"success": False, "error": "Manager ID must be between 1 and 20,000,000."}

    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        entry_r = requests.get(f"https://fantasy.premierleague.com/api/entry/{manager_id}/", headers=headers, timeout=8)
        if entry_r.status_code != 200:
            return {"success": False, "error": "Manager ID not found on the official FPL server."}
        entry_info = entry_r.json()
    except Exception:
        return {"success": False, "error": "Network timeout while contacting the FPL API. Please try again."}

    for gw in range(int(upcoming_gw) - 1, 0, -1):
        url = f"https://fantasy.premierleague.com/api/entry/{manager_id}/event/{gw}/picks/"
        try:
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200:
                data = r.json()
                team_name = str(entry_info.get("name", f"Team {manager_id}"))[:60]
                first_n = str(entry_info.get("player_first_name", ""))[:30]
                last_n = str(entry_info.get("player_last_name", ""))[:30]
                manager_name = f"{first_n} {last_n}".strip()
                bank = float(data.get("entry_history", {}).get("bank", 0)) / 10.0
                picks_df = pd.DataFrame(data["picks"])
                return {
                    "success": True,
                    "gw_fetched": gw,
                    "team_name": team_name,
                    "manager_name": manager_name,
                    "bank": bank,
                    "picks_df": picks_df
                }
        except Exception:
            continue
    return {"success": False, "error": "No completed gameweek picks found for this Manager ID."}


def build_demo_squad(summary_5gw_df: pd.DataFrame, start_gw: int):
    """Builds a valid 15-man offline demo squad (<=3 per club, <=£100m) from local CSVs."""
    # Pick mid-priced 100%-fit regulars first so demo team stays realistic and <= £100m
    fit = summary_5gw_df[summary_5gw_df["chance_of_playing"] == 100].copy()
    if len(fit) < 30:
        fit = summary_5gw_df.copy()
    fit = fit.sort_values(["price", "last5_avg_minutes"], ascending=[True, False])

    selected_rows = []
    club_counts = {}
    quotas = [("GK", 2, 1), ("DEF", 5, 4), ("MID", 5, 4), ("FWD", 3, 2)]
    starter_rows, bench_rows = [], []

    # Target ~£5.5m–£7.5m average players by slicing middle-price band per position
    for pos, total_need, start_need in quotas:
        pos_df = fit[fit["position"] == pos].reset_index(drop=True)
        mid_start = max(0, len(pos_df) // 3)
        ordered_candidates = pd.concat([pos_df.iloc[mid_start:], pos_df.iloc[:mid_start]], ignore_index=True)
        picked = []
        for _, r in ordered_candidates.iterrows():
            club = r["player_team_name"]
            if club_counts.get(club, 0) >= 3:
                continue
            club_counts[club] = club_counts.get(club, 0) + 1
            picked.append(r)
            if len(picked) == total_need:
                break
        starter_rows.extend(picked[:start_need])
        bench_rows.extend(picked[start_need:])

    ordered = pd.DataFrame(starter_rows + bench_rows).reset_index(drop=True)
    total_cost = float(ordered["price"].sum())
    # Fallback to cheapest valid squad if mid-band exceeded £100m
    if total_cost > 100.0:
        pool = summary_5gw_df.sort_values("price", ascending=True).drop_duplicates(subset=["player_team_name", "position"]).copy()
        ordered = pd.concat([
            pool[pool["position"] == "GK"].head(1),
            pool[pool["position"] == "DEF"].iloc[2:6],
            pool[pool["position"] == "MID"].iloc[7:11],
            pool[pool["position"] == "FWD"].iloc[12:14],
            pool[pool["position"] == "GK"].iloc[1:2],
            pool[pool["position"] == "DEF"].iloc[6:7],
            pool[pool["position"] == "MID"].iloc[11:12],
            pool[pool["position"] == "FWD"].iloc[14:15],
        ], ignore_index=True)
        total_cost = float(ordered["price"].sum())

    picks_df = pd.DataFrame({
        "element": ordered["current_element_id"].astype(int),
        "position": np.arange(1, len(ordered) + 1),
        "is_captain": [i == 6 for i in range(len(ordered))],
        "is_vice_captain": [i == 9 for i in range(len(ordered))],
    })
    bank = min(100.0, max(0.5, round(100.0 - total_cost, 1)))
    return {
        "success": True,
        "gw_fetched": max(1, int(start_gw) - 1),
        "team_name": "Demo Preview XI",
        "manager_name": "Guest Mode",
        "bank": bank,
        "picks_df": picks_df,
        "is_demo": True,
    }


def merge_picks_with_summary(picks_df: pd.DataFrame, summary_5gw_df: pd.DataFrame, pts_col: str):
    """Merges FPL picks with summary_5gw_df cleanly using NaN-safe fallbacks."""
    merged = picks_df.merge(
        summary_5gw_df, left_on="element", right_on="current_element_id", how="left"
    ).sort_values("position_x").reset_index(drop=True)

    merged['current_element_id'] = merged['current_element_id'].fillna(merged['element']).astype(int)
    merged['web_name'] = merged['web_name'].fillna("Unknown")
    merged['player_team_name'] = merged['player_team_name'].fillna("Unknown")
    merged['position_y'] = merged['position_y'].fillna("MID")
    merged['next1_fixture'] = merged['next1_fixture'].fillna("BLANK")
    merged['next5_opponents_run'] = merged['next5_opponents_run'].fillna("BLANK")
    for num_col in [pts_col, 'price', 'chance_of_playing', 'last5_avg_points', 'last5_avg_minutes', 'next1_h2h_avg_pts', 'next5_h2h_avg_pts']:
        if num_col in merged.columns:
            merged[num_col] = merged[num_col].fillna(0.0)
    merged['is_starter'] = merged['position_x'] <= 11
    return merged


@st.cache_data(ttl=300, max_entries=4)
def load_last_updated(fallback_gw: int, hist_df: pd.DataFrame = None) -> dict:
    """Returns Toronto timestamp + synced/live GW status strings for sidebar and home page."""
    synced_gw = None
    if hist_df is not None and not hist_df.empty and "season" in hist_df.columns and "GW" in hist_df.columns:
        cur_season = hist_df[hist_df["season"] == "2026-27"]
        if not cur_season.empty:
            synced_gw = int(cur_season["GW"].max())

    disp = ""
    cur_gw = None
    next_gw = int(fallback_gw)
    json_path = "data/last_updated.json"
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            disp = str(payload.get("toronto_display", "")).strip()
            if "last_completed_gw" in payload:
                synced_gw = int(payload["last_completed_gw"])
            if "current_gw" in payload:
                cur_gw = int(payload["current_gw"])
            if "next_gw" in payload:
                next_gw = int(payload["next_gw"])
        except Exception:
            pass

    if not disp:
        sum_path = "data/upcoming_5gw_summary.csv" if os.path.exists("data/upcoming_5gw_summary.csv") else "upcoming_5gw_summary.csv"
        if os.path.exists(sum_path):
            dt = datetime.fromtimestamp(os.path.getmtime(sum_path), tz=_TORONTO_TZ)
            disp = dt.strftime("%b %d, %I:%M %p %Z").replace(" 0", " ")

    if synced_gw is None:
        synced_gw = max(0, next_gw - 1)
    if cur_gw is None:
        cur_gw = max(synced_gw, next_gw - 1)

    gw_status = f"Synced thru GW {synced_gw} • GW {cur_gw} Live" if cur_gw > synced_gw else f"Synced thru GW {synced_gw}"
    time_label = f"Updated: {disp}" if disp else f"Next GW {next_gw}"
    return {
        "gw_status": gw_status,
        "time_label": time_label,
        "synced_gw": synced_gw,
        "current_gw": cur_gw,
        "next_gw": next_gw,
    }
