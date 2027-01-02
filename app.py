"""Interactive Streamlit Dashboard for SmartMaint (Microsoft SQL Server / PostgreSQL / SQLite)."""

from __future__ import annotations

import json
import threading

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from auth import require_login
from data_entry import render_entry
from db_config import get_connection, read_sql_df
from nl_assistant import answer_planning_question
from planner_engine import run_planner_pipeline
from seed_and_preprocess import seed_smartmaint_database
from styles import (
    inject_custom_styles,
    make_risk_gauge,
    render_capacity_bar,
    render_hero_header,
    render_sidebar_brand,
    render_sidebar_delta_note,
    render_sidebar_pulse,
    render_stat_strip,
    style_activity_groups_table,
    style_aliases_table,
    style_demand_chart,
    style_explorer_table,
    style_forecasts_table,
    style_generic_chart,
    style_health_chart,
    style_priorities_table,
)
from web_alerts import count_unread_alerts, render_alerts

st.set_page_config(
    page_title="SmartMaint AI Spare Parts & Maintenance Planner",
    page_icon="⚙️",
    layout="wide",
)
inject_custom_styles()

ALLOWED_TABLES = [
    "assets",
    "spare_parts",
    "part_aliases",
    "asset_spare_parts",
    "vendors",
    "vendor_parts",
    "production_schedules",
    "work_orders",
    "work_order_parts",
    "equipment_readings",
    "maintenance_priorities",
    "demand_forecasts_and_alerts",
]


@st.cache_resource
def planner_lock():
    """Stops two visitors rewriting the plan tables at the same moment."""
    return threading.Lock()


render_hero_header(
    "⚙️ AI-Based Spare Parts Demand & Maintenance Prioritization Planner",
    "Forecasts, shortage alerts and maintenance priorities for maintenance and stores teams.",
    pills=["Predictive Risk Scoring", "Demand Forecasting", "In-App & Email Alerts", "NL Planning Assistant"],
)

st.session_state.setdefault("sb_horizon", 30)
st.session_state.setdefault("sb_demand", 1.0)
st.session_state.setdefault("sb_lead", 1.0)


def _apply_scenario(horizon: int, demand: float, lead: float) -> None:
    st.session_state["sb_horizon"] = horizon
    st.session_state["sb_demand"] = demand
    st.session_state["sb_lead"] = lead


is_baseline_now = (
    st.session_state["sb_horizon"] == 30
    and abs(float(st.session_state["sb_demand"]) - 1.0) < 1e-6
    and abs(float(st.session_state["sb_lead"]) - 1.0) < 1e-6
)
render_sidebar_brand(is_default=is_baseline_now)

try:
    conn = get_connection()
except Exception as exc:
    print(f"Database connection failed: {exc}")
    st.error("Could not connect to the database. Please contact the administrator.")
    st.stop()

