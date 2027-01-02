"""In-website stock alerts and manual alert sender for SmartMaint (In-App & optional Email)."""

from __future__ import annotations

import html
import smtplib
from datetime import datetime
from email.headerregistry import Address
from types import SimpleNamespace

import pandas as pd
import streamlit as st

import company_alerts
from db_config import read_sql_df, setting
from styles import style_stock_alerts_table

SEVERITIES = ["Critical", "Warning", "Info"]
CHANNELS = ["In-App", "In-App + Email", "Email"]


def _db_kind(conn) -> str:
    return getattr(conn, "kind", "mssql")


def ensure_alerts_table(conn) -> None:
    """Create dbo.manual_alerts if it does not already exist (SQLite, PostgreSQL, SQL Server)."""
    kind = _db_kind(conn)
    cur = conn.cursor()
    try:
        if kind == "mssql":
            cur.execute(
                """
                IF OBJECT_ID('dbo.manual_alerts', 'U') IS NULL
                CREATE TABLE dbo.manual_alerts (
                    alert_id INT IDENTITY(1,1) PRIMARY KEY,
                    created_at DATETIME2 NOT NULL,
                    created_by VARCHAR(50) NOT NULL,
                    recipient_scope VARCHAR(150) NOT NULL,
                    part_id VARCHAR(50) NULL,
                    asset_id VARCHAR(50) NULL,
                    severity VARCHAR(20) NOT NULL,
                    channel VARCHAR(30) NOT NULL,
                    subject VARCHAR(200) NOT NULL,
                    message NVARCHAR(MAX) NOT NULL,
                    delivery_status VARCHAR(120) NOT NULL,
                    acknowledged BIT NOT NULL DEFAULT 0,
                    acknowledged_by VARCHAR(50) NULL,
                    acknowledged_at DATETIME2 NULL
                )
                """
            )
        elif kind == "postgres":
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS dbo.manual_alerts (
                    alert_id SERIAL PRIMARY KEY,
                    created_at TIMESTAMP NOT NULL,
                    created_by VARCHAR(50) NOT NULL,
                    recipient_scope VARCHAR(150) NOT NULL,
                    part_id VARCHAR(50),
                    asset_id VARCHAR(50),
                    severity VARCHAR(20) NOT NULL,
                    channel VARCHAR(30) NOT NULL,
                    subject VARCHAR(200) NOT NULL,
                    message TEXT NOT NULL,
                    delivery_status VARCHAR(120) NOT NULL,
                    acknowledged SMALLINT NOT NULL DEFAULT 0,
                    acknowledged_by VARCHAR(50),
                    acknowledged_at TIMESTAMP
                )
                """
            )
        else:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS dbo.manual_alerts (
                    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TIMESTAMP NOT NULL,
                    created_by VARCHAR(50) NOT NULL,
                    recipient_scope VARCHAR(150) NOT NULL,
                    part_id VARCHAR(50),
                    asset_id VARCHAR(50),
                    severity VARCHAR(20) NOT NULL,
                    channel VARCHAR(30) NOT NULL,
                    subject VARCHAR(200) NOT NULL,
                    message TEXT NOT NULL,
                    delivery_status VARCHAR(120) NOT NULL,
                    acknowledged SMALLINT NOT NULL DEFAULT 0,
                    acknowledged_by VARCHAR(50),
                    acknowledged_at TIMESTAMP
                )
                """
            )
        conn.commit()
    finally:
        cur.close()


def _safe_list(conn, query: str, col: str) -> list[str]:
    try:
        df = read_sql_df(query, conn)
        if df.empty or col not in df.columns:
            return []
        return [str(v) for v in df[col].dropna().tolist()]
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return []


def _insert_manual_alert(
    conn,
    *,
    created_by: str,
    recipient_scope: str,
    part_id: str | None,
    asset_id: str | None,
    severity: str,
    channel: str,
    subject: str,
    message: str,
    delivery_status: str,
) -> None:
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO dbo.manual_alerts (
                created_at, created_by, recipient_scope, part_id, asset_id,
                severity, channel, subject, message, delivery_status, acknowledged
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().replace(microsecond=0),
                created_by[:50],
                recipient_scope[:150],
                part_id or None,
                asset_id or None,
                severity[:20],
                channel[:30],
                subject[:200],
                message,
                delivery_status[:120],
                0,
            ),
        )
        conn.commit()
    finally:
        cur.close()


