"""Centralized visual styling for every UI attribute, table column, and chart in SmartMaint."""

from __future__ import annotations

import html
import pandas as pd
import streamlit as st

CUSTOM_CSS = """
<style>
/* ===== Global App Theme & Typography ===== */
:root {
    --sm-primary: #2563eb;
    --sm-primary-dark: #1d4ed8;
    --sm-primary-soft: #eff6ff;
    --sm-accent: #7c3aed;
    --sm-success: #059669;
    --sm-success-bg: #ecfdf5;
    --sm-warning: #d97706;
    --sm-warning-bg: #fffbeb;
    --sm-orange: #ea580c;
    --sm-orange-bg: #fff7ed;
    --sm-danger: #dc2626;
    --sm-danger-bg: #fef2f2;
    --sm-info: #0284c7;
    --sm-info-bg: #f0f9ff;
    --sm-surface: #ffffff;
    --sm-surface-muted: #f8fafc;
    --sm-border: #e2e8f0;
    --sm-text: #0f172a;
    --sm-text-muted: #475569;
    --sm-radius: 12px;
    --sm-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
    --sm-shadow-hover: 0 6px 18px rgba(15, 23, 42, 0.10);
}

/* Main container & app canvas */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #f1f5f9 0%, #f8fafc 45%, #ffffff 100%);
    color: var(--sm-text);
}

[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] label {
    color: var(--sm-text);
}

.main .block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.5rem;
    max-width: 1440px;
}

/* ===== Header Banner / Title / Caption ===== */
.sm-hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 58%, #2563eb 100%);
    color: #ffffff;
    padding: 1.35rem 1.7rem;
    border-radius: 16px;
    box-shadow: 0 10px 28px rgba(30, 58, 138, 0.22);
    margin-bottom: 1.15rem;
    border: 1px solid rgba(255, 255, 255, 0.14);
}
.sm-hero-title {
    font-size: 1.75rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    line-height: 1.2;
    margin: 0 0 0.35rem 0;
    color: #ffffff;
}
.sm-hero-caption {
    font-size: 0.96rem;
    color: #dbeafe;
    margin: 0;
}
.sm-hero-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
    margin-top: 0.75rem;
}
.sm-hero-pill {
    display: inline-block;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.16);
    color: #f8fafc;
    border: 1px solid rgba(255, 255, 255, 0.22);
}

/* Headings */
h1, h2, h3, h4 {
    letter-spacing: -0.015em;
}
[data-testid="stAppViewContainer"] h2,
[data-testid="stAppViewContainer"] h3 {
    color: #0f172a;
    font-weight: 700;
    border-bottom: 2px solid #e2e8f0;
    padding-bottom: 0.35rem;
    margin-top: 0.8rem;
}
[data-testid="stAppViewContainer"] h4 {
    color: #1e3a8a;
    font-weight: 700;
}

/* ===== Sidebar Styling ===== */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    border-right: 1px solid #334155;
}
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] .stMarkdown {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"],
[data-testid="stSidebar"] [data-testid="stExpander"] details {
    background: linear-gradient(135deg, rgba(30, 41, 59, 0.94) 0%, rgba(15, 23, 42, 0.94) 100%) !important;
    border: 1px solid rgba(96, 165, 250, 0.42) !important;
    border-radius: 12px !important;
    box-shadow: 0 3px 12px rgba(0, 0, 0, 0.25) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"]:hover,
[data-testid="stSidebar"] [data-testid="stExpander"] details:hover {
    border-color: #60a5fa !important;
    box-shadow: 0 4px 16px rgba(37, 99, 235, 0.30) !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
    background: transparent !important;
    color: #f8fafc !important;
    font-weight: 700 !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {
    background: rgba(59, 130, 246, 0.16) !important;
    color: #ffffff !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary svg {
    fill: #93c5fd !important;
    color: #93c5fd !important;
}
[data-testid="stSidebar"] [data-testid="stExpanderDetails"] {
    background: rgba(15, 23, 42, 0.55) !important;
    border-top: 1px solid rgba(148, 163, 184, 0.22) !important;
    padding-top: 0.65rem !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    background: #1e293b !important;
    border: 1px solid #475569 !important;
    color: #f8fafc !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] * {
    color: #f8fafc !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover {
    border-color: #60a5fa !important;
}
[data-testid="stSidebar"] [data-testid="stRadio"] > div {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 10px;
    padding: 0.45rem 0.65rem;
}
[data-testid="stSidebar"] button[kind="secondary"],
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"],
[data-testid="stSidebar"] button[data-testid="baseButton-secondary"] {
    background: linear-gradient(135deg, rgba(30, 58, 138, 0.55) 0%, rgba(15, 23, 42, 0.88) 100%) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(96, 165, 250, 0.45) !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.22) !important;
    transition: all 0.18s ease !important;
}
[data-testid="stSidebar"] button[kind="secondary"]:hover,
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stSidebar"] button[data-testid="baseButton-secondary"]:hover {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
    border-color: #93c5fd !important;
    color: #ffffff !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 16px rgba(37, 99, 235, 0.38) !important;
}
[data-testid="stSidebar"] button[kind="secondary"]:active,
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:active {
    transform: translateY(0px) !important;
}
[data-testid="stSidebar"] button[kind="secondary"]:disabled,
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:disabled {
    background: rgba(30, 41, 59, 0.55) !important;
    border-color: rgba(100, 116, 139, 0.35) !important;
    color: #94a3b8 !important;
    opacity: 0.65 !important;
}
[data-testid="stSidebar"] button[kind="secondary"] p,
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] p,
[data-testid="stSidebar"] button[kind="secondary"] span,
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] span {
    color: #f8fafc !important;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(148, 163, 184, 0.22);
    margin: 0.7rem 0;
}
[data-testid="stSidebar"] [data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    background-color: #38bdf8 !important;
    border: 2px solid #0f172a !important;
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.28);
}

/* Interactive Sidebar Brand, Status Pill & Mini Pulse Grid */
.sm-sb-brand {
    background: linear-gradient(135deg, rgba(37, 99, 235, 0.32) 0%, rgba(15, 23, 42, 0.65) 100%);
    border: 1px solid rgba(96, 165, 250, 0.35);
    border-radius: 13px;
    padding: 0.75rem 0.9rem;
    margin-bottom: 0.7rem;
}
.sm-sb-brand-title {
    font-size: 1.08rem;
    font-weight: 800;
    color: #f8fafc;
    letter-spacing: -0.01em;
    margin: 0 0 0.22rem 0;
}
.sm-sb-status {
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    padding: 0.14rem 0.55rem;
    border-radius: 999px;
}
.sm-sb-status-live {
    background: rgba(16, 185, 129, 0.22);
    color: #a7f3d0;
    border: 1px solid rgba(16, 185, 129, 0.45);
}
.sm-sb-status-sim {
    background: rgba(245, 158, 11, 0.22);
    color: #fde68a;
    border: 1px solid rgba(245, 158, 11, 0.45);
}
.sm-sb-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
}
.sm-sb-dot-live { background: #34d399; box-shadow: 0 0 8px #34d399; }
.sm-sb-dot-sim  { background: #fbbf24; box-shadow: 0 0 8px #fbbf24; }
.sm-sb-section {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #94a3b8 !important;
    margin: 0.55rem 0 0.35rem 0;
}
.sm-sb-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.48rem;
    margin: 0.3rem 0 0.65rem 0;
}
.sm-sb-stat {
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 10px;
    padding: 0.52rem 0.62rem;
    transition: border-color 0.15s ease, transform 0.15s ease;
}
.sm-sb-stat:hover {
    border-color: #60a5fa;
    transform: translateY(-1px);
}
.sm-sb-stat-val {
    font-size: 1.25rem;
    font-weight: 800;
    line-height: 1.1;
    color: #f8fafc;
}
.sm-sb-stat-lbl {
    font-size: 0.68rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #cbd5e1;
    margin-top: 0.12rem;
}
.sm-sb-stat-crit { border-left: 3px solid #f87171; }
.sm-sb-stat-warn { border-left: 3px solid #fb923c; }
.sm-sb-stat-info { border-left: 3px solid #38bdf8; }
.sm-sb-stat-ok   { border-left: 3px solid #34d399; }
.sm-sb-delta {
    background: rgba(37, 99, 235, 0.20);
    border: 1px solid rgba(96, 165, 250, 0.35);
    border-radius: 9px;
    padding: 0.42rem 0.65rem;
    font-size: 0.78rem;
    color: #e2e8f0;
    margin: 0.25rem 0 0.55rem 0;
}

/* Sidebar User Profile Card */
.sm-user-card {
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(148, 163, 184, 0.35);
    border-radius: 12px;
    padding: 0.65rem 0.85rem;
    margin-bottom: 0.6rem;
}
.sm-user-name {
    font-weight: 700;
    color: #f8fafc;
    font-size: 0.95rem;
}
.sm-role-badge {
    display: inline-block;
    margin-top: 0.25rem;
    padding: 0.12rem 0.55rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.sm-role-admin { background: #dc2626; color: #ffffff; }
.sm-role-editor { background: #2563eb; color: #ffffff; }
.sm-role-viewer { background: #475569; color: #f8fafc; }

/* ===== KPI Metric Cards (Distinct Color Per Attribute) ===== */
[data-testid="stMetric"] {
    background: var(--sm-surface);
    border: 1px solid var(--sm-border);
    border-radius: var(--sm-radius);
    padding: 0.95rem 1.15rem;
    box-shadow: var(--sm-shadow);
    border-left: 5px solid var(--sm-primary);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    box-shadow: var(--sm-shadow-hover);
}
[data-testid="stMetricLabel"] p {
    font-size: 0.82rem !important;
    font-weight: 700 !important;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: var(--sm-text-muted) !important;
}
[data-testid="stMetricValue"] {
    font-size: 1.85rem !important;
    font-weight: 800 !important;
    color: var(--sm-text) !important;
}
[data-testid="stMetricDelta"] {
    font-size: 0.80rem !important;
    font-weight: 600 !important;
}

/* Color accent per KPI column */
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {
    border-left-color: #dc2626;
    background: linear-gradient(135deg, #fff5f5 0%, #ffffff 55%);
}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {
    border-left-color: #ea580c;
    background: linear-gradient(135deg, #fff7ed 0%, #ffffff 55%);
}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {
    border-left-color: #2563eb;
    background: linear-gradient(135deg, #eff6ff 0%, #ffffff 55%);
}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
    border-left-color: #059669;
    background: linear-gradient(135deg, #ecfdf5 0%, #ffffff 55%);
}

/* ===== Tabs Styling ===== */
[data-testid="stTabs"] [role="tablist"] {
    gap: 0.45rem;
    background: #e2e8f0;
    padding: 0.35rem;
    border-radius: 12px;
    border: 1px solid #cbd5e1;
}
[data-testid="stTabs"] button[role="tab"] {
    border-radius: 9px;
    padding: 0.45rem 0.95rem;
    font-weight: 600;
    color: #334155;
    border: none;
    transition: all 0.15s ease;
}
[data-testid="stTabs"] button[role="tab"]:hover {
    background: rgba(255, 255, 255, 0.7);
    color: #0f172a;
}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    background: #ffffff;
    color: #1d4ed8;
    font-weight: 700;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.10);
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"] {
    display: none;
}

/* ===== Buttons & Download Buttons ===== */
button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
    color: #ffffff !important;
    border: none;
    border-radius: 9px;
    font-weight: 700;
    box-shadow: 0 2px 8px rgba(37, 99, 235, 0.25);
    transition: transform 0.12s ease, box-shadow 0.12s ease;
}
button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
    background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%);
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(29, 78, 216, 0.32);
}
[data-testid="stMain"] button[kind="secondary"],
[data-testid="stMain"] [data-testid="stDownloadButton"] button {
    background: linear-gradient(135deg, #f8fafc 0%, #eff6ff 100%);
    color: #1e293b;
    border: 1px solid #93c5fd;
    border-radius: 9px;
    font-weight: 600;
    transition: all 0.16s ease;
}
[data-testid="stMain"] button[kind="secondary"]:hover,
[data-testid="stMain"] [data-testid="stDownloadButton"] button:hover {
    background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
    border-color: #2563eb;
    color: #1e3a8a;
    transform: translateY(-1px);
    box-shadow: 0 4px 10px rgba(37, 99, 235, 0.16);
}

/* ===== Form Containers & Input Attributes ===== */
[data-testid="stForm"] {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 14px;
    padding: 1.25rem 1.35rem;
    box-shadow: var(--sm-shadow);
}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input {
    background-color: #f8fafc !important;
    border: 1.5px solid #cbd5e1 !important;
    border-radius: 8px !important;
    color: #0f172a !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stDateInput"] input:focus {
    border-color: #2563eb !important;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14) !important;
    background-color: #ffffff !important;
}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stMultiSelect"] div[data-baseweb="select"] > div {
    border-radius: 8px !important;
    border: 1.5px solid #cbd5e1 !important;
}
[data-testid="stFileUploader"] section {
    background: #f8fafc;
    border: 2px dashed #93c5fd;
    border-radius: 12px;
    padding: 1rem;
}
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] {
    background-color: #2563eb !important;
    border: 2px solid #ffffff !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.25);
}

/* ===== DataFrames, JSON, Expanders, Callouts ===== */
[data-testid="stDataFrame"] {
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    overflow: hidden;
    box-shadow: var(--sm-shadow);
    background: #ffffff;
}
[data-testid="stJson"] {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.75rem;
}
[data-testid="stMain"] [data-testid="stExpander"] {
    background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
    border: 1px solid #93c5fd;
    border-radius: 12px;
    box-shadow: var(--sm-shadow);
    transition: border-color 0.18s ease, box-shadow 0.18s ease;
}
[data-testid="stMain"] [data-testid="stExpander"]:hover {
    border-color: #2563eb;
    box-shadow: var(--sm-shadow-hover);
}
[data-testid="stMain"] [data-testid="stExpander"] summary {
    font-weight: 700;
    color: #1e3a8a;
}
[data-testid="stAlert"] {
    border-radius: 10px;
    border-width: 1px;
    border-left-width: 5px;
    box-shadow: 0 1px 6px rgba(15, 23, 42, 0.05);
}

/* ===== Section Banner & Cards ===== */
.sm-section-badge {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 0.18rem 0.6rem;
    border-radius: 999px;
    background: #dbeafe;
    color: #1e40af;
    margin-bottom: 0.35rem;
}
.sm-auth-header {
    background: linear-gradient(135deg, #0f172a 0%, #1e40af 100%);
    color: #ffffff;
    border-radius: 14px;
    padding: 1.15rem 1.4rem;
    margin-bottom: 1rem;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.14);
}
.sm-auth-header h3 {
    color: #ffffff !important;
    border: none !important;
    margin: 0 0 0.2rem 0 !important;
    padding: 0 !important;
}
.sm-auth-header p {
    color: #bfdbfe !important;
    margin: 0;
    font-size: 0.9rem;
}
.sm-nl-card {
    background: #ffffff;
    border: 1px solid #bfdbfe;
    border-left: 5px solid #2563eb;
    border-radius: 12px;
    padding: 1rem 1.25rem;
    box-shadow: var(--sm-shadow);
    margin-top: 0.65rem;
}

/* ===== Alert Cards & Severity Badges ===== */
.sm-alert-summary {
    display: flex;
    flex-wrap: wrap;
    gap: 0.65rem;
    align-items: center;
    padding: 0.75rem 1rem;
    border-radius: 12px;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    box-shadow: var(--sm-shadow);
    margin-bottom: 0.55rem;
}
.sm-alert-card {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 5px solid #0284c7;
    border-radius: 12px;
    padding: 0.85rem 1.05rem;
    margin-bottom: 0.55rem;
    box-shadow: 0 1px 6px rgba(15, 23, 42, 0.05);
}
.sm-alert-critical { border-left-color: #dc2626; background: #fef2f2; }
.sm-alert-warning  { border-left-color: #d97706; background: #fffbeb; }
.sm-alert-info     { border-left-color: #0284c7; background: #f0f9ff; }
.sm-alert-ack      { opacity: 0.76; border-left-color: #059669; background: #f0fdf4; }
.sm-alert-title {
    font-weight: 700;
    font-size: 0.98rem;
    color: #0f172a;
    margin-bottom: 0.25rem;
}
.sm-alert-meta {
    font-size: 0.78rem;
    color: #475569;
    margin-bottom: 0.4rem;
}
.sm-alert-body {
    font-size: 0.89rem;
    color: #1e293b;
    white-space: pre-wrap;
    margin: 0;
}
.sm-badge {
    display: inline-block;
    padding: 0.14rem 0.52rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 700;
    margin-right: 0.35rem;
    vertical-align: middle;
}
.sm-badge-critical { background: #dc2626; color: #ffffff; }
.sm-badge-warning  { background: #d97706; color: #ffffff; }
.sm-badge-info     { background: #0284c7; color: #ffffff; }
.sm-badge-ok       { background: #059669; color: #ffffff; }
.sm-badge-muted    { background: #e2e8f0; color: #334155; }
.sm-badge-channel  { background: #ede9fe; color: #5b21b6; }

/* ===== Interactive Micro-animations & Utility Components ===== */
@keyframes smPulse {
    0%   { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.55); }
    70%  { box-shadow: 0 0 0 8px rgba(220, 38, 38, 0); }
    100% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0); }
}
.sm-pulse-dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #dc2626;
    margin-right: 0.45rem;
    vertical-align: middle;
    animation: smPulse 1.8s infinite;
}
.sm-capacity-wrap {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    padding: 0.75rem 1rem;
    margin: 0.45rem 0 0.85rem 0;
    box-shadow: var(--sm-shadow);
}
.sm-capacity-head {
    display: flex;
    justify-content: space-between;
    font-size: 0.86rem;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 0.4rem;
}
.sm-capacity-track {
    width: 100%;
    height: 11px;
    border-radius: 999px;
    background: #e2e8f0;
    overflow: hidden;
}
.sm-capacity-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.35s ease;
}
.sm-stat-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin: 0.35rem 0 0.75rem 0;
}
.sm-stat-chip {
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 0.42rem 0.82rem;
    font-size: 0.84rem;
    color: #334155;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
}
.sm-stat-chip b {
    color: #0f172a;
}
[data-testid="stChatMessage"] {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.7rem 0.95rem;
    margin-bottom: 0.45rem;
    box-shadow: 0 1px 5px rgba(15, 23, 42, 0.04);
}
[data-testid="stDataFrame"]:hover {
    box-shadow: var(--sm-shadow-hover);
    transition: box-shadow 0.2s ease;
}
</style>
"""


