import httpx
import ollama
import streamlit as st
from streamlit_folium import st_folium

from backend.data_loader import EnvironmentalDataError, prepare_outbreak_summary
from backend.llm_engine import get_ai_recommendation
from backend.map_generator import create_outbreak_map
from backend.hospital_dashboard import get_hospital_data


# ---------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------

st.set_page_config(
    page_title="EpiSense Dashboard",
    page_icon="🩺",
    layout="wide"
)


# ---------------------------------------------------
# CUSTOM CSS (UI POLISH)
# ---------------------------------------------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background-color: #0B1220;
    color: white;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #111827;
    border-right: 1px solid #1F2937;
}

/* Main Title */
.main-title {
    font-size: 42px;
    font-weight: 700;
    color: white;
    margin-bottom: 10px;
}

/* Subtitle */
.sub-title {
    font-size: 20px;
    color: #CBD5E1;
    margin-bottom: 30px;
}

/* Section Titles */
.section-title {
    font-size: 26px;
    font-weight: 600;
    margin-top: 30px;
    margin-bottom: 15px;
    color: #F8FAFC;
}

/* Buttons */
.stButton > button {
    width: 100%;
    background-color: #2563EB;
    color: white;
    border-radius: 10px;
    border: none;
    padding: 12px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #1D4ED8;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------
# HEADER
# ---------------------------------------------------

st.markdown("""
<div class="main-title">
🩺 EpiSense — AI Disease Prevention Dashboard
</div>

<div class="sub-title">
Predict Early → Prevent Faster → Act Smarter
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# ---------------------------------------------------
# SIDEBAR
# ---------------------------------------------------

st.sidebar.markdown("## Public Health Control Center")

location = st.sidebar.selectbox(
    "Select Locality",
    [
        "KR Puram",
        "Whitefield"
    ]
)

disease = st.sidebar.selectbox(
    "Select Disease",
    [
        "Dengue",
        "Viral Fever",
        "Respiratory Infection"
    ]
)

analyze_button = st.sidebar.button("Analyze Outbreak")


# ---------------------------------------------------
# MAIN LOGIC
# ---------------------------------------------------

if analyze_button:
    st.session_state.pop("summary", None)
    with st.spinner("Loading outbreak data..."):
        try:
            st.session_state.summary = prepare_outbreak_summary(location, disease)
        except EnvironmentalDataError as exc:
            st.error(str(exc))
            st.stop()

outbreak_data = st.session_state.get("summary")
if outbreak_data and (outbreak_data["location"], outbreak_data["disease"]) == (location, disease):
    # -----------------------------------------------
    # TOP METRICS
    # -----------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("📍 Location", outbreak_data["location"])

    with col2:
        st.metric("🦠 Disease", outbreak_data["disease"])

    with col3:
        st.metric("📈 New Cases", outbreak_data["new_cases"])

    st.markdown("---")

    # -----------------------------------------------
    # OUTBREAK DATA SUMMARY
    # -----------------------------------------------

    st.markdown("""
    <div class="section-title">
    📊 Outbreak Data Summary
    </div>
    """, unsafe_allow_html=True)

    st.caption("Case totals include all matching report dates. Viral Fever uses the FEVER category.")
    st.json(outbreak_data)

    st.markdown("---")

    # -----------------------------------------------
    # AI RECOMMENDATIONS
    # -----------------------------------------------

    st.markdown("""
    <div class="section-title">
    🤖 AI Government Recommendations
    </div>
    """, unsafe_allow_html=True)

    if analyze_button:
        st.session_state.recommendation = None
        with st.spinner("Requesting recommendations from local Ollama..."):
            try:
                st.session_state.recommendation = get_ai_recommendation(outbreak_data)
            except (ConnectionError, httpx.HTTPError, ollama.ResponseError, ollama.RequestError):
                st.session_state.recommendation = None

    if st.session_state.get("recommendation"):
        st.write(st.session_state.recommendation)
    else:
        st.warning(
            "AI recommendations unavailable. Check that Ollama is running and "
            "the phi3 model is installed, then click Analyze Outbreak to retry."
        )

    st.markdown("---")

    # -----------------------------------------------
    # LIVE OUTBREAK MAP
    # -----------------------------------------------

    st.markdown("""
    <div class="section-title">
    🗺 Outbreak Risk Map
    </div>
    """, unsafe_allow_html=True)

    st.caption("Map markers show example risk levels. They do not update with the selected reports.")
    outbreak_map = create_outbreak_map()

    st_folium(
        outbreak_map,
        returned_objects=[],
        use_container_width=True,
        height=500
    )

    st.markdown("---")

    # -----------------------------------------------
    # HOSPITAL READINESS
    # -----------------------------------------------

    st.markdown("""
    <div class="section-title">
    🏥 Clinical Monitoring & Hospital Readiness
    </div>
    """, unsafe_allow_html=True)

    hospital_data = get_hospital_data(location)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Hospital Availability")
        st.metric(
            "Total Hospitals in Locality",
            outbreak_data["total_hospitals"]
        )

    with col2:
        st.markdown("### Hospital Types")
        st.dataframe(
            hospital_data[
                ["hospital_name", "hospital_type"]
            ],
            width="stretch"
        )

else:
    st.info(
        "Select locality and disease, then click Analyze Outbreak"
    )
