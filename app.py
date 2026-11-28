"""Attendance IQ: stateless attendance analytics. Run with: streamlit run app.py"""

import streamlit as st

st.set_page_config(
    page_title="Attendance IQ",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from attendance_iq.ui import styles, views  # noqa: E402  (after set_page_config)

styles.inject()
views.run()