def _acknowledge_alert(conn, alert_id: int, username: str) -> None:
    cur = conn.cursor()
    try:
        cur.execute(
            """
            UPDATE dbo.manual_alerts
            SET acknowledged = 1, acknowledged_by = ?, acknowledged_at = ?
            WHERE alert_id = ?
            """,
            (username[:50], datetime.now().replace(microsecond=0), int(alert_id)),
        )
        conn.commit()
    finally:
        cur.close()


def _delete_alert(conn, alert_id: int) -> None:
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM dbo.manual_alerts WHERE alert_id = ?", (int(alert_id),))
        conn.commit()
    finally:
        cur.close()


def _fetch_alerts(conn, role: str, username: str) -> pd.DataFrame:
    df = read_sql_df(
        """
        SELECT TOP 100
               alert_id, created_at, created_by, recipient_scope, part_id, asset_id,
               severity, channel, subject, message, delivery_status,
               acknowledged, acknowledged_by, acknowledged_at
        FROM dbo.manual_alerts
        ORDER BY alert_id DESC
        """,
        conn,
    )
    if df.empty:
        return df
    if role == "viewer":
        allowed = {"All Users", f"User: {username}"}
        mask = df["recipient_scope"].isin(allowed) | (df["created_by"] == username)
        df = df[mask].reset_index(drop=True)
    return df


def _validate_email(addr: str) -> bool:
    try:
        parsed = Address(addr_spec=addr.strip())
        return bool(parsed.username and parsed.domain and "." in parsed.domain)
    except Exception:
        return False


def _clean_smtp_host(host: str) -> str:
    h = (host or "").strip()
    for prefix in ("smtps://", "smtp://", "https://", "http://"):
        if h.lower().startswith(prefix):
            h = h[len(prefix):]
    h = h.split("/")[0].strip()
    if ":" in h:
        h = h.rsplit(":", 1)[0].strip()
    return h


def _send_email_alert(
    *,
    to_email: str,
    subject: str,
    body: str,
    smtp_host: str,
    smtp_port: int,
    smtp_sender: str,
    smtp_user: str,
    smtp_password: str,
) -> tuple[bool, str]:
    normalized_to = (to_email or "").replace(";", ",")
    recipients = [e.strip() for e in normalized_to.split(",") if e.strip()]
    if not recipients or not all(_validate_email(r) for r in recipients):
        return False, "Enter valid recipient email address(es), comma-separated."
    sender = (smtp_sender or "").strip()
    if not _validate_email(sender):
        return False, "Enter a valid sender email address."
    host = _clean_smtp_host(smtp_host)
    if not host or smtp_port not in (465, 587):
        return False, "Provide an SMTP hostname (e.g. smtp.gmail.com) and port 587 (STARTTLS) or 465 (SSL)."
    password = "".join((smtp_password or "").split())
    if not password:
        return False, "Provide an SMTP password / app password in SMTP settings or Streamlit Secrets."

    ports_to_try = [int(smtp_port), 465 if int(smtp_port) == 587 else 587]
    last_exc: Exception | None = None
    for port in ports_to_try:
        cfg = SimpleNamespace(
            sender=sender,
            to=", ".join(recipients),
            host=host,
            port=port,
            user=(smtp_user or sender).strip(),
            password=password,
        )
        try:
            company_alerts.send(cfg, subject, body)
            note = f" (via port {port})" if port != int(smtp_port) else ""
            return True, f"Emailed to {', '.join(recipients)}{note}"
        except smtplib.SMTPAuthenticationError as exc:
            return (
                False,
                "SMTP login rejected. Use a 16-character App Password (not your normal login password) "
                "and make sure SMTP_USER matches your account email. "
                f"({type(exc).__name__}: {exc})",
            )
        except (smtplib.SMTPServerDisconnected, OSError, TimeoutError) as exc:
            last_exc = exc
            continue
        except Exception as exc:
            return False, f"Email failed ({type(exc).__name__}): {exc}"

    return (
        False,
        f"Email failed ({type(last_exc).__name__}): {last_exc}. Tried ports {ports_to_try[0]} and {ports_to_try[1]} on '{host}'. "
        "Common fixes: (1) use 'smtp.gmail.com' with a 16-char Gmail App Password (2-Step Verification ON), "
        "(2) ensure SMTP_SENDER matches SMTP_USER, (3) Microsoft/Outlook accounts often block basic SMTP auth — "
        "try Gmail or a transactional relay (Brevo/SendGrid/Resend), or (4) use In-App channel.",
    )


