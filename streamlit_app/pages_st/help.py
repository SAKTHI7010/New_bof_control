"""Help tab — full documentation rendered from the DOC list in panel_help.py."""
from __future__ import annotations
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st

# Import the DOC list from the Tkinter panel (data only, no Tk calls)
from bof_gui.doc_content import DOC


def _render_doc_item(kind: str, payload) -> str:
    """Convert a (kind, payload) doc entry to styled HTML."""
    if kind == "h2":
        return f'<div class="doc-h2">{payload}</div>'
    elif kind == "h3":
        return f'<div class="doc-h3">{payload}</div>'
    elif kind == "p":
        return f'<div class="doc-p">{payload}</div>'
    elif kind == "eq":
        escaped = payload.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return f'<div class="doc-eq">{escaped}</div>'
    elif kind == "note":
        return f'<div class="doc-note">ℹ &nbsp;{payload}</div>'
    elif kind == "warn":
        return f'<div class="doc-warn">⚠ &nbsp;{payload}</div>'
    elif kind == "hint":
        return f'<div class="doc-hint">{payload}</div>'
    elif kind == "table":
        rows = payload
        if not rows:
            return ""
        header = rows[0]
        data   = rows[1:]
        th_cells = "".join(f"<th>{h}</th>" for h in header)
        body_rows = "".join(
            "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
            for row in data
        )
        return f'<table class="doc-table"><thead><tr>{th_cells}</tr></thead><tbody>{body_rows}</tbody></table>'
    return ""


def render(state) -> None:  # noqa: ARG001
    st.markdown(
        '<h2 style="margin:0 0 0.75rem">Documentation — BOF Integrated Control Model</h2>',
        unsafe_allow_html=True,
    )

    # Build all HTML in one pass and emit it (faster than per-item st.markdown calls)
    # But Streamlit truncates very long HTML blocks, so chunk by h2 sections.
    current_chunk: list[str] = []

    def flush():
        if current_chunk:
            st.markdown("\n".join(current_chunk), unsafe_allow_html=True)
            current_chunk.clear()

    for kind, payload in DOC:
        if kind == "h2" and current_chunk:
            flush()
        current_chunk.append(_render_doc_item(kind, payload))

    flush()