try:
    user = require_login(conn)
    nav_options = ["Dashboard", "Enter data"] if user["role"] != "viewer" else ["Dashboard"]
    if st.session_state.get("sb_page") not in nav_options:
        st.session_state["sb_page"] = "Dashboard"
    with st.sidebar:
        st.markdown('<div class="sm-sb-section">Navigation</div>', unsafe_allow_html=True)
        page = st.radio("Page", nav_options, key="sb_page", label_visibility="collapsed")
        sidebar_pulse_slot = st.empty()

    if page == "Enter data":
        st.sidebar.divider()
        st.sidebar.info("Switch to **Dashboard** to run what-if scenarios, view forecasts, and send alerts.")
        render_entry(conn)
        st.stop()

    with st.sidebar:
        st.divider()
        st.markdown('<div class="sm-sb-section">Quick Scenario Presets</div>', unsafe_allow_html=True)
        p1, p2, p3 = st.columns(3)
        p1.button("Base", on_click=_apply_scenario, args=(30, 1.0, 1.0), width="stretch", help="Default 30d, 1.0x demand, 1.0x delay")
        p2.button("Peak", on_click=_apply_scenario, args=(44, 1.3, 1.1), width="stretch", help="Peak load: 44d, 1.3x demand, 1.1x delay")
        p3.button("Delay", on_click=_apply_scenario, args=(58, 1.1, 1.6), width="stretch", help="Supply delay: 58d, 1.1x demand, 1.6x delay")

        st.markdown('<div class="sm-sb-section">Simulation Controls</div>', unsafe_allow_html=True)
        horizon_days = st.slider("Forecast Horizon (Days)", min_value=14, max_value=60, step=7, key="sb_horizon")
        demand_mult = st.slider("Production Demand Multiplier", min_value=0.7, max_value=1.6, step=0.1, key="sb_demand")
        lead_time_mult = st.slider("Supplier Delay Multiplier", min_value=0.8, max_value=2.0, step=0.1, key="sb_lead")
        render_sidebar_delta_note(horizon_days, demand_mult, lead_time_mult)

        a1, a2 = st.columns([1.4, 1.0])
        recalc_clicked = a1.button("Recalculate", type="primary", width="stretch")
        a2.button("Reset", on_click=_apply_scenario, args=(30, 1.0, 1.0), disabled=is_baseline_now, width="stretch")

        if user["role"] in ("admin", "editor"):
            if st.button("🚨 Draft Urgent Alert", key="sb_quick_alert", width="stretch"):
                st.session_state["sm_alert_prefill"] = {
                    "severity": "Critical",
                    "subject": "Urgent Maintenance / Stock Review",
                    "message": "Please review current high-risk assets and critical spare shortages on the dashboard.",
                    "asset_id": None,
                    "part_id": None,
                }
                st.rerun()

        reseed_clicked = False
        if user["role"] == "admin":
            st.divider()
            with st.expander("Sample Data Tools (admin)"):
                confirm = st.checkbox("Yes, erase all data and load sample data")
                reseed_clicked = st.button("Load sample data", disabled=not confirm, width="stretch")

    def count(table):
        return int(read_sql_df(f"SELECT COUNT(*) AS cnt FROM dbo.{table}", conn).iloc[0]["cnt"])

    if reseed_clicked and user["role"] == "admin":
        seed_smartmaint_database(conn)
        st.toast("Sample data loaded successfully!", icon="✅")
    if recalc_clicked:
        st.toast(f"AI plan recalculated ({horizon_days}d, {demand_mult:.1f}x demand, {lead_time_mult:.1f}x delay).", icon="⚙️")

    if not count("assets") or not count("spare_parts"):
        st.info("No data yet. Open 'Enter data' and add at least one asset and one spare part.")
        st.stop()

    # Always recompute so newly entered data shows up
    with planner_lock():
        run_planner_pipeline(
            conn,
            horizon_days=horizon_days,
            demand_multiplier=demand_mult,
            lead_time_multiplier=lead_time_mult,
        )

    render_alerts(
        conn,
        user["role"],
        (horizon_days, demand_mult, lead_time_mult) == (30, 1.0, 1.0),
        username=user["name"],
    )

    priorities_df = read_sql_df(
        """
        SELECT mp.*, a.asset_name, a.production_line, a.criticality_tier, a.downtime_cost_per_hour
        FROM dbo.maintenance_priorities mp
        JOIN dbo.assets a ON mp.asset_id = a.asset_id
        ORDER BY mp.priority_rank ASC
        """,
        conn,
    )
    forecasts_df = read_sql_df(
        """
        SELECT dfa.*, sp.canonical_name, sp.category, sp.stock_on_hand, sp.open_po_qty,
               sp.unit_cost, sp.abc_class, sp.ved_class
        FROM dbo.demand_forecasts_and_alerts dfa
        JOIN dbo.spare_parts sp ON dfa.part_id = sp.part_id
        ORDER BY CASE dfa.reorder_urgency
            WHEN 'Emergency' THEN 0
            WHEN 'Urgent' THEN 1
            WHEN 'Routine' THEN 2
            ELSE 3
        END, dfa.days_of_supply ASC
        """,
        conn,
    )

    high_risk_cnt = int((priorities_df["failure_risk_score"] >= 50).sum())
    critical_shortages = int((forecasts_df["shortage_alert_level"].isin(["Critical", "Warning"])).sum())
    reorder_spend = float((forecasts_df["recommended_reorder_qty"] * forecasts_df["unit_cost"]).sum())
    holding_saved = float(forecasts_df["estimated_holding_cost_saved"].sum())
    unread_sidebar_cnt = count_unread_alerts(conn, user["role"], user["name"])
    render_sidebar_pulse(
        sidebar_pulse_slot,
        assets_cnt=len(priorities_df),
        high_risk_cnt=high_risk_cnt,
        shortage_cnt=critical_shortages,
        unread_cnt=unread_sidebar_cnt,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("High-Risk Assets (score 50+)", high_risk_cnt, f"of {len(priorities_df)} monitored")
    c2.metric("Shortage Alerts (Crit/Warn)", critical_shortages, "parts needing action")
    c3.metric("Recommended Reorder Spend", f"${reorder_spend:,.0f}", "targeted urgent & routine")
    c4.metric("Carrying Cost Avoided", f"${holding_saved:,.0f}/yr", "via Hold recommendations")

    can_send_alert = user["role"] in ("admin", "editor")

    tab1, tab2, tab3, tab4 = st.tabs([
        "1. Maintenance Priorities",
        "2. Spare Parts Demand & Reorders",
        "3. Natural Language Assistant",
        "4. Data Preprocessing & Explorer",
    ])

    # ==========================================================================
    # TAB 1: Interactive Maintenance Priorities
    # ==========================================================================
    with tab1:
        st.subheader("Asset Maintenance Priority Queue")
        tech_budget = st.slider("Available Technician Hours (Capacity Filter)", 4.0, 32.0, 12.0, 2.0)

        cum_hrs = 0.0
        in_budget = []
        for _, r in priorities_df.iterrows():
            hrs = float(r["estimated_hours_required"])
            if cum_hrs + hrs <= tech_budget:
                cum_hrs += hrs
                in_budget.append("Yes")
            else:
                in_budget.append("Deferred")
        display_prio = priorities_df.copy()
        display_prio["fits_budget"] = in_budget

        fit_cnt = int((display_prio["fits_budget"] == "Yes").sum())
        defer_cnt = len(display_prio) - fit_cnt
        render_capacity_bar(cum_hrs, tech_budget, fit_cnt, defer_cnt)

        # Interactive filter controls
        pf1, pf2, pf3, pf4, pf5 = st.columns([1.4, 1.0, 1.0, 1.0, 0.9])
        prio_search = pf1.text_input("Search assets", placeholder="ID, name, or action...", key="prio_search").strip().lower()
        line_opts = sorted(display_prio["production_line"].dropna().astype(str).unique().tolist())
        sel_lines = pf2.multiselect("Production Line", line_opts, default=line_opts, key="prio_lines")
        crit_opts = [c for c in ["Critical", "High", "Medium", "Low"] if c in set(display_prio["criticality_tier"].astype(str))]
        sel_crit = pf3.multiselect("Criticality", crit_opts, default=crit_opts, key="prio_crit")
        ready_opts = [r for r in ["Shortage", "At Risk", "Ready"] if r in set(display_prio["parts_readiness_status"].astype(str))]
        sel_ready = pf4.multiselect("Parts Readiness", ready_opts, default=ready_opts, key="prio_ready")
        only_fit = pf5.checkbox("Fits budget only", value=False, key="prio_only_fit")

        filtered_prio = display_prio[
            display_prio["production_line"].astype(str).isin(sel_lines)
            & display_prio["criticality_tier"].astype(str).isin(sel_crit)
            & display_prio["parts_readiness_status"].astype(str).isin(sel_ready)
        ]
        if only_fit:
            filtered_prio = filtered_prio[filtered_prio["fits_budget"] == "Yes"]
        if prio_search:
            hay = (
                filtered_prio["asset_id"].astype(str)
                + " "
                + filtered_prio["asset_name"].astype(str)
                + " "
                + filtered_prio["recommended_action"].astype(str)
            ).str.lower()
            filtered_prio = filtered_prio[hay.str.contains(prio_search, na=False, regex=False)]

        prio_cols = [
            "priority_rank", "asset_id", "asset_name", "production_line",
            "criticality_tier", "failure_risk_score", "priority_score",
            "estimated_hours_required", "parts_readiness_status", "fits_budget",
            "recommended_action",
        ]
        dl_col, info_col = st.columns([1.2, 3.8])
        dl_col.download_button(
            "Download Priority Queue CSV",
            filtered_prio[prio_cols].to_csv(index=False).encode("utf-8"),
            "maintenance_priorities.csv",
            "text/csv",
            width="stretch",
            disabled=filtered_prio.empty,
        )
        with info_col:
            render_stat_strip([
                ("Showing", f"{len(filtered_prio)} / {len(display_prio)} assets"),
                ("Avg Risk", f"{filtered_prio['failure_risk_score'].mean():.1f}" if not filtered_prio.empty else "—"),
                ("Total Est. Hrs", f"{filtered_prio['estimated_hours_required'].sum():.1f} hrs" if not filtered_prio.empty else "0.0 hrs"),
            ])

        if filtered_prio.empty:
            st.info("No assets match your current filters. Clear a filter or search term to view results.")
        else:
            st.dataframe(
                style_priorities_table(filtered_prio[prio_cols]),
                width="stretch",
                hide_index=True,
            )

            # Interactive Priority Score Comparison Chart
            fig_prio = px.bar(
                filtered_prio.sort_values("priority_score", ascending=True),
                x="priority_score",
                y="asset_name",
                color="parts_readiness_status",
                orientation="h",
                title="Priority Score Ranking by Parts Readiness",
                color_discrete_map={"Shortage": "#dc2626", "At Risk": "#d97706", "Ready": "#059669"},
                hover_data=["asset_id", "criticality_tier", "failure_risk_score", "estimated_hours_required", "fits_budget"],
                labels={"priority_score": "Priority Score", "asset_name": "Asset", "parts_readiness_status": "Parts"},
            )
            fig_prio.update_layout(height=max(240, min(420, 48 * len(filtered_prio) + 90)))
            st.plotly_chart(style_generic_chart(fig_prio), width="stretch")

            st.divider()
            col_left, col_right = st.columns([1.25, 1.0])
            with col_left:
                selected_asset = st.selectbox(
                    "Inspect Asset Health & Sensor Signals",
                    filtered_prio["asset_id"].tolist(),
                    format_func=lambda x: f"{x} — {filtered_prio.loc[filtered_prio['asset_id'] == x, 'asset_name'].iloc[0]}",
                )
                sc1, sc2 = st.columns([1.5, 1.0])
                sensors = sc1.multiselect(
                    "Signals to plot",
                    ["Vibration (mm/s)", "Temperature (°C)", "Pressure (bar)"],
                    default=["Vibration (mm/s)", "Temperature (°C)"],
                    key="sensor_signals",
                )
                lookback = sc2.select_slider("Window", options=[14, 30, 60, 90], value=90, format_func=lambda d: f"{d}d", key="sensor_window")

                readings = read_sql_df(
                    "SELECT recorded_at, vibration_mm_s, temperature_c, pressure_bar FROM dbo.equipment_readings WHERE asset_id = ? ORDER BY recorded_at",
                    conn,
                    params=(selected_asset,),
                )
                if readings.empty or not sensors:
                    st.info("No sensor readings available for this selection.")
                else:
                    readings = readings.tail(int(lookback))
                    fig = go.Figure()
                    if "Vibration (mm/s)" in sensors:
                        fig.add_trace(go.Scatter(x=readings["recorded_at"], y=readings["vibration_mm_s"], name="Vibration (mm/s)"))
                    if "Temperature (°C)" in sensors:
                        fig.add_trace(go.Scatter(x=readings["recorded_at"], y=readings["temperature_c"], name="Temperature (°C)", yaxis="y2"))
                    if "Pressure (bar)" in sensors:
                        fig.add_trace(go.Scatter(x=readings["recorded_at"], y=readings["pressure_bar"], name="Pressure (bar)"))
                    fig.update_layout(
                        title=f"{lookback}-Day Health Signals: {selected_asset}",
                        yaxis=dict(title="Vibration / Pressure"),
                        yaxis2=dict(title="Temp (°C)", overlaying="y", side="right"),
                        height=330,
                    )
                    st.plotly_chart(style_health_chart(fig), width="stretch")

            with col_right:
                sel_row = filtered_prio[filtered_prio["asset_id"] == selected_asset].iloc[0]
                st.plotly_chart(
                    make_risk_gauge(sel_row["failure_risk_score"], f"Failure Risk — {selected_asset}"),
                    width="stretch",
                )
                st.markdown("#### Explainable Recommendation")
                st.info(sel_row["explanation_text"])
                if can_send_alert:
                    if st.button(f"Draft Alert for {selected_asset}", key=f"flag_asset_{selected_asset}", width="stretch"):
                        st.session_state["sm_alert_prefill"] = {
                            "severity": "Critical" if float(sel_row["failure_risk_score"]) >= 70 else "Warning",
                            "subject": f"Maintenance Alert: {sel_row['asset_name']} ({selected_asset})",
                            "message": (
                                f"Priority Rank #{sel_row['priority_rank']} | Risk Score: {sel_row['failure_risk_score']} | "
                                f"Parts: {sel_row['parts_readiness_status']}\n"
                                f"Recommended Action: {sel_row['recommended_action']}\n\n"
                                f"Reason: {sel_row['explanation_text']}"
                            ),
                            "asset_id": str(selected_asset),
                            "part_id": None,
                        }
                        st.rerun()
                with st.expander("View Diagnostic Factors JSON"):
                    st.json(json.loads(sel_row["explanation_factors_json"]))

    # ==========================================================================
    # TAB 2: Interactive Spare Parts Demand & Reorders
    # ==========================================================================
    with tab2:
        st.subheader("Spare Parts Demand Outlook & Reorder Priorities")

        ff1, ff2, ff3, ff4, ff5 = st.columns([1.4, 1.0, 1.0, 0.8, 0.8])
        part_search = ff1.text_input("Search parts", placeholder="Part ID, name, or category...", key="fc_search").strip().lower()
        lvl_opts = [x for x in ["Critical", "Warning", "Watch", "Healthy"] if x in set(forecasts_df["shortage_alert_level"].astype(str))]
        sel_lvl = ff2.multiselect("Alert Level", lvl_opts, default=lvl_opts, key="fc_lvl")
        urg_opts = [x for x in ["Emergency", "Urgent", "Routine", "Hold"] if x in set(forecasts_df["reorder_urgency"].astype(str))]
        sel_urg = ff3.multiselect("Urgency", urg_opts, default=urg_opts, key="fc_urg")
        abc_opts = sorted(forecasts_df["abc_class"].dropna().astype(str).unique().tolist())
        sel_abc = ff4.multiselect("ABC", abc_opts, default=abc_opts, key="fc_abc")
        ved_opts = sorted(forecasts_df["ved_class"].dropna().astype(str).unique().tolist())
        sel_ved = ff5.multiselect("VED", ved_opts, default=ved_opts, key="fc_ved")

        filtered_fc = forecasts_df[
            forecasts_df["shortage_alert_level"].astype(str).isin(sel_lvl)
            & forecasts_df["reorder_urgency"].astype(str).isin(sel_urg)
            & forecasts_df["abc_class"].astype(str).isin(sel_abc)
            & forecasts_df["ved_class"].astype(str).isin(sel_ved)
        ].copy()
        if part_search:
            hay_p = (
                filtered_fc["part_id"].astype(str)
                + " "
                + filtered_fc["canonical_name"].astype(str)
                + " "
                + filtered_fc["category"].astype(str)
            ).str.lower()
            filtered_fc = filtered_fc[hay_p.str.contains(part_search, na=False, regex=False)]

        filtered_fc["estimated_order_cost"] = filtered_fc["recommended_reorder_qty"] * filtered_fc["unit_cost"]

        forecast_cols = [
            "part_id", "canonical_name", "abc_class", "ved_class",
            "stock_on_hand", "open_po_qty", "scheduled_demand_qty",
            "predicted_unscheduled_qty", "total_predicted_demand",
            "effective_lead_time_days", "days_of_supply",
            "shortage_alert_level", "reorder_urgency", "recommended_reorder_qty",
            "explanation_text",
        ]

        fd_col, fs_col = st.columns([1.2, 3.8])
        fd_col.download_button(
            "Download Reorder Plan CSV",
            filtered_fc[forecast_cols + ["estimated_order_cost"]].to_csv(index=False).encode("utf-8"),
            "spare_parts_reorder_plan.csv",
            "text/csv",
            width="stretch",
            disabled=filtered_fc.empty,
        )
        with fs_col:
            render_stat_strip([
                ("Showing", f"{len(filtered_fc)} / {len(forecasts_df)} parts"),
                ("Total Reorder Units", f"{int(filtered_fc['recommended_reorder_qty'].sum())}"),
                ("Filtered Order Cost", f"${filtered_fc['estimated_order_cost'].sum():,.0f}"),
            ])

        if filtered_fc.empty:
            st.info("No spare parts match your current filters.")
        else:
            chart_mode = st.radio(
                "Chart View",
                ["Stock vs. Predicted Demand", "Days of Supply vs. Lead Time", "Estimated Reorder Cost"],
                horizontal=True,
                key="fc_chart_mode",
            )
            if chart_mode == "Stock vs. Predicted Demand":
                fig_demand = px.bar(
                    filtered_fc,
                    x="canonical_name",
                    y=["stock_on_hand", "total_predicted_demand"],
                    barmode="group",
                    title=f"Current Stock vs. Predicted Demand ({horizon_days}d Horizon)",
                    labels={"value": "Units", "canonical_name": "Spare Part", "variable": "Metric"},
                )
                fig_demand.update_layout(height=360)
                st.plotly_chart(style_demand_chart(fig_demand), width="stretch")
            elif chart_mode == "Days of Supply vs. Lead Time":
                fig_cov = px.bar(
                    filtered_fc,
                    x="canonical_name",
                    y=["days_of_supply", "effective_lead_time_days"],
                    barmode="group",
                    title="Days of Supply vs. Effective Supplier Lead Time",
                    color_discrete_map={"days_of_supply": "#2563eb", "effective_lead_time_days": "#dc2626"},
                    labels={"value": "Days", "canonical_name": "Spare Part", "variable": "Metric"},
                )
                fig_cov.update_layout(height=360, xaxis_tickangle=-25)
                st.plotly_chart(style_generic_chart(fig_cov), width="stretch")
            else:
                fig_cost = px.bar(
                    filtered_fc,
                    x="canonical_name",
                    y="estimated_order_cost",
                    color="reorder_urgency",
                    title="Recommended Reorder Spend by Part ($)",
                    color_discrete_map={"Emergency": "#991b1b", "Urgent": "#ea580c", "Routine": "#2563eb", "Hold": "#059669"},
                    labels={"estimated_order_cost": "Order Cost ($)", "canonical_name": "Spare Part", "reorder_urgency": "Urgency"},
                )
                fig_cost.update_layout(height=360, xaxis_tickangle=-25)
                st.plotly_chart(style_generic_chart(fig_cost), width="stretch")

            st.dataframe(
                style_forecasts_table(filtered_fc[forecast_cols]),
                width="stretch",
                hide_index=True,
            )

            # Interactive Part Deep-Dive Inspector
            with st.expander("🔍 Inspect Single Spare Part & Draft Alert", expanded=False):
                sel_pid = st.selectbox(
                    "Select Spare Part",
                    filtered_fc["part_id"].tolist(),
                    format_func=lambda p: f"{p} — {filtered_fc.loc[filtered_fc['part_id'] == p, 'canonical_name'].iloc[0]}",
                    key="fc_inspect_pid",
                )
                prow = filtered_fc[filtered_fc["part_id"] == sel_pid].iloc[0]
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Stock / Open PO", f"{int(prow['stock_on_hand'])} / {int(prow['open_po_qty'])}")
                m2.metric("Days of Supply", f"{float(prow['days_of_supply']):.1f} d", f"Lead: {int(prow['effective_lead_time_days'])} d")
                m3.metric("Reorder Qty", f"{int(prow['recommended_reorder_qty'])}", prow["reorder_urgency"])
                m4.metric("Est. Order Cost", f"${float(prow['estimated_order_cost']):,.0f}")
                st.info(prow["explanation_text"])
                if can_send_alert:
                    if st.button(f"Draft Alert for {sel_pid}", key=f"flag_part_{sel_pid}", type="primary"):
                        st.session_state["sm_alert_prefill"] = {
                            "severity": "Critical" if prow["shortage_alert_level"] == "Critical" else "Warning",
                            "subject": f"{prow['shortage_alert_level']} Stock Alert: {prow['canonical_name']} ({sel_pid})",
                            "message": (
                                f"Urgency: {prow['reorder_urgency']} | Stock: {int(prow['stock_on_hand'])} | "
                                f"Open PO: {int(prow['open_po_qty'])}\n"
                                f"Suggested Reorder Qty: {int(prow['recommended_reorder_qty'])} "
                                f"(Est. ${float(prow['estimated_order_cost']):,.0f})\n\n"
                                f"Reason: {prow['explanation_text']}"
                            ),
                            "part_id": str(sel_pid),
                            "asset_id": None,
                        }
                        st.rerun()

    # ==========================================================================
    # TAB 3: Interactive Natural Language Planning Chat
    # ==========================================================================
    with tab3:
        st.subheader("Natural Language Planning Support")
        st.caption("Click a quick prompt or type any question to chat with your live maintenance & inventory data.")

        st.session_state.setdefault("nl_history", [])
        sample_qs = [
            "Which parts have critical shortages right now?",
            "Plan maintenance within 12 hours of technician capacity",
            "Why is AST-CNC-01 top priority?",
            "What if supplier lead times increase by 40%?",
            "Which parts are overstocked or on hold?",
            "Show cleaned duplicate part names",
            "What can we postpone?",
        ]
        triggered_q = None
        cols = st.columns(3)
        for i, sq in enumerate(sample_qs):
            if cols[i % 3].button(sq, key=f"nl_btn_{i}", width="stretch"):
                triggered_q = sq

        hq1, hq2 = st.columns([4.2, 1.0])
        user_query = hq1.text_input(
            "Ask the Planner Assistant",
            value="",
            placeholder="e.g., Plan maintenance within 12 hours or Why reorder PRT-101?",
            key="nl_text_box",
        )
        ask_clicked = hq2.button("Ask", type="primary", width="stretch")
        if ask_clicked and user_query.strip():
            triggered_q = user_query.strip()

        if triggered_q:
            reply_md = answer_planning_question(triggered_q, conn=conn)
            st.session_state["nl_history"].append({"q": triggered_q, "a": reply_md})
            st.session_state["nl_query"] = triggered_q

        if st.session_state["nl_history"]:
            ch_head, ch_clr = st.columns([4.2, 1.0])
            ch_head.caption(f"Conversation ({len(st.session_state['nl_history'])} question(s))")
            if ch_clr.button("Clear Chat", key="nl_clear", width="stretch"):
                st.session_state["nl_history"] = []
                st.rerun()
            for item in reversed(st.session_state["nl_history"]):
                with st.chat_message("user"):
                    st.markdown(item["q"])
                with st.chat_message("assistant"):
                    st.markdown(item["a"])
        else:
            st.info("Try clicking one of the quick prompts above or typing a question to start a conversation.")

    # ==========================================================================
    # TAB 4: Interactive Data Preprocessing & Explorer
    # ==========================================================================
    with tab4:
        st.subheader("Preprocessed Data & SmartMaint Database Explorer")
        aliases = read_sql_df(
            """
            SELECT pa.raw_name, pa.canonical_part_id, sp.canonical_name, pa.match_confidence
            FROM dbo.part_aliases pa
            JOIN dbo.spare_parts sp ON pa.canonical_part_id = sp.part_id
            WHERE pa.match_confidence < 1.0
            ORDER BY pa.match_confidence DESC
            """,
            conn,
        )
        groups = read_sql_df(
            """
            SELECT activity_group, maintenance_type, COUNT(*) AS work_orders,
                   ROUND(CAST(AVG(downtime_hours) AS NUMERIC), 1) AS avg_downtime_hrs
            FROM dbo.work_orders
            GROUP BY activity_group, maintenance_type
            ORDER BY work_orders DESC
            """,
            conn,
        )

        render_stat_strip([
            ("Normalized Aliases", str(len(aliases))),
            ("Activity Groups", str(len(groups))),
            ("Total Work Orders", str(int(groups["work_orders"].sum())) if not groups.empty else "0"),
        ])

        c_a, c_b = st.columns(2)
        with c_a:
            st.markdown("**Cleaned Duplicate Item Names (`dbo.part_aliases`)**")
            st.dataframe(style_aliases_table(aliases), width="stretch", hide_index=True)

        with c_b:
            st.markdown("**Grouped Maintenance Activities (`dbo.work_orders`)**")
            st.dataframe(style_activity_groups_table(groups), width="stretch", hide_index=True)

        if not groups.empty:
            fig_grp = px.bar(
                groups,
                x="activity_group",
                y="work_orders",
                color="maintenance_type",
                title="Work Orders by Activity Group & Maintenance Type",
                color_discrete_map={"Emergency": "#dc2626", "Corrective": "#ea580c", "Preventive": "#2563eb"},
                hover_data=["avg_downtime_hrs"],
                labels={"activity_group": "Activity Group", "work_orders": "Work Orders", "maintenance_type": "Type"},
            )
            fig_grp.update_layout(height=320, xaxis_tickangle=-20)
            st.plotly_chart(style_generic_chart(fig_grp), width="stretch")

        st.divider()
        ex1, ex2, ex3 = st.columns([1.8, 1.5, 1.0])
        table_choice = ex1.selectbox("Browse Any SmartMaint Table", ALLOWED_TABLES)
        ex_search = ex2.text_input("Filter rows", placeholder="Type any value to filter...", key="explorer_search").strip().lower()
        row_limit = ex3.select_slider("Max rows", options=[10, 25, 50, 100], value=100, key="explorer_limit")

        if table_choice in ALLOWED_TABLES:
            preview_df = read_sql_df(f"SELECT TOP {int(row_limit)} * FROM dbo.{table_choice}", conn)
            if ex_search and not preview_df.empty:
                mask = preview_df.astype(str).apply(lambda col: col.str.lower().str.contains(ex_search, na=False, regex=False)).any(axis=1)
                preview_df = preview_df[mask]
            ed1, ed2 = st.columns([1.2, 3.8])
            ed1.download_button(
                f"Download {table_choice}.csv",
                preview_df.to_csv(index=False).encode("utf-8"),
                f"{table_choice}.csv",
                "text/csv",
                width="stretch",
                disabled=preview_df.empty,
            )
            ed2.caption(f"Showing **{len(preview_df)}** row(s) from `dbo.{table_choice}`")
            st.dataframe(style_explorer_table(preview_df), width="stretch", hide_index=True)
finally:
    conn.close()
