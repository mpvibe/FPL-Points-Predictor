import pulp


def solve_fpl_transfers(
    my_squad_df,
    all_players_df,
    bank,
    free_trans,
    pts_column,
    min_gain_per_transfer=1.5,
    free_hit=False,
    bench_weight=0.10,
):
    """
    Solves the MILP optimal transfer & starting lineup problem.
    - Standard mode (free_hit=False): evaluates k = 0..4 transfers with -4 hits beyond free_trans.
    - Free Hit / Wildcard mode (free_hit=True): evaluates Hold (k=0) vs Unlimited Transfers (0..15, 0 hits).
    """
    my_squad_df = my_squad_df.copy()
    my_squad_df['current_element_id'] = my_squad_df['current_element_id'].fillna(my_squad_df['element']).astype(int)
    my_squad_df['position_y'] = my_squad_df['position_y'].fillna('MID')
    my_squad_df['price'] = my_squad_df['price'].fillna(0.0)
    my_squad_df[pts_column] = my_squad_df[pts_column].fillna(0.0)

    owned_ids = set(my_squad_df['current_element_id'].tolist())
    total_budget = float(my_squad_df['price'].sum() + bank)
    orig_club_max = int(my_squad_df['player_team_name'].value_counts().max()) if not my_squad_df['player_team_name'].dropna().empty else 0

    healthy_pool = all_players_df[
        (all_players_df['current_element_id'].isin(owned_ids)) |
        ((all_players_df['chance_of_playing'] == 100) & (all_players_df['last5_avg_minutes'] >= 45))
    ].copy().reset_index(drop=True)

    healthy_pool['is_owned'] = healthy_pool['current_element_id'].isin(owned_ids).astype(int)
    players = healthy_pool.index.tolist()
    plans = []

    scenarios = [('hold', 0), ('free_hit', None)] if free_hit else [('std', k) for k in range(0, 5)]

    for mode, target_k in scenarios:
        prob = pulp.LpProblem(f"FPL_Opt_{mode}_{target_k}", pulp.LpMaximize)
        if hasattr(prob, "add_variable_dicts"):
            x = prob.add_variable_dicts("squad", players, cat="Binary")
            s = prob.add_variable_dicts("start", players, cat="Binary")
            c = prob.add_variable_dicts("capt", players, cat="Binary")
        else:
            x = pulp.LpVariable.dicts("squad", players, cat="Binary")
            s = pulp.LpVariable.dicts("start", players, cat="Binary")
            c = pulp.LpVariable.dicts("capt", players, cat="Binary")

        prob += pulp.lpSum([
            healthy_pool.loc[i, pts_column] * s[i] +
            healthy_pool.loc[i, pts_column] * c[i] +
            float(bench_weight) * healthy_pool.loc[i, pts_column] * (x[i] - s[i])
            for i in players
        ])

        prob += pulp.lpSum([x[i] for i in players]) == 15
        prob += pulp.lpSum([s[i] for i in players]) == 11
        prob += pulp.lpSum([c[i] for i in players]) == 1

        for i in players:
            prob += s[i] <= x[i]
            prob += c[i] <= s[i]

        for pos, count in [('GK', 2), ('DEF', 5), ('MID', 5), ('FWD', 3)]:
            pos_idx = healthy_pool[healthy_pool['position'] == pos].index
            prob += pulp.lpSum([x[i] for i in pos_idx]) == count

        gk_idx = healthy_pool[healthy_pool['position'] == 'GK'].index
        def_idx = healthy_pool[healthy_pool['position'] == 'DEF'].index
        mid_idx = healthy_pool[healthy_pool['position'] == 'MID'].index
        fwd_idx = healthy_pool[healthy_pool['position'] == 'FWD'].index

        prob += pulp.lpSum([s[i] for i in gk_idx]) == 1
        prob += pulp.lpSum([s[i] for i in def_idx]) >= 3
        prob += pulp.lpSum([s[i] for i in def_idx]) <= 5
        prob += pulp.lpSum([s[i] for i in mid_idx]) >= 2
        prob += pulp.lpSum([s[i] for i in mid_idx]) <= 5
        prob += pulp.lpSum([s[i] for i in fwd_idx]) >= 1
        prob += pulp.lpSum([s[i] for i in fwd_idx]) <= 3

        prob += pulp.lpSum([healthy_pool.loc[i, 'price'] * x[i] for i in players]) <= total_budget + 1e-4

        if mode != 'hold' or orig_club_max <= 3:
            for _, grp in healthy_pool.groupby('player_team_name'):
                prob += pulp.lpSum([x[i] for i in grp.index]) <= 3

        if target_k is not None:
            owned_indices = healthy_pool[healthy_pool['is_owned'] == 1].index
            prob += pulp.lpSum([x[i] for i in owned_indices]) == 15 - target_k

        solver = pulp.PULP_CBC_CMD(msg=False) if hasattr(pulp, "PULP_CBC_CMD") else None
        prob.solve(solver) if solver is not None else prob.solve()
        if pulp.LpStatus[prob.status] != "Optimal":
            continue

        def _val(var):
            v = var.value() if hasattr(var, "value") else var.varValue
            return float(v) if v is not None else 0.0

        chosen_squad = healthy_pool[[_val(x[i]) > 0.5 for i in players]].copy()
        chosen_squad['is_starter'] = [1 if _val(s[i]) > 0.5 else 0 for i in chosen_squad.index]
        chosen_squad['is_captain'] = [1 if _val(c[i]) > 0.5 else 0 for i in chosen_squad.index]

        xi_pts = (
            (chosen_squad['is_starter'] * chosen_squad[pts_column]).sum() +
            (chosen_squad['is_captain'] * chosen_squad[pts_column]).sum()
        )

        out_df = my_squad_df[~my_squad_df['current_element_id'].isin(chosen_squad['current_element_id'])].copy()
        in_df = chosen_squad[~chosen_squad['current_element_id'].isin(owned_ids)].copy()

        pos_order = {'GK': 1, 'DEF': 2, 'MID': 3, 'FWD': 4}
        out_df['p_ord'] = out_df['position_y'].map(pos_order)
        in_df['p_ord'] = in_df['position'].map(pos_order)
        out_df = out_df.sort_values(['p_ord', 'price'], ascending=[True, False]).reset_index(drop=True)
        in_df = in_df.sort_values(['p_ord', 'price'], ascending=[True, False]).reset_index(drop=True)

        actual_k = len(in_df) if target_k is None else target_k
        hits_taken = 0 if free_hit else max(0, actual_k - free_trans)
        hit_penalty = 0 if (free_hit or actual_k == 0) else (-4 * hits_taken)
        net_xi_pts = xi_pts + hit_penalty
        rem_bank = total_budget - chosen_squad['price'].sum()

        plans.append({
            'mode': mode,
            'k': actual_k,
            'hits_taken': hits_taken,
            'hit_penalty': hit_penalty,
            'xi_pts': round(xi_pts, 2),
            'net_xi_pts': round(net_xi_pts, 2),
            'rem_bank': round(max(0.0, rem_bank), 1),
            'out_df': out_df,
            'in_df': in_df,
            'chosen_squad': chosen_squad
        })

    if not plans:
        return None, []

    base_plan = next((p for p in plans if p['mode'] == 'hold' or p['k'] == 0), plans[0])
    base_net_pts = base_plan['net_xi_pts']
    for p in plans:
        p['raw_gain_vs_hold'] = round(p['xi_pts'] - base_plan['xi_pts'], 2)
        p['net_gain_vs_hold'] = round(p['net_xi_pts'] - base_net_pts, 2)
        if free_hit:
            p['decision_score'] = p['net_gain_vs_hold'] + (0.01 if p['mode'] == 'free_hit' else 0.0)
        else:
            p['decision_score'] = p['net_gain_vs_hold'] - (min_gain_per_transfer * p['k'])

    best_plan = max(plans, key=lambda x: x['decision_score'])
    return best_plan, plans