def inject_custom_styles() -> None:
    """Inject the unified SmartMaint stylesheet into the active Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_hero_header(title: str, subtitle: str, pills: list[str] | None = None) -> None:
    """Render a styled hero banner at the top of the dashboard."""
    pill_html = ""
    if pills:
        pill_html = '<div class="sm-hero-pills">' + "".join(
            f'<span class="sm-hero-pill">{html.escape(p)}</span>' for p in pills
        ) + "</div>"
    st.markdown(
        f"""
        <div class="sm-hero">
            <div class="sm-hero-title">{html.escape(title)}</div>
            <p class="sm-hero-caption">{html.escape(subtitle)}</p>
            {pill_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_user_badge(name: str, role: str) -> None:
    """Render a styled signed-in user card in the sidebar."""
    role_key = role.lower() if role.lower() in ("admin", "editor", "viewer") else "viewer"
    st.sidebar.markdown(
        f"""
        <div class="sm-user-card">
            <div class="sm-user-name">👤 {html.escape(name)}</div>
            <span class="sm-role-badge sm-role-{role_key}">{html.escape(role)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_brand(is_default: bool = True) -> None:
    """Render a styled brand card with live/what-if indicator at the top of the sidebar."""
    if is_default:
        status_cls, dot_cls, status_txt = "sm-sb-status-live", "sm-sb-dot-live", "Live Baseline"
    else:
        status_cls, dot_cls, status_txt = "sm-sb-status-sim", "sm-sb-dot-sim", "What-If Mode"
    st.sidebar.markdown(
        f"""
        <div class="sm-sb-brand">
            <div class="sm-sb-brand-title">⚙️ SmartMaint AI</div>
            <span class="sm-sb-status {status_cls}">
                <span class="sm-sb-dot {dot_cls}"></span>{status_txt}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_pulse(
    slot,
    *,
    assets_cnt: int,
    high_risk_cnt: int,
    shortage_cnt: int,
    unread_cnt: int,
) -> None:
    """Render a compact 2x2 dark-glass live pulse grid inside a sidebar placeholder."""
    risk_cls = "sm-sb-stat-crit" if high_risk_cnt > 0 else "sm-sb-stat-ok"
    short_cls = "sm-sb-stat-warn" if shortage_cnt > 0 else "sm-sb-stat-ok"
    unread_cls = "sm-sb-stat-info" if unread_cnt > 0 else "sm-sb-stat-ok"
    slot.markdown(
        f"""
        <div>
            <div class="sm-sb-section">Live Plant Pulse</div>
            <div class="sm-sb-grid">
                <div class="sm-sb-stat sm-sb-stat-info">
                    <div class="sm-sb-stat-val">{assets_cnt}</div>
                    <div class="sm-sb-stat-lbl">Assets</div>
                </div>
                <div class="sm-sb-stat {risk_cls}">
                    <div class="sm-sb-stat-val">{high_risk_cnt}</div>
                    <div class="sm-sb-stat-lbl">High Risk</div>
                </div>
                <div class="sm-sb-stat {short_cls}">
                    <div class="sm-sb-stat-val">{shortage_cnt}</div>
                    <div class="sm-sb-stat-lbl">Shortages</div>
                </div>
                <div class="sm-sb-stat {unread_cls}">
                    <div class="sm-sb-stat-val">{unread_cnt}</div>
                    <div class="sm-sb-stat-lbl">Unread Alerts</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_delta_note(horizon_days: int, demand_mult: float, lead_time_mult: float) -> None:
    """Show a live summary of how the current scenario compares to baseline."""
    d_pct = int(round((demand_mult - 1.0) * 100))
    l_pct = int(round((lead_time_mult - 1.0) * 100))
    st.sidebar.markdown(
        f"""
        <div class="sm-sb-delta">
            📅 <b>{horizon_days}d</b> &nbsp;•&nbsp;
            Demand <b>{d_pct:+d}%</b> &nbsp;•&nbsp;
            Lead time <b>{l_pct:+d}%</b>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_auth_header() -> None:
    """Render a styled welcome header above the Login / Sign up tabs."""
    st.markdown(
        """
        <div class="sm-auth-header">
            <h3>⚙️ SmartMaint AI Planner</h3>
            <p>Sign in to view forecasts, manage inventory data, and send maintenance alerts.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# Attribute-level color helpers for Pandas Styler (compatible with pandas 2.1/3.x)
# ==============================================================================

def _css_badge(bg: str, fg: str, bold: bool = True, align: str | None = None) -> str:
    parts = [f"background-color: {bg}", f"color: {fg}"]
    if bold:
        parts.append("font-weight: 700")
    if align:
        parts.append(f"text-align: {align}")
    return "; ".join(parts)


def _style_id(val) -> str:
    if pd.isna(val):
        return ""
    return "background-color: #f1f5f9; color: #1e3a8a; font-family: monospace; font-weight: 700"


def _style_name(val) -> str:
    if pd.isna(val):
        return ""
    return "color: #0f172a; font-weight: 600"


def _style_soft_tag(val) -> str:
    if pd.isna(val):
        return ""
    return "background-color: #f8fafc; color: #334155; font-weight: 500"


def _style_rank(val) -> str:
    if pd.isna(val):
        return ""
    try:
        r = int(val)
    except (ValueError, TypeError):
        return ""
    if r == 1:
        return _css_badge("#fee2e2", "#991b1b", align="center")
    if r <= 3:
        return _css_badge("#ffedd5", "#9a3412", align="center")
    return _css_badge("#f1f5f9", "#334155", align="center")


def _style_criticality(val) -> str:
    mapping = {
        "Critical": _css_badge("#fee2e2", "#991b1b"),
        "High": _css_badge("#ffedd5", "#9a3412"),
        "Medium": _css_badge("#fef3c7", "#92400e"),
        "Low": _css_badge("#dcfce7", "#166534"),
    }
    return mapping.get(str(val).strip(), "")


def _style_risk_score(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v >= 70:
        return _css_badge("#fee2e2", "#991b1b")
    if v >= 45:
        return _css_badge("#fef3c7", "#92400e")
    return _css_badge("#dcfce7", "#166534")


def _style_priority_score(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v >= 75:
        return _css_badge("#ede9fe", "#5b21b6")
    if v >= 55:
        return _css_badge("#e0e7ff", "#3730a3")
    return _css_badge("#f1f5f9", "#334155")


def _style_hours(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v >= 6:
        return _css_badge("#fae8ff", "#86198f")
    if v >= 4:
        return _css_badge("#e0f2fe", "#075985")
    return _css_badge("#f0fdfa", "#115e59")


def _style_readiness(val) -> str:
    mapping = {
        "Shortage": _css_badge("#fee2e2", "#991b1b"),
        "At Risk": _css_badge("#fef3c7", "#92400e"),
        "Ready": _css_badge("#dcfce7", "#166534"),
    }
    return mapping.get(str(val).strip(), "")


def _style_fits_budget(val) -> str:
    mapping = {
        "Yes": _css_badge("#dcfce7", "#166534"),
        "Deferred": _css_badge("#fef3c7", "#92400e"),
    }
    return mapping.get(str(val).strip(), "")


def _style_action(val) -> str:
    if pd.isna(val):
        return ""
    txt = str(val).lower()
    if "immediate" in txt or "expedite" in txt:
        return "background-color: #fff1f2; color: #9f1239; font-weight: 600"
    if "schedule" in txt or "verify" in txt:
        return "background-color: #fffbeb; color: #92400e; font-weight: 500"
    return "background-color: #f0fdf4; color: #166534; font-weight: 500"


def _style_abc(val) -> str:
    mapping = {
        "A": _css_badge("#dbeafe", "#1e40af", align="center"),
        "B": _css_badge("#e0f2fe", "#0369a1", align="center"),
        "C": _css_badge("#f1f5f9", "#475569", align="center"),
    }
    return mapping.get(str(val).strip(), "")


def _style_ved(val) -> str:
    mapping = {
        "V": _css_badge("#fee2e2", "#991b1b", align="center"),
        "E": _css_badge("#fef3c7", "#92400e", align="center"),
        "D": _css_badge("#dcfce7", "#166534", align="center"),
    }
    return mapping.get(str(val).strip(), "")


def _style_stock(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v <= 0:
        return _css_badge("#fee2e2", "#991b1b")
    if v <= 3:
        return _css_badge("#ffedd5", "#9a3412")
    return _css_badge("#f8fafc", "#0f172a", bold=False)


def _style_open_po(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v > 0:
        return _css_badge("#dbeafe", "#1e40af")
    return "color: #64748b"


def _style_demand_sched(val) -> str:
    if pd.isna(val):
        return ""
    return "background-color: #eff6ff; color: #1e40af; font-weight: 500"


def _style_demand_unsched(val) -> str:
    if pd.isna(val):
        return ""
    return "background-color: #f5f3ff; color: #5b21b6; font-weight: 500"


def _style_demand_total(val) -> str:
    if pd.isna(val):
        return ""
    return "background-color: #fff7ed; color: #9a3412; font-weight: 700"


def _style_lead_time(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v >= 14:
        return _css_badge("#fee2e2", "#991b1b")
    if v >= 7:
        return _css_badge("#fef3c7", "#92400e")
    return _css_badge("#dcfce7", "#166534")


def _style_days_of_supply(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v <= 7:
        return _css_badge("#fee2e2", "#991b1b")
    if v <= 14:
        return _css_badge("#ffedd5", "#9a3412")
    if v <= 30:
        return _css_badge("#fef3c7", "#92400e")
    return _css_badge("#dcfce7", "#166534")


def _style_shortage_level(val) -> str:
    mapping = {
        "Critical": _css_badge("#dc2626", "#ffffff"),
        "Warning": _css_badge("#ffedd5", "#9a3412"),
        "Watch": _css_badge("#fef3c7", "#92400e"),
        "Healthy": _css_badge("#dcfce7", "#166534"),
    }
    return mapping.get(str(val).strip(), "")


def _style_reorder_urgency(val) -> str:
    mapping = {
        "Emergency": _css_badge("#991b1b", "#ffffff"),
        "Urgent": _css_badge("#ea580c", "#ffffff"),
        "Routine": _css_badge("#dbeafe", "#1e40af"),
        "Hold": _css_badge("#dcfce7", "#166534"),
    }
    return mapping.get(str(val).strip(), "")


def _style_reorder_qty(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v > 0:
        return _css_badge("#fef2f2", "#b91c1c")
    return "color: #64748b; background-color: #f8fafc"


def _style_explanation(val) -> str:
    if pd.isna(val):
        return ""
    return "color: #334155; font-size: 0.85em"


def _style_confidence(val) -> str:
    if pd.isna(val):
        return ""
    try:
        v = float(val)
    except (ValueError, TypeError):
        return ""
    if v >= 0.9:
        return _css_badge("#dcfce7", "#166534")
    if v >= 0.75:
        return _css_badge("#fef3c7", "#92400e")
    return _css_badge("#fee2e2", "#991b1b")


def _style_maint_type(val) -> str:
    mapping = {
        "Emergency": _css_badge("#fee2e2", "#991b1b"),
        "Corrective": _css_badge("#ffedd5", "#9a3412"),
        "Preventive": _css_badge("#dbeafe", "#1e40af"),
    }
    return mapping.get(str(val).strip(), "")


def _style_status(val) -> str:
    mapping = {
        "Operational": _css_badge("#dcfce7", "#166534"),
        "Completed": _css_badge("#dcfce7", "#166534"),
        "Scheduled": _css_badge("#dbeafe", "#1e40af"),
        "In Progress": _css_badge("#fef3c7", "#92400e"),
        "Down": _css_badge("#fee2e2", "#991b1b"),
    }
    return mapping.get(str(val).strip(), "")


def _style_bool(val) -> str:
    if pd.isna(val):
        return ""
    txt = str(val).strip().lower()
    if txt in ("1", "true", "yes"):
        return _css_badge("#fee2e2", "#991b1b")
    if txt in ("0", "false", "no"):
        return _css_badge("#f1f5f9", "#475569", bold=False)
    return ""


def _style_currency(val) -> str:
    if pd.isna(val):
        return ""
    return "background-color: #ecfdf5; color: #065f46; font-weight: 600"


def _style_alert_label(val) -> str:
    txt = str(val).strip().lower()
    if "out of stock" in txt:
        return _css_badge("#991b1b", "#ffffff")
    if "safety stock" in txt:
        return _css_badge("#dc2626", "#ffffff")
    if "reorder point" in txt or "running low" in txt:
        return _css_badge("#ffedd5", "#9a3412")
    if "forecast" in txt:
        return _css_badge("#fef3c7", "#92400e")
    return _css_badge("#e0f2fe", "#0369a1")


def _apply_column_styles(df: pd.DataFrame, rules: dict, formats: dict | None = None):
    """Apply per-attribute style rules safely only to columns present in df."""
    styler = df.style
    for col, fn in rules.items():
        if col in df.columns:
            styler = styler.map(fn, subset=[col])
    if formats:
        active_fmt = {c: f for c, f in formats.items() if c in df.columns}
        if active_fmt:
            styler = styler.format(active_fmt, na_rep="—")
    return styler


def style_priorities_table(df: pd.DataFrame):
    """Style every attribute column in the Asset Maintenance Priority Queue table."""
    rules = {
        "priority_rank": _style_rank,
        "asset_id": _style_id,
        "asset_name": _style_name,
        "production_line": _style_soft_tag,
        "criticality_tier": _style_criticality,
        "failure_risk_score": _style_risk_score,
        "priority_score": _style_priority_score,
        "estimated_hours_required": _style_hours,
        "parts_readiness_status": _style_readiness,
        "fits_budget": _style_fits_budget,
        "recommended_action": _style_action,
    }
    formats = {
        "failure_risk_score": "{:.1f}",
        "priority_score": "{:.1f}",
        "estimated_hours_required": "{:.1f} hrs",
    }
    return _apply_column_styles(df, rules, formats)


def style_forecasts_table(df: pd.DataFrame):
    """Style every attribute column in the Spare Parts Demand & Reorder table."""
    rules = {
        "part_id": _style_id,
        "canonical_name": _style_name,
        "abc_class": _style_abc,
        "ved_class": _style_ved,
        "stock_on_hand": _style_stock,
        "open_po_qty": _style_open_po,
        "scheduled_demand_qty": _style_demand_sched,
        "predicted_unscheduled_qty": _style_demand_unsched,
        "total_predicted_demand": _style_demand_total,
        "effective_lead_time_days": _style_lead_time,
        "days_of_supply": _style_days_of_supply,
        "shortage_alert_level": _style_shortage_level,
        "reorder_urgency": _style_reorder_urgency,
        "recommended_reorder_qty": _style_reorder_qty,
        "explanation_text": _style_explanation,
    }
    formats = {
        "scheduled_demand_qty": "{:.1f}",
        "predicted_unscheduled_qty": "{:.1f}",
        "total_predicted_demand": "{:.1f}",
        "days_of_supply": "{:.1f} d",
        "effective_lead_time_days": "{:.0f} d",
    }
    return _apply_column_styles(df, rules, formats)


def style_aliases_table(df: pd.DataFrame):
    """Style every attribute column in the Cleaned Duplicate Item Names table."""
    rules = {
        "raw_name": _style_soft_tag,
        "canonical_part_id": _style_id,
        "canonical_name": _style_name,
        "match_confidence": _style_confidence,
    }
    formats = {"match_confidence": "{:.2f}"}
    return _apply_column_styles(df, rules, formats)


def style_activity_groups_table(df: pd.DataFrame):
    """Style every attribute column in the Grouped Maintenance Activities table."""
    rules = {
        "activity_group": _style_name,
        "maintenance_type": _style_maint_type,
        "work_orders": lambda v: "" if pd.isna(v) else _css_badge("#eff6ff", "#1e40af"),
        "avg_downtime_hrs": _style_hours,
    }
    formats = {"avg_downtime_hrs": "{:.1f} hrs"}
    return _apply_column_styles(df, rules, formats)


def style_explorer_table(df: pd.DataFrame):
    """Automatically apply attribute-level styling to any SmartMaint database table."""
    rules = {
        "asset_id": _style_id,
        "part_id": _style_id,
        "canonical_part_id": _style_id,
        "work_order_id": _style_id,
        "vendor_id": _style_id,
        "asset_name": _style_name,
        "canonical_name": _style_name,
        "vendor_name": _style_name,
        "production_line": _style_soft_tag,
        "category": _style_soft_tag,
        "activity_group": _style_soft_tag,
        "criticality_tier": _style_criticality,
        "status": _style_status,
        "maintenance_type": _style_maint_type,
        "abc_class": _style_abc,
        "ved_class": _style_ved,
        "parts_readiness_status": _style_readiness,
        "shortage_alert_level": _style_shortage_level,
        "reorder_urgency": _style_reorder_urgency,
        "priority_rank": _style_rank,
        "failure_risk_score": _style_risk_score,
        "priority_score": _style_priority_score,
        "days_of_supply": _style_days_of_supply,
        "effective_lead_time_days": _style_lead_time,
        "avg_lead_time_days": _style_lead_time,
        "stock_on_hand": _style_stock,
        "open_po_qty": _style_open_po,
        "recommended_reorder_qty": _style_reorder_qty,
        "match_confidence": _style_confidence,
        "reliability_score": _style_confidence,
        "health_anomaly_flag": _style_bool,
        "is_critical_for_asset": _style_bool,
        "is_preferred": _style_bool,
        "is_bottleneck_shift": _style_bool,
        "is_synthetic_breakdown": _style_bool,
        "downtime_cost_per_hour": _style_currency,
        "unit_cost": _style_currency,
        "unit_price": _style_currency,
        "estimated_holding_cost_saved": _style_currency,
        "explanation_text": _style_explanation,
    }
    return _apply_column_styles(df, rules)


def style_stock_alerts_table(df: pd.DataFrame):
    """Style every attribute column in the active automatic stock alerts table."""
    rules = {
        "Alert": _style_alert_label,
        "part_id": _style_id,
        "canonical_name": _style_name,
        "stock_on_hand": _style_stock,
        "open_po_qty": _style_open_po,
        "days_of_supply": _style_days_of_supply,
        "shortage_alert_level": _style_shortage_level,
        "recommended_reorder_qty": _style_reorder_qty,
    }
    return _apply_column_styles(df, rules)


def style_csv_preview(df: pd.DataFrame):
    """Apply subtle attribute styling to uploaded CSV preview tables."""
    return style_explorer_table(df)


# ==============================================================================
# Plotly Chart Styling Helpers
# ==============================================================================

def style_health_chart(fig):
    """Apply cohesive executive styling to the 90-day asset health dual-axis chart."""
    palette = ["#2563eb", "#ea580c", "#059669"]
    for idx, trace in enumerate(fig.data):
        color = palette[idx % len(palette)]
        trace.update(line=dict(color=color, width=2.4))
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#0f172a", size=12),
        title=dict(font=dict(size=15, color="#0f172a")),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=58, b=24),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#e2e8f0")
    fig.update_yaxes(showgrid=True, gridcolor="#e2e8f0")
    return fig


def style_demand_chart(fig):
    """Apply cohesive executive styling to the stock vs. predicted demand bar chart."""
    color_map = {
        "stock_on_hand": "#059669",
        "total_predicted_demand": "#ea580c",
    }
    name_map = {
        "stock_on_hand": "Current Stock",
        "total_predicted_demand": "Predicted Demand",
    }
    for trace in fig.data:
        if trace.name in color_map:
            trace.update(marker_color=color_map[trace.name], name=name_map[trace.name])
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#0f172a", size=12),
        title=dict(font=dict(size=15, color="#0f172a")),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title_text=""),
        margin=dict(l=20, r=20, t=58, b=30),
        xaxis_tickangle=-25,
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="#e2e8f0")
    return fig


def render_capacity_bar(used_hrs: float, budget_hrs: float, jobs_fit: int, jobs_deferred: int) -> None:
    """Render an interactive color-coded technician capacity utilization bar."""
    pct = 0.0 if budget_hrs <= 0 else min(100.0, (used_hrs / budget_hrs) * 100.0)
    if pct >= 95:
        color = "#dc2626"
    elif pct >= 75:
        color = "#d97706"
    else:
        color = "#059669"
    st.markdown(
        f"""
        <div class="sm-capacity-wrap">
            <div class="sm-capacity-head">
                <span>Technician Capacity Used: {used_hrs:.1f} / {budget_hrs:.1f} hrs ({pct:.0f}%)</span>
                <span>{jobs_fit} scheduled • {jobs_deferred} deferred</span>
            </div>
            <div class="sm-capacity-track">
                <div class="sm-capacity-fill" style="width:{pct:.1f}%; background:{color};"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_strip(items: list[tuple[str, str]]) -> None:
    """Render a compact horizontal row of live filtered summary chips."""
    chips = "".join(
        f'<span class="sm-stat-chip">{html.escape(k)}: <b>{html.escape(v)}</b></span>'
        for k, v in items
    )
    st.markdown(f'<div class="sm-stat-strip">{chips}</div>', unsafe_allow_html=True)


def make_risk_gauge(score: float, title: str = "Failure Risk Score"):
    """Build a Plotly gauge indicator for an asset failure risk score (0–100)."""
    import plotly.graph_objects as go

    val = float(score)
    bar_color = "#dc2626" if val >= 70 else "#d97706" if val >= 45 else "#059669"
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=val,
            number={"suffix": "", "font": {"size": 30, "color": "#0f172a"}},
            title={"text": title, "font": {"size": 14, "color": "#334155"}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748b"},
                "bar": {"color": bar_color, "thickness": 0.28},
                "bgcolor": "#ffffff",
                "borderwidth": 1,
                "bordercolor": "#cbd5e1",
                "steps": [
                    {"range": [0, 45], "color": "#dcfce7"},
                    {"range": [45, 70], "color": "#fef3c7"},
                    {"range": [70, 100], "color": "#fee2e2"},
                ],
                "threshold": {"line": {"color": "#0f172a", "width": 3}, "thickness": 0.78, "value": val},
            },
        )
    )
    fig.update_layout(
        paper_bgcolor="#ffffff",
        height=205,
        margin=dict(l=22, r=22, t=38, b=10),
    )
    return fig


def style_generic_chart(fig):
    """Apply consistent light executive styling to supplementary Plotly charts."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#0f172a", size=12),
        title=dict(font=dict(size=15, color="#0f172a")),
        hovermode="closest",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title_text=""),
        margin=dict(l=20, r=20, t=54, b=26),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="#e2e8f0")
    return fig
