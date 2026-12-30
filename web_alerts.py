
"""Email stock alerts from the website. Settings come from Streamlit secrets."""

from types import SimpleNamespace

import streamlit as st

from company_alerts import SQL, describe, send, stock_alerts
from db_config import read_sql_df




def _mail_config():
    email_settings = st.secrets.get("email", {})

    user = (
        st.session_state.get("SMTP_USER")
        or st.secrets.get("SMTP_USER", "")
        or email_settings.get("sender", "")
    )

    password = (
        st.session_state.get("SMTP_PASSWORD")
        or st.secrets.get("SMTP_PASSWORD", "")
        or email_settings.get("password", "")
    )

    recipient = (
        st.session_state.get("ALERT_TO")
        or st.secrets.get("ALERT_TO", "")
        or email_settings.get("receiver", "")
    )

    host = (
        st.secrets.get("SMTP_HOST")
        or email_settings.get("host")
        or "smtp.gmail.com"
    )

    port = int(
        st.secrets.get("SMTP_PORT")
        or email_settings.get("port")
        or 587
    )

    cfg = SimpleNamespace(
        host=str(host).strip(),
        port=port,
        user=str(user).strip(),
        password=str(password).replace(" ", "").strip(),
        sender=str(user).strip(),
        to=str(recipient).strip(),
    )

    return cfg if cfg.user and cfg.password and cfg.to else None


def _ensure_table(conn):
    cur = conn.cursor()

    try:
        cur.execute("SELECT COUNT(*) FROM dbo.alert_sent")
        cur.fetchall()

    except Exception:
        conn.rollback()
        cur.execute("""
            CREATE TABLE dbo.alert_sent (
                part_id VARCHAR(50) PRIMARY KEY,
                severity INT NOT NULL
            )
        """)
        conn.commit()


def _deliver(conn, cfg, alerts, only_new):
    """Send email and remember sent alerts."""

    _ensure_table(conn)

    old = read_sql_df(
        "SELECT part_id, severity FROM dbo.alert_sent", conn
    )

    old = dict(zip(old["part_id"], old["severity"]))

    rows = alerts.to_dict("records")

    listed = [
        r for r in rows
        if not only_new
        or r["order"] < old.get(str(r["part_id"]), 99)
    ]

    if listed:
        send(
            cfg,
            f"SmartMaint | {len(listed)} stock alerts",
            "\n\n".join(map(describe, listed))
            + "\n\nCheck outstanding orders before purchasing."
        )

    cur = conn.cursor()
    cur.execute("DELETE FROM dbo.alert_sent")

    for r in rows:
        cur.execute(
            "INSERT INTO dbo.alert_sent VALUES (?, ?)",
            (str(r["part_id"]), int(r["order"]))
        )

    conn.commit()

    return len(listed)


def render_alerts(conn, role, default_scenario):
    """Sidebar panel for admins and editors."""

    if role not in ("admin", "editor"):
        return

    cfg = _mail_config()

    if not cfg:
        st.caption("Enter your email details in the sidebar settings.")
        return

    alerts = stock_alerts(read_sql_df(SQL, conn), 7)

    st.caption(
        f"{len(alerts)} parts need attention. Recipient: {cfg.to}"
    )

    clicked = st.button(
        "Send alerts now",
        disabled=alerts.empty
    )

    try:
        if clicked:
            count = _deliver(conn, cfg, alerts, only_new=False)
            st.success(f"Emailed {count} alerts.")

        elif default_scenario:
            count = _deliver(conn, cfg, alerts, only_new=True)

            if count:
                st.success(
                    f"Automatically emailed {count} new alerts."
                )

    except Exception as exc:
        conn.rollback()

        print(
            f"Alert email failed: {type(exc).__name__}: {exc}",
            flush=True
        )

        st.error(
            f"Email failed: {type(exc).__name__}. "
            "Check application logs for details."
        )
