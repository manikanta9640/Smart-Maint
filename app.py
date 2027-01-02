"""Interactive Streamlit Dashboard for SmartMaint (Microsoft SQL Server)."""

from __future__ import annotations

import json
import os
import smtplib

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from company_alerts import (
    SQL as ALERT_SQL,
    build_smtp_config,
    format_alert_email,
    send as send_alert_email,
    stock_alerts,
)
from db_config import get_connection, read_sql_df
from nl_assistant import answer_planning_question
from planner_engine import run_planner_pipeline
from seed_and_preprocess import seed_smartmaint_database

st.set_page_config(
    page_title="SmartMaint AI Spare Parts & Maintenance Planner",
    page_icon="⚙️",
    layout="wide",
)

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

st.title("AI-Based Spare Parts Demand & Maintenance Prioritization Planner")
st.caption("Connected to Azure SQL / Microsoft SQL Server (`SmartMaint`) via pyodbc.")

with st.sidebar:
    st.header("SQL Server Connection")
    srv = st.text_input("Server", value=os.getenv("SMARTMAINT_SERVER", r"localhost"))
    db_name = st.text_input("Database", value=os.getenv("SMARTMAINT_DB", "SmartMaint"))
    env_trusted = os.getenv("SMARTMAINT_TRUSTED", "").strip().lower()
    default_sql_login = (
        env_trusted in ("0", "false", "no")
        if env_trusted
        else bool(os.getenv("SMARTMAINT_USER", "").strip())
    )
    auth_mode = st.radio(
        "Authentication",
        ["Windows Auth", "SQL Server Login"],
        index=1 if default_sql_login else 0,
        horizontal=True,
    )
    sql_user = ""
    sql_pwd = ""
    use_trusted = auth_mode == "Windows Auth"
    if not use_trusted:
        sql_user = st.text_input("Username", value=os.getenv("SMARTMAINT_USER", "sa"))
        sql_pwd = st.text_input("Password", type="password", value=os.getenv("SMARTMAINT_PASSWORD", ""))

    st.divider()
    st.header("Scenario & Simulation Controls")
    horizon_days = st.slider("Forecast Horizon (Days)", min_value=14, max_value=60, value=30, step=7)
    demand_mult = st.slider("Production Demand Multiplier", min_value=0.7, max_value=1.6, value=1.0, step=0.1)
    lead_time_mult = st.slider("Supplier Delay Multiplier", min_value=0.8, max_value=2.0, value=1.0, step=0.1)

    recalc_clicked = st.button("Recalculate AI Plan", type="primary", use_container_width=True)
    reseed_clicked = st.button("Seed / Reset SmartMaint Data", use_container_width=True)

try:
    conn = get_connection(
        server=srv,
        database=db_name,
        username=sql_user,
        password=sql_pwd,
        trusted_connection=use_trusted,
    )
except Exception as exc:
    st.error(
        f"Could not connect to SQL Server `{srv}` / database `{db_name}`.\n\n"
        f"**Error:** `{exc}`\n\n"
        "Tip: Use `SmartMaint,1433` (Docker network), `<server>.database.windows.net,1433` (Azure SQL), or `localhost`."
    )
    st.stop()

