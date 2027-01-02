"""Activity grouping helper and explicit admin-only sample data loader for SmartMaint.

Note: Your original seed_and_preprocess.py was not included in the pasted files.
Replace this file with your original if you have custom preprocessing or sample records.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta


def classify_activity_group(maintenance_notes: str, maintenance_type: str) -> str:
    """Group work order maintenance activities from free-text notes and maintenance type."""
    text = (maintenance_notes or "").lower()
    if any(k in text for k in ("bearing", "spindle", "vibration", "alignment")):
        return "Bearing & Spindle Service"
    if any(k in text for k in ("seal", "hydraulic", "pressure", "leak", "weep")):
        return "Hydraulic & Seal Service"
    if any(k in text for k in ("overheat", "temp", "cool", "fan", "thermal")):
        return "Cooling & Thermal Service"
    if any(k in text for k in ("sensor", "motor", "electrical", "plc", "relay", "whine")):
        return "Electrical & Drive Service"
    if any(k in text for k in ("belt", "filter", "lubricat", "oil", "grease", "inspect")):
        return "Lubrication & Routine PM"
    mtype = (maintenance_type or "").strip().lower()
    if mtype == "emergency":
        return "Emergency Breakdown Repair"
    if mtype == "corrective":
        return "General Corrective Repair"
    return "General Preventive Maintenance"


def seed_smartmaint_database(conn) -> None:
    """Erase existing planning/master tables and load minimal sample data (admin action only)."""
    now = datetime.now().replace(microsecond=0)
    today = date.today()
    cur = conn.cursor()
    try:
        for tbl in (
            "work_order_parts",
            "work_orders",
            "equipment_readings",
            "production_schedules",
            "vendor_parts",
            "vendors",
            "asset_spare_parts",
            "part_aliases",
            "maintenance_priorities",
            "demand_forecasts_and_alerts",
            "spare_parts",
            "assets",
        ):
            cur.execute(f"DELETE FROM dbo.{tbl}")

        assets = [
            ("AST-CNC-01", "CNC Machining Center 01", "CNC", "Line A", "Critical", 1.0, 3200.0, today - timedelta(days=900), "Operational"),
            ("AST-PMP-02", "Hydraulic Press Pump 02", "Pump", "Line B", "High", 0.8, 1800.0, today - timedelta(days=720), "Operational"),
            ("AST-CNV-03", "Assembly Conveyor 03", "Conveyor", "Line C", "Medium", 0.55, 750.0, today - timedelta(days=540), "Operational"),
        ]
        cur.executemany(
            """INSERT INTO dbo.assets (
                asset_id, asset_name, asset_type, production_line,
                criticality_tier, criticality_weight, downtime_cost_per_hour, install_date, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            assets,
        )

        parts = [
            ("PRT-101", "Spindle Bearing 6208", "Bearings", 1, 0, 4, 2, 420.0, 0.20, "A", "V"),
            ("PRT-102", "Hydraulic Seal Kit", "Seals", 3, 2, 5, 2, 180.0, 0.20, "B", "E"),
            ("PRT-103", "Conveyor Drive Belt", "Belts", 14, 0, 4, 2, 65.0, 0.20, "C", "D"),
        ]
        cur.executemany(
            """INSERT INTO dbo.spare_parts (
                part_id, canonical_name, category, stock_on_hand, open_po_qty,
                reorder_point, safety_stock, unit_cost, carrying_cost_pct, abc_class, ved_class
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            parts,
        )

        aliases = [
            ("Spindle Bearing 6208", "PRT-101", 1.0),
            ("Spndl Brg 6208", "PRT-101", 0.89),
            ("Hyd Seal Kit", "PRT-102", 0.86),
            ("Conveyor Drive Belt", "PRT-103", 1.0),
        ]
        cur.executemany(
            "INSERT INTO dbo.part_aliases (raw_name, canonical_part_id, match_confidence) VALUES (?, ?, ?)",
            aliases,
        )

        bom = [
            ("AST-CNC-01", "PRT-101", 2, 1),
            ("AST-PMP-02", "PRT-102", 1, 1),
            ("AST-CNV-03", "PRT-103", 1, 0),
        ]
        cur.executemany(
            "INSERT INTO dbo.asset_spare_parts (asset_id, part_id, qty_per_replacement, is_critical_for_asset) VALUES (?, ?, ?, ?)",
            bom,
        )

        vendors = [
            ("VND-01", "Apex Industrial Supply", 0.86),
            ("VND-02", "Metro Bearings Co", 0.94),
        ]
        cur.executemany(
            "INSERT INTO dbo.vendors (vendor_id, vendor_name, reliability_score) VALUES (?, ?, ?)",
            vendors,
        )

        vendor_parts = [
            ("VND-01", "PRT-101", 14, 3.0, 1.25, 420.0, 1),
            ("VND-02", "PRT-102", 8, 1.5, 1.05, 180.0, 1),
            ("VND-02", "PRT-103", 4, 1.0, 1.0, 65.0, 1),
        ]
        cur.executemany(
            """INSERT INTO dbo.vendor_parts (
                vendor_id, part_id, avg_lead_time_days, lead_time_std_days,
                delay_risk_factor, unit_price, is_preferred
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            vendor_parts,
        )

        schedules = []
        for aid, load, bn in (("AST-CNC-01", 92.0, 1), ("AST-PMP-02", 78.0, 0), ("AST-CNV-03", 68.0, 0)):
            for d in range(14):
                schedules.append((aid, today + timedelta(days=d), 16.0 if bn else 12.0, load, bn))
        cur.executemany(
            """INSERT INTO dbo.production_schedules (
                asset_id, schedule_date, planned_runtime_hours, load_intensity_pct, is_bottleneck_shift
            ) VALUES (?, ?, ?, ?, ?)""",
            schedules,
        )

        wos = [
            ("WO-1001", "AST-CNC-01", "Emergency", classify_activity_group("spindle whine overheat", "Emergency"),
             now - timedelta(days=40), now - timedelta(days=39), "Completed", 6.5, "Spindle whine and overheat observed; temporary patch applied", 0),
            ("WO-1002", "AST-CNC-01", "Preventive", classify_activity_group("bearing inspect", "Preventive"),
             now - timedelta(days=5), now + timedelta(days=7), "Scheduled", 0.0, "Planned bearing replacement and alignment", 0),
            ("WO-1003", "AST-PMP-02", "Corrective", classify_activity_group("seal weep leak", "Corrective"),
             now - timedelta(days=25), now - timedelta(days=24), "Completed", 3.0, "Minor seal weep and pressure fluctuating", 0),
            ("WO-1004", "AST-CNV-03", "Preventive", classify_activity_group("belt inspect lubricate", "Preventive"),
             now - timedelta(days=20), now - timedelta(days=20), "Completed", 1.0, "Routine belt inspection and lubrication", 0),
        ]
        cur.executemany(
            """INSERT INTO dbo.work_orders (
                work_order_id, asset_id, maintenance_type, activity_group,
                created_at, scheduled_or_completed_at, status, downtime_hours,
                maintenance_notes, is_synthetic_breakdown
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            wos,
        )

        wo_parts = [
            ("WO-1001", "PRT-101", 2),
            ("WO-1002", "PRT-101", 2),
            ("WO-1003", "PRT-102", 1),
            ("WO-1004", "PRT-103", 1),
        ]
        cur.executemany(
            "INSERT INTO dbo.work_order_parts (work_order_id, part_id, qty_used) VALUES (?, ?, ?)",
            wo_parts,
        )

        readings = []
        for i in range(60):
            ts = now - timedelta(days=60 - i)
            spike = 1.0 if i >= 46 else 0.0
            readings.append(("AST-CNC-01", ts, 2.2 + 0.04 * i + 2.8 * spike, 62.0 + 14.0 * spike, 6.2 - 0.5 * spike, 800.0 + i * 12.0, int(spike)))
            readings.append(("AST-PMP-02", ts, 2.0 + 0.6 * spike, 55.0 + 5.0 * spike, 8.5 - 1.1 * spike, 600.0 + i * 10.0, 0))
            readings.append(("AST-CNV-03", ts, 1.5 + 0.05 * (i % 5), 42.0 + (i % 4), 5.0, 400.0 + i * 8.0, 0))
        cur.executemany(
            """INSERT INTO dbo.equipment_readings (
                asset_id, recorded_at, vibration_mm_s, temperature_c,
                pressure_bar, runtime_hours, health_anomaly_flag
            ) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            readings,
        )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