def _deliver_manual_alert(
    conn,
    *,
    sender_user: str,
    recipient_label: str,
    to_email: str,
    channel: str,
    severity: str,
    subject: str,
    message: str,
    part_id: str | None,
    asset_id: str | None,
    smtp_opts: dict,
) -> tuple[bool, str]:
    """Send an alert through In-App, Email, or both, returning (ok, status_message)."""
    subject = subject.strip()
    message = message.strip()
    if not subject or not message:
        return False, "Please enter both a subject and a message."

    want_email = "Email" in channel
    want_in_app = "In-App" in channel
    email_ok, email_msg = True, ""

    if want_email:
        email_ok, email_msg = _send_email_alert(
            to_email=to_email,
            subject=f"SmartMaint [{severity}] | {subject}",
            body=(
                f"{message}\n\n"
                f"---\n"
                f"Severity: {severity}\n"
                f"Sent by: {sender_user}\n"
                f"Linked Part: {part_id or 'None'} | Linked Asset: {asset_id or 'None'}\n"
                f"Sent at: {datetime.now().astimezone():%Y-%m-%d %H:%M %Z}"
            ),
            **smtp_opts,
        )
        if not email_ok and not want_in_app:
            return False, email_msg

    if want_in_app and want_email:
        delivery_status = "Sent (In-App + Email)" if email_ok else "Sent (In-App only; email failed)"
    elif want_email:
        delivery_status = "Sent (Email)"
    else:
        delivery_status = "Sent (In-App)"

    _insert_manual_alert(
        conn,
        created_by=sender_user,
        recipient_scope=recipient_label,
        part_id=part_id,
        asset_id=asset_id,
        severity=severity,
        channel=channel,
        subject=subject,
        message=message,
        delivery_status=delivery_status,
    )
    if want_email and not email_ok:
        return True, f"Saved in-app alert, but {email_msg}"
    if want_email:
        return True, f"Alert sent! {email_msg}" + (" and posted in-app." if want_in_app else ".")
    return True, "Alert sent inside the website."


