#!/bin/bash
cd "$(dirname "$0")"
echo "Starting BOF Control Suite - Streamlit Web App..."
echo "Open your browser at: http://localhost:8501"
streamlit run streamlit_app/streamlit_app.py
