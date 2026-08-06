"""
Dark-theme CSS injection for the BOF Control Suite Streamlit app.

Palette is matched EXACTLY to the Tkinter desktop theme (theme.py :root variables)
so both front-ends are visually identical.
"""
import streamlit as st


def inject_css():
    st.markdown("""
<style>
/* ── Google Font ─────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;700&display=swap');

/* ── CSS Custom Properties ───────────────────────────────────── */
:root {
  --bg:        #0E1620;
  --bg2:       #0A111A;
  --panel:     #16202C;
  --panel2:    #1B2836;
  --inset:     #111A24;
  --line:      #2A3947;
  --line2:     #33475A;
  --ink:       #E9F1F8;
  --ink-dim:   #93A8BA;
  --ink-faint: #5F7789;
  --hot:       #FF7A18;
  --hot2:      #FFB020;
  --hot-soft:  #2A2016;
  --ok:        #33D69A;
  --ok-soft:   #16281F;
  --warn:      #FFC24B;
  --warn-soft: #2A2415;
  --alarm:     #FF5252;
  --alarm-soft:#2A1717;
}

/* ── Global reset ────────────────────────────────────────────── */
html, body, [data-testid="stApp"] {
  background-color: var(--bg) !important;
  color: var(--ink) !important;
  font-family: 'Inter', 'Segoe UI', sans-serif !important;
}

/* ── Main block ──────────────────────────────────────────────── */
[data-testid="stMain"] {
  background-color: var(--bg) !important;
}

[data-testid="block-container"] {
  padding: 0 1rem 1rem 1rem !important;
  max-width: 100% !important;
}

/* ── Sidebar (left navigation rail) ─────────────────────────── */
[data-testid="stSidebar"] {
  background-color: var(--bg2) !important;
  border-right: 1px solid var(--line) !important;
  min-width: 170px !important;
  max-width: 200px !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
  color: var(--ink-faint) !important;
  font-size: 0.7rem !important;
  font-weight: 700 !important;
  letter-spacing: 0.08em !important;
  text-transform: uppercase !important;
  padding: 1rem 1rem 0.4rem 1rem !important;
  margin: 0 !important;
}

/* Radio nav buttons */
[data-testid="stSidebar"] [data-testid="stRadio"] label {
  display: block !important;
  color: var(--ink-dim) !important;
  font-size: 0.9rem !important;
  font-weight: 600 !important;
  padding: 0.6rem 1rem !important;
  border-radius: 4px !important;
  cursor: pointer !important;
  transition: background 0.15s, color 0.15s !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
  background: var(--panel) !important;
  color: var(--ink) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] [aria-checked="true"] + div {
  color: var(--hot) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {
  gap: 0 !important;
}

/* ── Headings ────────────────────────────────────────────────── */
h1 { color: var(--ink) !important; font-size: 1.45rem !important; font-weight: 700 !important; }
h2 { color: var(--ink) !important; font-size: 1.2rem  !important; font-weight: 600 !important; }
h3 { color: var(--ink) !important; font-size: 1.0rem  !important; font-weight: 600 !important; }

/* ── Cards ───────────────────────────────────────────────────── */
.bof-card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 6px;
  margin-bottom: 0.75rem;
  overflow: hidden;
  transition: transform 0.2s, box-shadow 0.2s;
}
.bof-card:hover {
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4) !important;
}
.bof-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.6rem 0.9rem;
  border-bottom: 1px solid var(--line);
}
.bof-card-title {
  color: var(--ink);
  font-size: 0.875rem;
  font-weight: 600;
  margin: 0;
}
.bof-card-note {
  color: var(--ink-faint);
  font-size: 0.75rem;
  margin: 0;
}
.bof-card-body {
  padding: 0.75rem 0.9rem;
}

/* Card coloring based on pages */
.card-overview { border-top: 4px solid var(--hot) !important; box-shadow: 0 4px 15px rgba(255, 122, 24, 0.08) !important; }
.card-charge   { border-top: 4px solid #33D69A !important; box-shadow: 0 4px 15px rgba(51, 214, 154, 0.08) !important; }
.card-charts   { border-top: 4px solid #5B8CFF !important; box-shadow: 0 4px 15px rgba(91, 140, 255, 0.08) !important; }
.card-dry      { border-top: 4px solid #FF5252 !important; box-shadow: 0 4px 15px rgba(255, 82, 82, 0.08) !important; }
.card-model    { border-top: 4px solid #8C6BFF !important; box-shadow: 0 4px 15px rgba(140, 107, 255, 0.08) !important; }
.card-data     { border-top: 4px solid #33D3E3 !important; box-shadow: 0 4px 15px rgba(51, 211, 227, 0.08) !important; }
.card-help     { border-top: 4px solid #A6E24B !important; box-shadow: 0 4px 15px rgba(166, 226, 75, 0.08) !important; }
.card-valid    { border-top: 4px solid #FFB020 !important; box-shadow: 0 4px 15px rgba(255, 176, 32, 0.08) !important; }

/* ── KPI tiles ───────────────────────────────────────────────── */
.kpi-tile {
  background: var(--inset);
  border: 1px solid var(--line);
  border-radius: 5px;
  padding: 0.6rem 0.75rem 0.5rem;
  transition: transform 0.15s, border-color 0.15s;
}
.kpi-tile:hover {
  transform: translateY(-2px);
  border-color: var(--line2) !important;
  box-shadow: 0 4px 12px rgba(0,0,0,0.3) !important;
}
.kpi-label {
  color: var(--ink-dim);
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 0.25rem;
}
.kpi-value {
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--hot);
  line-height: 1.1;
}
.kpi-value.normal { color: var(--ink); }
.kpi-unit {
  color: var(--ink-faint);
  font-size: 0.7rem;
  margin-left: 0.2rem;
  vertical-align: bottom;
}
.kpi-bar-track {
  margin-top: 0.45rem;
  height: 4px;
  background: var(--line);
  border-radius: 2px;
  overflow: hidden;
}
.kpi-bar-fill {
  height: 100%;
  border-radius: 2px;
  transition: width 0.2s;
}

/* ── Advisory box ────────────────────────────────────────────── */
.advice-box {
  background: var(--inset);
  border: 1px solid var(--line);
  border-radius: 5px;
  padding: 0.75rem 0.9rem;
  display: flex;
  gap: 0.75rem;
  align-items: flex-start;
  box-shadow: inset 0 0 10px rgba(0,0,0,0.4);
}
.advice-icon {
  font-size: 1.3rem;
  font-weight: 700;
  min-width: 1.8rem;
  text-align: center;
  padding-top: 0.1rem;
}
.advice-heading {
  font-size: 0.95rem;
  font-weight: 600;
  margin-bottom: 0.2rem;
}
.advice-para {
  color: var(--ink-dim);
  font-size: 0.82rem;
  line-height: 1.5;
}
.advice-rec {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.78rem;
  margin-top: 0.35rem;
}

/* ── Signal meters ───────────────────────────────────────────── */
.sig-meter {
  background: var(--inset);
  border: 1px solid var(--line);
  border-radius: 5px;
  padding: 0.5rem 0.6rem;
  text-align: left;
  transition: transform 0.15s;
}
.sig-meter:hover {
  transform: scale(1.03);
}
.sig-name { color: var(--ink-dim); font-size: 0.7rem; font-weight: 700; text-transform: uppercase; }
.sig-val  { font-family: 'JetBrains Mono', monospace; font-size: 1.0rem; font-weight: 700; margin: 0.25rem 0; }
.sig-sub  { color: var(--ink-faint); font-size: 0.68rem; margin-top: 0.2rem; }
.sig-bar-track { height:4px; background: var(--line); border-radius:2px; overflow:hidden; margin: 0.35rem 0 0.1rem; }
.sig-bar-fill  { height:100%; border-radius:2px; }

/* ── Header banner ───────────────────────────────────────────── */
.bof-header {
  background: linear-gradient(90deg, var(--panel) 0%, var(--panel2) 100%);
  border-bottom: 1px solid var(--line);
  padding: 0.7rem 1.2rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: -1rem -1rem 1rem -1rem;
  flex-wrap: wrap;
  gap: 0.5rem;
  box-shadow: 0 4px 15px rgba(0,0,0,0.5);
}
.bof-logo-box {
  background: var(--hot-soft);
  border: 1px solid var(--hot);
  border-radius: 4px;
  padding: 0.35rem 0.75rem;
  margin-right: 0.75rem;
}
.bof-logo-main { color: var(--hot);  font-size: 0.8rem; font-weight: 700; line-height: 1.2; }
.bof-logo-sub  { color: var(--ink-dim); font-size: 0.6rem; letter-spacing: 0.12em; }
.bof-title     { color: var(--ink); font-size: 1.1rem; font-weight: 700; }
.bof-subtitle  { color: var(--ink-dim); font-size: 0.78rem; }

/* ── Pill ────────────────────────────────────────────────────── */
.pill-stable { background:var(--ok-soft);   border:1px solid var(--ok);    color:var(--ok);   }
.pill-watch  { background:var(--warn-soft);  border:1px solid var(--warn);  color:var(--warn); }
.pill-risk   { background:var(--alarm-soft); border:1px solid var(--alarm); color:var(--alarm);}
.pill {
  border-radius: 4px;
  padding: 0.3rem 0.75rem;
  font-size: 0.82rem;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}
.pill-dot { width:8px; height:8px; border-radius:50%; display:inline-block; }

/* ── Clock box ───────────────────────────────────────────────── */
.clockbox {
  background: var(--inset);
  border: 1px solid var(--line);
  border-radius: 4px;
  padding: 0.35rem 0.75rem;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.88rem;
  display: inline-flex;
  gap: 1rem;
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}
.clockbox .t  { color: var(--ink); }
.clockbox .o2 { color: var(--hot2); }

/* ── Buttons ─────────────────────────────────────────────────── */
[data-testid="stButton"] > button {
  background: var(--panel2) !important;
  color: var(--ink) !important;
  border: 1px solid var(--line) !important;
  border-radius: 4px !important;
  font-family: 'Inter', sans-serif !important;
  font-weight: 600 !important;
  padding: 0.45rem 1rem !important;
  transition: all 0.15s ease-in-out !important;
}
[data-testid="stButton"] > button:hover {
  background: var(--line) !important;
  color: var(--ink) !important;
  transform: translateY(-1px) !important;
}
[data-testid="stButton"] > button[kind="primary"] {
  background: var(--hot) !important;
  color: #160B02 !important;
  border-color: var(--hot) !important;
}
[data-testid="stButton"] > button[kind="primary"]:hover {
  background: var(--hot2) !important;
  box-shadow: 0 0 10px rgba(255,122,24,0.4) !important;
}

/* ── Inputs ──────────────────────────────────────────────────── */
[data-testid="stNumberInput"] input,
[data-testid="stTextInput"]   input {
  background: var(--inset) !important;
  color: var(--ink) !important;
  border: 1px solid var(--line) !important;
  border-radius: 4px !important;
}
[data-testid="stNumberInput"] input:focus,
[data-testid="stTextInput"]   input:focus {
  border-color: var(--hot) !important;
  box-shadow: 0 0 0 2px rgba(255,122,24,0.2) !important;
}

/* ── Selectbox / combobox ────────────────────────────────────── */
[data-testid="stSelectbox"] > div > div {
  background: var(--inset) !important;
  color: var(--ink) !important;
  border: 1px solid var(--line) !important;
}

/* ── Slider ──────────────────────────────────────────────────── */
[data-testid="stSlider"] [role="slider"] {
  background: var(--hot) !important;
}
[data-testid="stSlider"] [data-testid="stThumbValue"] {
  color: var(--hot) !important;
}

/* ── DataFrame / table ───────────────────────────────────────── */
[data-testid="stDataFrame"] {
  background: var(--inset) !important;
  border: 1px solid var(--line) !important;
  border-radius: 4px !important;
}

/* ── Metric widget ───────────────────────────────────────────── */
[data-testid="stMetric"] {
  background: var(--inset) !important;
  border: 1px solid var(--line) !important;
  border-radius: 5px !important;
  padding: 0.5rem 0.75rem !important;
}
[data-testid="stMetricLabel"] p { color: var(--ink-dim) !important; font-size: 0.7rem !important; }
[data-testid="stMetricValue"]   { color: var(--hot) !important; font-family: 'JetBrains Mono', monospace !important; }

/* ── File uploader ───────────────────────────────────────────── */
[data-testid="stFileUploader"] {
  background: var(--inset) !important;
  border: 1px dashed var(--line2) !important;
  border-radius: 4px !important;
}

/* ── Divider ─────────────────────────────────────────────────── */
hr { border-color: var(--line) !important; margin: 0.5rem 0 !important; }

/* ── Status bar ──────────────────────────────────────────────── */
.status-bar {
  background: var(--bg2);
  border-top: 1px solid var(--line);
  padding: 0.35rem 1rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.72rem;
  color: var(--ink-faint);
  margin: 0.5rem -1rem -1rem -1rem;
  font-family: 'JetBrains Mono', monospace;
}

/* ── Legend chip ─────────────────────────────────────────────── */
.legend-row { display:flex; flex-wrap:wrap; gap:0.5rem 1rem; margin-top:0.4rem; }
.legend-chip { display:flex; align-items:center; gap:0.3rem; font-size:0.75rem; }
.legend-dot  { width:10px; height:10px; border-radius:2px; flex-shrink:0; }

/* ── Validation rows ─────────────────────────────────────────── */
.val-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.35rem 0.5rem;
  border-radius: 4px;
  font-size: 0.85rem;
  font-family: 'Inter', sans-serif;
}
.val-row:hover { background: rgba(255,255,255,0.03); }
.val-check   { font-family: 'JetBrains Mono', monospace; font-weight: 700; width: 1.2rem; }
.val-name    { flex: 1; color: var(--ink); }
.val-got     { font-family: 'JetBrains Mono', monospace; color: var(--hot2); min-width: 8rem; text-align:right; }
.val-exp     { color: var(--ink-faint); font-size: 0.78rem; min-width: 6rem; text-align:right; }

/* ── Help doc styles ─────────────────────────────────────────── */
.doc-h2 { color: var(--hot); font-size:1.05rem; font-weight:700; margin:1.25rem 0 0.5rem; border-bottom:1px solid var(--line); padding-bottom:0.35rem; }
.doc-h3 { color: var(--ink); font-size:0.9rem;  font-weight:600; margin:0.9rem 0 0.35rem; }
.doc-p  { color: var(--ink-dim); font-size:0.82rem; line-height:1.65; margin:0.4rem 0; }
.doc-eq {
  background: var(--inset);
  border-left: 3px solid var(--hot);
  border-radius: 0 4px 4px 0;
  padding: 0.6rem 0.9rem;
  margin: 0.5rem 0;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.78rem;
  color: var(--ink);
  white-space: pre;
  overflow-x: auto;
}
.doc-note {
  background: var(--inset);
  border: 1px solid var(--line);
  border-left: 3px solid var(--ok);
  border-radius: 0 4px 4px 0;
  padding: 0.55rem 0.9rem;
  margin: 0.5rem 0;
  color: var(--ink-dim);
  font-size: 0.8rem;
}
.doc-warn {
  background: var(--warn-soft);
  border: 1px solid var(--warn);
  border-left: 3px solid var(--warn);
  border-radius: 0 4px 4px 0;
  padding: 0.55rem 0.9rem;
  margin: 0.5rem 0;
  color: var(--warn);
  font-size: 0.8rem;
}
.doc-hint { color: var(--ink-faint); font-size: 0.75rem; font-style: italic; margin: 0.35rem 0; }
.doc-table { width:100%; border-collapse:collapse; margin: 0.5rem 0; font-size:0.78rem; }
.doc-table th { background:var(--panel2); color:var(--ink-dim); padding:0.35rem 0.6rem; text-align:left; font-weight:600; border:1px solid var(--line); }
.doc-table td { padding:0.3rem 0.6rem; border:1px solid var(--line); color:var(--ink-dim); vertical-align:top; }
.doc-table tr:hover td { background: rgba(255,255,255,0.02); }

/* ── Misc ────────────────────────────────────────────────────── */
.section-label {
  color: var(--hot);
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin: 0.6rem 0 0.3rem;
}
.output-row {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  padding: 0.25rem 0;
  border-bottom: 1px solid rgba(42,57,71,0.4);
  font-size: 0.84rem;
}
.output-label { color: var(--ink); flex: 1; }
.output-model { font-family: 'JetBrains Mono', monospace; color: var(--hot2); min-width:6rem; text-align:right; font-weight:700; }
.output-actual{ font-family: 'JetBrains Mono', monospace; color: var(--ink-faint); min-width:5rem; text-align:right; }
.output-unit  { color: var(--ink-faint); font-size:0.72rem; min-width:3rem; }
.turndown-cell {
  background: var(--inset);
  border: 1px solid var(--line);
  border-radius: 4px;
  padding: 0.5rem 0.4rem;
  text-align: center;
}
.turndown-label { color:var(--ink-dim); font-size:0.7rem; font-weight:600; margin-bottom:0.2rem; }
.turndown-value { font-family:'JetBrains Mono',monospace; font-size:1.15rem; font-weight:700; color:var(--ink); }
</style>
""", unsafe_allow_html=True)