def _render_alert_card(conn, row: dict, role: str, username: str) -> None:
    severity = str(row["severity"])
    sev_key = severity.lower() if severity.lower() in ("critical", "warning", "info") else "info"
    acked = bool(row["acknowledged"])
    card_cls = "sm-alert-card " + ("sm-alert-ack" if acked else f"sm-alert-{sev_key}")
    status_badge = (
        f'<span class="sm-badge sm-badge-ok">Acknowledged by {html.escape(str(row["acknowledged_by"] or ""))}</span>'
        if acked
        else '<span class="sm-badge sm-badge-muted">Unread</span>'
    )
    links = []
    if row.get("part_id"):
        links.append(f"Part: {html.escape(str(row['part_id']))}")
    if row.get("asset_id"):
        links.append(f"Asset: {html.escape(str(row['asset_id']))}")
    link_txt = (" • " + " | ".join(links)) if links else ""

    meta = (
        f"From <b>{html.escape(str(row['created_by']))}</b> → "
        f"<b>{html.escape(str(row['recipient_scope']))}</b> • "
        f"{html.escape(str(row['created_at']))} • "
        f"{html.escape(str(row['delivery_status']))}{link_txt}"
    )

    col_card, col_actions = st.columns([5.2, 1.3])
    with col_card:
        st.markdown(
            f"""
            <div class="{card_cls}">
                <div class="sm-alert-title">
                    <span class="sm-badge sm-badge-{sev_key}">{html.escape(severity)}</span>
                    <span class="sm-badge sm-badge-channel">{html.escape(str(row['channel']))}</span>
                    {status_badge}
                    {html.escape(str(row['subject']))}
                </div>
                <div class="sm-alert-meta">{meta}</div>
                <p class="sm-alert-body">{html.escape(str(row['message']))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_actions:
        aid = int(row["alert_id"])
        if not acked:
            if st.button("Acknowledge", key=f"sm_ack_{aid}", width="stretch"):
                _acknowledge_alert(conn, aid, username)
                st.rerun()
        if role == "admin":
            if st.button("Delete", key=f"sm_del_{aid}", width="stretch"):
                _delete_alert(conn, aid)
                st.rerun()


def count_unread_alerts(conn, role: str, username: str) -> int:
    """Return the number of unread manual alerts visible to the current user."""
    try:
        ensure_alerts_table(conn)
        df = _fetch_alerts(conn, role, username)
        if df.empty:
            return 0
        return int((df["acknowledged"] == 0).sum())
    except Exception:
        return 0


def render_alerts(conn, role: str, is_default_scenario: bool = True, username: str | None = None) -> None:
    """Render live stock alert banner and full in-website manual alert sender & inbox."""
    ensure_alerts_table(conn)
    current_user = username or st.session_state.get("user", {}).get("name", "unknown")

    # 1. Compute live automatic stock alerts reusing company_alerts.py
    stock_df = read_sql_df(company_alerts.SQL, conn)
    active_alerts = company_alerts.stock_alerts(stock_df, days=7) if not stock_df.empty else pd.DataFrame()
    alerts_df = _fetch_alerts(conn, role, current_user)
    unread_cnt = int((alerts_df["acknowledged"] == 0).sum()) if not alerts_df.empty else 0
    active_cnt = len(active_alerts)

    # Top compact summary bar (always visible)
    scenario_note = (
        ""
        if is_default_scenario
        else '<span class="sm-badge sm-badge-warning">What-If Scenario Active</span>'
    )
    stock_badge = (
        f'<span class="sm-badge sm-badge-critical"><span class="sm-pulse-dot" style="background:#fff;width:7px;height:7px;"></span>{active_cnt} Active Stock Alert(s)</span>'
        if active_cnt > 0
        else '<span class="sm-badge sm-badge-ok">No Stock Alerts</span>'
    )
    inbox_badge = (
        f'<span class="sm-badge sm-badge-info">{unread_cnt} Unread Manual Alert(s)</span>'
        if unread_cnt > 0
        else '<span class="sm-badge sm-badge-muted">0 Unread Alerts</span>'
    )
    st.markdown(
        f'<div class="sm-alert-summary">🔔 <strong>Alerts Center</strong> {stock_badge} {inbox_badge} {scenario_note}</div>',
        unsafe_allow_html=True,
    )

    prefill = st.session_state.pop("sm_alert_prefill", None)
    flash = st.session_state.pop("sm_alert_flash", None)
    expander_label = f"🔔 Alerts Center & Manual Alert Sender  ({active_cnt} stock • {unread_cnt} unread)"
    with st.expander(expander_label, expanded=(unread_cnt > 0 or flash is not None or prefill is not None)):
        if flash:
            kind, msg = flash
            if kind == "warning":
                st.warning(msg)
            else:
                st.success(msg)
        if prefill:
            st.info(f"Pre-filled alert draft for **{prefill.get('subject', '')}**. Review, choose channel & recipient, and click **Send Alert Now**.")
        tab_titles = ["📥 Alert Inbox", "⚠️ Active Stock Alerts"]
        can_send = role in ("admin", "editor")
        if can_send:
            tab_titles.insert(0, "📤 Send Alert Manually")
        tabs = st.tabs(tab_titles)

        idx = 0
        if can_send:
            with tabs[idx]:
                part_ids = _safe_list(conn, "SELECT part_id FROM dbo.spare_parts ORDER BY part_id", "part_id")
                asset_ids = _safe_list(conn, "SELECT asset_id FROM dbo.assets ORDER BY asset_id", "asset_id")
                usernames = _safe_list(conn, "SELECT username FROM dbo.app_users ORDER BY username", "username")

                # Quick-fill helper from any currently active stock alert or dashboard button
                default_subject = ""
                default_message = ""
                default_severity_idx = 0
                default_part_idx = 0
                default_asset_idx = 0
                picked_idx = 0

                if prefill:
                    default_subject = str(prefill.get("subject", ""))
                    default_message = str(prefill.get("message", ""))
                    sev_val = str(prefill.get("severity", "Warning"))
                    if sev_val in SEVERITIES:
                        default_severity_idx = SEVERITIES.index(sev_val)
                    pf_part = prefill.get("part_id")
                    if pf_part and str(pf_part) in part_ids:
                        default_part_idx = part_ids.index(str(pf_part)) + 1
                    pf_asset = prefill.get("asset_id")
                    if pf_asset and str(pf_asset) in asset_ids:
                        default_asset_idx = asset_ids.index(str(pf_asset)) + 1
                    picked_idx = 9001

                if not active_alerts.empty:
                    options = ["-- Manual (blank) --"] + [
                        f"{r['part_id']} — {r['canonical_name']} ({r['Alert']})"
                        for _, r in active_alerts.iterrows()
                    ]
                    picked = st.selectbox(
                        "Quick-fill from active stock alert (optional)",
                        options,
                        key="sm_alert_quickfill",
                    )
                    stock_pick = options.index(picked)
                    if stock_pick > 0 and not prefill:
                        picked_idx = stock_pick
                        sel_row = active_alerts.iloc[stock_pick - 1]
                        default_subject = f"{sel_row['Alert']}: {sel_row['canonical_name']} ({sel_row['part_id']})"
                        default_message = company_alerts.describe(sel_row)
                        default_severity_idx = 0 if int(sel_row["order"]) <= 1 else 1
                        pid_str = str(sel_row["part_id"])
                        if pid_str in part_ids:
                            default_part_idx = part_ids.index(pid_str) + 1

                # Channel & recipient selectors outside form so Email fields toggle cleanly
                c_ch, c_rcp = st.columns(2)
                channel = c_ch.selectbox("Delivery Channel", CHANNELS, index=0, key="sm_alert_channel")
                scope_choices = ["All Users", "Admins & Editors"] + [f"User: {u}" for u in usernames]
                if "Email" in channel:
                    scope_choices.append("Custom Email")
                recipient_choice = c_rcp.selectbox("Recipient", scope_choices, key="sm_alert_recipient")

                to_email_default = setting("ALERT_RECIPIENT", "")
                smtp_opts = {
                    "smtp_host": setting("SMTP_HOST", ""),
                    "smtp_port": int(setting("SMTP_PORT", "587") or 587),
                    "smtp_sender": setting("SMTP_SENDER", ""),
                    "smtp_user": setting("SMTP_USER", ""),
                    "smtp_password": setting("SMTP_PASSWORD", ""),
                }
                to_email = to_email_default
                if "Email" in channel:
                    to_email = st.text_input(
                        "Recipient Email(s) (comma-separated)",
                        value=to_email_default,
                        placeholder="stores@company.com, maintenance@company.com",
                        key="sm_alert_to_email",
                    )
                    with st.expander("SMTP Email Settings (optional override; never saved to database)"):
                        s1, s2 = st.columns([2, 1])
                        smtp_opts["smtp_host"] = s1.text_input("SMTP Host", value=smtp_opts["smtp_host"], key="sm_smtp_host")
                        smtp_opts["smtp_port"] = int(
                            s2.selectbox("SMTP Port", [587, 465], index=0 if smtp_opts["smtp_port"] != 465 else 1, key="sm_smtp_port")
                        )
                        s3, s4 = st.columns(2)
                        smtp_opts["smtp_sender"] = s3.text_input("Sender Email", value=smtp_opts["smtp_sender"], key="sm_smtp_sender")
                        smtp_opts["smtp_user"] = s4.text_input("SMTP Username", value=smtp_opts["smtp_user"], placeholder="Defaults to sender email", key="sm_smtp_user")
                        smtp_opts["smtp_password"] = st.text_input("SMTP App Password", value=smtp_opts["smtp_password"], type="password", key="sm_smtp_pwd")
                        if st.button("Send Test Email", key="sm_smtp_test"):
                            test_ok, test_msg = _send_email_alert(
                                to_email=to_email,
                                subject="SmartMaint SMTP test",
                                body="Test only. SMTP email sending from SmartMaint is working.",
                                **smtp_opts,
                            )
                            if test_ok:
                                st.success(test_msg)
                            else:
                                st.error(test_msg)

                with st.form(f"sm_manual_alert_form_{picked_idx}", clear_on_submit=False):
                    f1, f2, f3 = st.columns(3)
                    severity = f1.selectbox("Severity", SEVERITIES, index=default_severity_idx)
                    part_choice = f2.selectbox("Linked Spare Part (optional)", ["None"] + part_ids, index=default_part_idx)
                    asset_choice = f3.selectbox("Linked Asset (optional)", ["None"] + asset_ids, index=default_asset_idx)
                    subject = st.text_input("Alert Subject", value=default_subject, placeholder="e.g., Urgent reorder needed for PRT-101")
                    message = st.text_area("Alert Message", value=default_message, height=120, placeholder="Write instructions for the stores or maintenance team...")
                    send_clicked = st.form_submit_button("Send Alert Now", type="primary", width="stretch")

                if send_clicked:
                    recipient_label = f"Email: {to_email.strip()}" if recipient_choice == "Custom Email" else recipient_choice
                    ok, status_msg = _deliver_manual_alert(
                        conn,
                        sender_user=current_user,
                        recipient_label=recipient_label,
                        to_email=to_email,
                        channel=channel,
                        severity=severity,
                        subject=subject,
                        message=message,
                        part_id=None if part_choice == "None" else part_choice,
                        asset_id=None if asset_choice == "None" else asset_choice,
                        smtp_opts=smtp_opts,
                    )
                    if ok:
                        flash_kind = "warning" if "failed" in status_msg.lower() else "success"
                        st.session_state["sm_alert_flash"] = (flash_kind, status_msg)
                        st.rerun()
                    else:
                        st.error(status_msg)

                if not active_alerts.empty:
                    st.divider()
                    st.caption(f"Broadcast all **{len(active_alerts)}** active stock alerts in one click using the channel & recipient selected above.")
                    if st.button(f"Broadcast All {len(active_alerts)} Active Stock Alerts", key="sm_broadcast_all", width="stretch"):
                        digest_body = (
                            f"Inventory check {datetime.now().astimezone():%Y-%m-%d %H:%M %Z}\n\n"
                            + "\n\n".join(company_alerts.describe(r) for r in active_alerts.to_dict("records"))
                            + "\n\nCheck outstanding orders before purchasing."
                        )
                        recipient_label = f"Email: {to_email.strip()}" if recipient_choice == "Custom Email" else recipient_choice
                        ok, status_msg = _deliver_manual_alert(
                            conn,
                            sender_user=current_user,
                            recipient_label=recipient_label,
                            to_email=to_email,
                            channel=channel,
                            severity="Critical" if int(active_alerts["order"].min()) <= 1 else "Warning",
                            subject=f"{len(active_alerts)} active stock shortage alert(s)",
                            message=digest_body,
                            part_id=None,
                            asset_id=None,
                            smtp_opts=smtp_opts,
                        )
                        if ok:
                            flash_kind = "warning" if "failed" in status_msg.lower() else "success"
                            st.session_state["sm_alert_flash"] = (flash_kind, status_msg)
                            st.rerun()
                        else:
                            st.error(status_msg)
            idx += 1

        # Alert Inbox tab
        with tabs[idx]:
            if alerts_df.empty:
                st.info("No manual alerts have been sent yet.")
            else:
                fc1, fc2 = st.columns([2, 1])
                sev_filter = fc1.multiselect("Filter by severity", SEVERITIES, default=SEVERITIES, key="sm_inbox_sev")
                only_unread = fc2.checkbox("Show unread only", value=False, key="sm_inbox_unread")
                filtered = alerts_df[alerts_df["severity"].isin(sev_filter)]
                if only_unread:
                    filtered = filtered[filtered["acknowledged"] == 0]
                if filtered.empty:
                    st.info("No alerts match your current filter.")
                else:
                    for rec in filtered.to_dict("records"):
                        _render_alert_card(conn, rec, role, current_user)
            idx += 1

        # Live Automatic Stock Alerts tab
        with tabs[idx]:
            if active_alerts.empty:
                st.success("All spare parts are healthy. No automatic stock alerts right now.")
            else:
                cols = [
                    "Alert", "part_id", "canonical_name", "stock_on_hand",
                    "reorder_point", "safety_stock", "open_po_qty",
                    "days_of_supply", "shortage_alert_level", "recommended_reorder_qty",
                ]
                view_cols = [c for c in cols if c in active_alerts.columns]
                st.dataframe(
                    style_stock_alerts_table(active_alerts[view_cols]),
                    width="stretch",
                    hide_index=True,
                )
