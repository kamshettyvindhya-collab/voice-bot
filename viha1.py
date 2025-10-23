import os
import json
import re
from io import BytesIO
from difflib import get_close_matches
import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS
import speech_recognition as sr
from openai import OpenAI

# ----------------------------------
# Load environment variables
# ----------------------------------
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    st.warning("⚠️ OPENAI_API_KEY not set in environment.")
    client = None
else:
    client = OpenAI(api_key=OPENAI_API_KEY)

# ----------------------------------
# Page Setup
# ----------------------------------
st.set_page_config(page_title="Viha Hospitals - Voice Assistant", page_icon="🏥", layout="wide")

# ----------------------------------
# CSS
# ----------------------------------
st.markdown("""
<style>
body { font-family: 'Poppins', sans-serif; background-color: #f8fafc; }
.section-title { text-align: center; font-size: 1.8rem; font-weight: 800; color: #004aad; margin-top: 1.5rem; }
.chat-box { background: white; border-radius: 20px; padding: 1.5rem; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
</style>
""", unsafe_allow_html=True)

# ----------------------------------
# Load JSON
# ----------------------------------
try:
    with open("viha_data.json", "r", encoding="utf-8") as f:
        viha = json.load(f)
except Exception as e:
    st.error(f"❌ Could not load viha_data.json: {e}")
    st.stop()

# Extract info safely
timings = viha.get("timings", "Not available")
emergency = viha.get("emergency", "Not available")
departments = viha.get("departments", [])
doctors = viha.get("doctors", [])

# ----------------------------------
# Helper Functions
# ----------------------------------
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", str(s).lower()).strip()

def get_doc_field(doc, *keys):
    """Try to find first available key among aliases."""
    for k in keys:
        if k in doc:
            return doc[k]
    return "N/A"

doctor_name_map = {norm(get_doc_field(d, "name")): d for d in doctors if get_doc_field(d, "name") != "N/A"}

def find_doctor_by_name(query: str):
    q = norm(query)
    for n, d in doctor_name_map.items():
        if n in q:
            return d
    close = get_close_matches(q, list(doctor_name_map.keys()), n=1, cutoff=0.7)
    if close:
        return doctor_name_map[close[0]]
    return None

def find_doctors_by_department(query: str):
    q = norm(query)
    matched = []
    for dep in departments:
        if norm(dep) in q:
            matched.append(dep)
    # Synonyms
    synonyms = {
        "heart": "Cardiology", "cardio": "Cardiology",
        "brain": "Neurology", "neuro": "Neurology",
        "cancer": "Oncology", "bone": "Orthopaedics", "ortho": "Orthopaedics"
    }
    for key, dep in synonyms.items():
        if key in q:
            matched.append(dep)
    docs = [d for d in doctors if get_doc_field(d, "department", "dept") in matched]
    return docs

def build_answer(query: str):
    """Respond using JSON data only."""
    doc = find_doctor_by_name(query)
    if doc:
        name = get_doc_field(doc, "name")
        dept = get_doc_field(doc, "department", "dept")
        avail = get_doc_field(doc, "available", "availability", "timing", "schedule")
        return (
            f"👨‍⚕️ **{name}**\n\n"
            f"- Department: **{dept}**\n"
            f"- Availability: **{avail}**\n"
            f"- Hospital Timings: **{timings}**\n"
            f"- Emergency: **{emergency}**"
        )
    dept_docs = find_doctors_by_department(query)
    if dept_docs:
        msg = "Here are the available specialists:\n\n"
        for d in dept_docs:
            name = get_doc_field(d, "name")
            dept = get_doc_field(d, "department", "dept")
            avail = get_doc_field(d, "available", "availability", "timing")
            msg += f"• **{name}** ({dept}, Available: {avail})\n"
        return msg
    return "I couldn’t find that in Viha’s database. Please check the name or department."

# ----------------------------------
# Chat UI
# ----------------------------------
st.markdown('<div class="section-title">💬 Ask Viha Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="chat-box">', unsafe_allow_html=True)

if 'history' not in st.session_state:
    st.session_state['history'] = []

col1, col2 = st.columns([1, 1])
query = None
with col1:
    if st.button("🎙️ Record Voice"):
        recognizer = sr.Recognizer()
        try:
            with sr.Microphone() as source:
                st.info("🎧 Listening... Speak now.")
                audio = recognizer.listen(source, timeout=8)
                st.info("🧠 Processing...")
                query = recognizer.recognize_google(audio)
                st.success(f"✅ You said: {query}")
        except Exception as e:
            st.error(f"Voice input error: {e}")

with col2:
    st.caption("💡 Tip: If mic doesn’t work, type below 👇")

user_query = query or st.text_input("Ask something about doctors, departments, or hospital info:")

if user_query:
    answer = build_answer(user_query)
    st.markdown(f"**🤖 Viha Bot:** {answer}")
    st.session_state['history'].append({"q": user_query, "a": answer})

    # TTS
    try:
        tts = gTTS(answer)
        buf = BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        st.audio(buf, format="audio/mp3")
    except Exception as e:
        st.info(f"(Text-to-speech unavailable: {e})")

# History
if st.session_state['history']:
    st.markdown("---")
    st.subheader("🕘 Chat History")
    for chat in reversed(st.session_state['history'][-10:]):
        st.markdown(f"**You:** {chat['q']}")
        st.markdown(f"**Viha:** {chat['a']}")
        st.markdown("---")

st.markdown("</div>", unsafe_allow_html=True)