try:
    if reseed_clicked:
        seed_smartmaint_database(conn)
        run_planner_pipeline(
            conn,
            horizon_days=horizon_days,
            demand_multiplier=demand_mult,
            lead_time_multiplier=lead_time_mult,
        )
        st.sidebar.success("SmartMaint seeded and AI plan computed.")
    elif recalc_clicked:
        run_planner_pipeline(
            conn,
            horizon_days=horizon_days,
            demand_multiplier=demand_mult,
            lead_time_multiplier=lead_time_mult,
        )
        st.sidebar.success("AI plan recalculated and saved to SQL Server.")

    # Auto-seed if tables are empty on first run
    asset_cnt_df = read_sql_df("SELECT COUNT(*) AS cnt FROM dbo.assets", conn)
    prio_cnt_df = read_sql_df("SELECT COUNT(*) AS cnt FROM dbo.maintenance_priorities", conn)
    if int(asset_cnt_df.iloc[0]["cnt"]) == 0:
        with st.spinner("Tables are empty — seeding SmartMaint with initial synthetic data..."):
            seed_smartmaint_database(conn)
            run_planner_pipeline(conn)
    elif int(prio_cnt_df.iloc[0]["cnt"]) == 0:
        with st.spinner("Computing initial AI priorities and forecasts..."):
            run_planner_pipeline(conn)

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

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("High-Risk Assets (>=50%)", high_risk_cnt, f"of {len(priorities_df)} monitored")
    c2.metric("Shortage Alerts (Crit/Warn)", critical_shortages, "parts needing action")
    c3.metric("Recommended Reorder Spend", f"${reorder_spend:,.0f}", "targeted urgent & routine")
    c4.metric("Carrying Cost Avoided", f"${holding_saved:,.0f}/yr", "via Hold recommendations")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "1. Maintenance Priorities",
        "2. Spare Parts Demand & Reorders",
        "3. Natural Language Assistant",
        "4. Data Preprocessing & SQL Server Explorer",
        "5. Send Alerts",
    ])

    with tab1:
        st.subheader("Asset Maintenance Priority Queue")
        tech_budget = st.slider("Available Technician Hours (Capacity Filter)", 4.0, 32.0, 12.0, 2.0)

        cum_hrs = 0.0
        in_budget = []
        for _, r in priorities_df.iterrows():
            if cum_hrs + float(r["estimated_hours_required"]) <= tech_budget:
                cum_hrs += float(r["estimated_hours_required"])
                in_budget.append("Yes")
            else:
                in_budget.append("Deferred")
        display_prio = priorities_df.copy()
        display_prio["fits_budget"] = in_budget

        st.dataframe(
            display_prio[
                [
                    "priority_rank", "asset_id", "asset_name", "production_line",
                    "criticality_tier", "failure_risk_score", "priority_score",
                    "estimated_hours_required", "parts_readiness_status", "fits_budget",
                    "recommended_action",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        col_left, col_right = st.columns([1.2, 1.0])
        with col_left:
            selected_asset = st.selectbox(
                "Inspect Asset Health & Sensor Signals",
                priorities_df["asset_id"].tolist(),
                format_func=lambda x: f"{x} — {priorities_df.loc[priorities_df['asset_id'] == x, 'asset_name'].iloc[0]}",
            )
            readings = read_sql_df(
                "SELECT recorded_at, vibration_mm_s, temperature_c, pressure_bar FROM dbo.equipment_readings WHERE asset_id = ? ORDER BY recorded_at",
                conn,
                params=(selected_asset,),
            )
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=readings["recorded_at"], y=readings["vibration_mm_s"], name="Vibration (mm/s)"))
            fig.add_trace(go.Scatter(x=readings["recorded_at"], y=readings["temperature_c"], name="Temperature (°C)", yaxis="y2"))
            fig.update_layout(
                title=f"90-Day Health Signals: {selected_asset}",
                yaxis=dict(title="Vibration (mm/s)"),
                yaxis2=dict(title="Temp (°C)", overlaying="y", side="right"),
                height=340,
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig, use_container_width=True)

        with col_right:
            sel_row = priorities_df[priorities_df["asset_id"] == selected_asset].iloc[0]
            st.markdown("#### Explainable Recommendation")
            st.info(sel_row["explanation_text"])
            st.json(json.loads(sel_row["explanation_factors_json"]))

    with tab2:
        st.subheader("Spare Parts Demand Outlook & Reorder Priorities")
        fig_demand = px.bar(
            forecasts_df,
            x="canonical_name",
            y=["stock_on_hand", "total_predicted_demand"],
            barmode="group",
            title="Current Stock vs. Predicted Demand (Next Horizon)",
            labels={"value": "Units", "canonical_name": "Spare Part", "variable": "Metric"},
        )
        fig_demand.update_layout(height=360, xaxis_tickangle=-30)
        st.plotly_chart(fig_demand, use_container_width=True)

        st.dataframe(
            forecasts_df[
                [
                    "part_id", "canonical_name", "abc_class", "ved_class",
                    "stock_on_hand", "open_po_qty", "scheduled_demand_qty",
                    "predicted_unscheduled_qty", "total_predicted_demand",
                    "effective_lead_time_days", "days_of_supply",
                    "shortage_alert_level", "reorder_urgency", "recommended_reorder_qty",
                    "explanation_text",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    with tab3:
        st.subheader("Natural Language Planning Support")
        st.caption("Ask about maintenance priorities, capacity budgets, part shortages, duplicate names, or supplier delays.")

        sample_qs = [
            "Which parts have critical shortages right now?",
            "Plan maintenance within 12 hours of technician capacity",
            "Why is AST-CNC-01 top priority?",
            "What if supplier lead times increase by 40%?",
            "Which parts are overstocked or on hold?",
            "Show cleaned duplicate part names",
        ]
        cols = st.columns(3)
        for i, sq in enumerate(sample_qs):
            if cols[i % 3].button(sq, use_container_width=True):
                st.session_state["nl_query"] = sq

        user_query = st.text_input(
            "Ask the Planner Assistant",
            value=st.session_state.get("nl_query", ""),
            placeholder="e.g., Plan maintenance within 12 hours or Why reorder PRT-101?",
        )
        if user_query:
            response_md = answer_planning_question(user_query, conn=conn)
            st.markdown(response_md)

    with tab4:
        st.subheader("Preprocessed Data & SmartMaint SQL Server Explorer")
        c_a, c_b = st.columns(2)
        with c_a:
            st.markdown("**Cleaned Duplicate Item Names (`dbo.part_aliases`)**")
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
            st.dataframe(aliases, use_container_width=True, hide_index=True)

        with c_b:
            st.markdown("**Grouped Maintenance Activities (`dbo.work_orders`)**")
            groups = read_sql_df(
                """
                SELECT activity_group, maintenance_type, COUNT(*) AS work_orders,
                       ROUND(AVG(downtime_hours), 1) AS avg_downtime_hrs
                FROM dbo.work_orders
                GROUP BY activity_group, maintenance_type
                ORDER BY work_orders DESC
                """,
                conn,
            )
            st.dataframe(groups, use_container_width=True, hide_index=True)

        table_choice = st.selectbox("Browse Any SmartMaint Table", ALLOWED_TABLES)
        if table_choice in ALLOWED_TABLES:
            preview_df = read_sql_df(f"SELECT TOP 100 * FROM dbo.{table_choice}", conn)
            st.dataframe(preview_df, use_container_width=True, hide_index=True)

    with tab5:
        st.subheader("Send Manual Email Alerts")
        st.caption(
            "Review live inventory alerts, select the parts to notify, configure SMTP details, "
            "and send emails manually. Credentials are never saved to disk or the database."
        )

        alert_mode = st.radio(
            "Alert Type",
            ["Stock Alerts", "Custom Message", "Test Email"],
            horizontal=True,
        )

        selected_alerts = pd.DataFrame()
        email_subject = ""
        email_body = ""
        can_send = True

        if alert_mode == "Stock Alerts":
            alert_days = st.slider(
                "Include parts running low within (days)",
                min_value=1,
                max_value=60,
                value=7,
                key="manual_alert_days",
            )
            raw_alert_data = read_sql_df(ALERT_SQL, conn)
            alerts_df = stock_alerts(raw_alert_data, alert_days) if not raw_alert_data.empty else pd.DataFrame()

            if alerts_df.empty:
                st.success(f"No active stock alerts for the next {alert_days} days.")
                can_send = False
            else:
                urgent_cnt = int((alerts_df["order"] <= 1).sum())
                a1, a2 = st.columns(2)
                a1.metric("Active Stock Alerts", len(alerts_df))
                a2.metric("Out of Stock / Below Safety", urgent_cnt)

                editor_cols = [
                    "part_id",
                    "canonical_name",
                    "Alert",
                    "stock_on_hand",
                    "reorder_point",
                    "safety_stock",
                    "open_po_qty",
                    "days_of_supply",
                    "shortage_alert_level",
                    "recommended_reorder_qty",
                ]
                editor_df = alerts_df[editor_cols].copy()
                editor_df.insert(0, "Send", True)

                st.markdown("**Select parts to include in the alert email:**")
                edited_alerts = st.data_editor(
                    editor_df,
                    use_container_width=True,
                    hide_index=True,
                    disabled=editor_cols,
                    column_config={
                        "Send": st.column_config.CheckboxColumn("Send", default=True),
                    },
                    key=f"manual_alerts_editor_{alert_days}",
                )
                chosen_ids = edited_alerts.loc[
                    edited_alerts["Send"].fillna(False).astype(bool), "part_id"
                ].tolist()
                selected_alerts = alerts_df[alerts_df["part_id"].isin(chosen_ids)]

                if selected_alerts.empty:
                    st.warning("Select at least one part above to send a stock alert email.")
                    can_send = False
                else:
                    custom_note = st.text_area(
                        "Optional note to include at the top of the email",
                        placeholder="e.g., Please review urgent bearing orders before today's shift handover.",
                        key="manual_alert_note",
                    )
                    default_subject, email_body = format_alert_email(selected_alerts, custom_note)
                    email_subject = st.text_input(
                        "Email Subject",
                        value=default_subject,
                        key=f"manual_alert_subject_{len(selected_alerts)}_{alert_days}",
                    )
                    with st.expander("Preview Email Message", expanded=True):
                        st.markdown(f"**Subject:** {email_subject}")
                        st.text(email_body)

        elif alert_mode == "Custom Message":
            email_subject = st.text_input(
                "Email Subject",
                placeholder="e.g., SmartMaint | Urgent maintenance alert for AST-CNC-01",
                key="custom_alert_subject",
            )
            email_body = st.text_area(
                "Alert Message",
                height=180,
                placeholder="Write the alert details to send to the maintenance team...",
                key="custom_alert_body",
            )
            if not email_subject.strip() or not email_body.strip():
                can_send = False

        else:
            email_subject = "SmartMaint email test"
            email_body = "Test only. No inventory information is included."
            st.info(f"**Subject:** {email_subject}\n\n{email_body}")

        env_smtp_host = os.getenv("SMARTMAINT_SMTP_HOST", "").strip()
        env_smtp_port_raw = os.getenv("SMARTMAINT_SMTP_PORT", "587").strip()
        env_smtp_port = 465 if env_smtp_port_raw == "465" else 587
        env_sender = os.getenv("SMARTMAINT_EMAIL_FROM", "").strip()
        env_recipient = os.getenv("SMARTMAINT_EMAIL_TO", "").strip()
        env_smtp_user = os.getenv("SMARTMAINT_SMTP_USER", "").strip()
        env_smtp_pwd = os.getenv("SMARTMAINT_SMTP_PASSWORD", "")

        has_smtp_defaults = all([env_smtp_host, env_sender, env_smtp_pwd])

        st.markdown("**Recipient & SMTP Configuration**")
        recipient_input = st.text_input(
            "Recipient Email(s)",
            value=env_recipient,
            placeholder="maintenance@company.com, buyer@company.com",
            help="Separate multiple email addresses with commas or semicolons.",
            key="alert_recipient_emails",
        )

        with st.expander("SMTP Email Settings", expanded=not has_smtp_defaults):
            sc1, sc2 = st.columns(2)
            with sc1:
                sender_input = st.text_input(
                    "Sender Email",
                    value=env_sender,
                    placeholder="alerts@company.com",
                    key="alert_sender_email",
                )
                smtp_host = st.text_input(
                    "SMTP Hostname",
                    value=env_smtp_host,
                    placeholder="smtp.gmail.com or smtp.office365.com",
                    key="alert_smtp_host",
                )
                smtp_port = st.selectbox(
                    "SMTP Port",
                    options=[587, 465],
                    index=1 if env_smtp_port == 465 else 0,
                    format_func=lambda p: "587 (STARTTLS)" if p == 587 else "465 (SSL)",
                    key="alert_smtp_port",
                )
            with sc2:
                smtp_user = st.text_input(
                    "SMTP Username (leave blank to use sender email)",
                    value=env_smtp_user,
                    key="alert_smtp_user",
                )
                smtp_pwd = st.text_input(
                    "SMTP Password / App Password",
                    type="password",
                    value=env_smtp_pwd,
                    key="alert_smtp_password",
                )

        send_clicked = st.button(
            "Send Alert Email",
            type="primary",
            disabled=not can_send,
            key="send_manual_alert_btn",
        )

        if send_clicked:
            try:
                cfg = build_smtp_config(
                    sender=sender_input,
                    to=recipient_input,
                    host=smtp_host,
                    port=smtp_port,
                    user=smtp_user,
                    password=smtp_pwd,
                )
                with st.spinner(f"Sending email to {len(cfg.recipients)} recipient(s)..."):
                    send_alert_email(cfg, email_subject, email_body)
                item_count = len(selected_alerts) if alert_mode == "Stock Alerts" else 0
                st.success(f"Alert email accepted by `{cfg.host}` for: {', '.join(cfg.recipients)}")
                history = st.session_state.setdefault("manual_alert_history", [])
                history.insert(
                    0,
                    {
                        "sent_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "type": alert_mode,
                        "recipients": ", ".join(cfg.recipients),
                        "parts_included": item_count,
                        "subject": email_subject.strip(),
                    },
                )
            except ValueError as exc:
                st.error(str(exc))
            except smtplib.SMTPAuthenticationError:
                st.error("SMTP login rejected. Check the sender account, username, and app password.")
            except smtplib.SMTPException as exc:
                st.error(f"SMTP error: {type(exc).__name__}: {exc}")
            except OSError as exc:
                st.error(f"Could not connect to SMTP server `{smtp_host}:{smtp_port}`: {exc}")

        history = st.session_state.get("manual_alert_history", [])
        if history:
            st.markdown("**Sent in This Session**")
            st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
finally:
    conn.close()
