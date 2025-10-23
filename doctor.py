# ===============================
# viha_app.py — Real-Time Voice Assistant (Standalone)
# ===============================

import os, re, json
from io import BytesIO
from difflib import get_close_matches
import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS

# Optional imports
try:
    import speech_recognition as sr
except:
    sr = None

# ===============================
# SETUP
# ===============================
st.set_page_config(page_title="Viha Hospitals", page_icon="🏥", layout="wide")
load_dotenv()

# ===============================
# DATA (Embedded JSON)
# ===============================
viha = {
    "hospital_info": {
        "name": "Viha Care Hospital",
        "contact": "9493377718",
        "address": "Plot No. 22, Hi-Tech City, Hyderabad",
    },
    "doctors": [
        {
            "name": "Dr. Arjun Mehta",
            "specialization": "Cardiology",
            "experience": "12 years",
            "availability": "Mon - Sat, 9 AM - 5 PM",
        },
        {
            "name": "Dr. Sneha Iyer",
            "specialization": "Orthopaedics",
            "experience": "10 years",
            "availability": "Mon - Fri, 10 AM - 6 PM",
        },
        {
            "name": "Dr. Ravi Kumar",
            "specialization": "Neurology",
            "experience": "15 years",
            "availability": "Mon - Sat, 11 AM - 4 PM",
        },
    ],
    "patients": [
        {
            "name": "Priya Sharma",
            "disease": "Cardiac Surgery",
            "treated_by": "Dr. Arjun Mehta",
        },
        {
            "name": "Amit Verma",
            "disease": "Knee Replacement",
            "treated_by": "Dr. Sneha Iyer",
        },
        {
            "name": "Kiran Reddy",
            "disease": "Migraine",
            "treated_by": "Dr. Ravi Kumar",
        },
    ],
    "departments": [
        "Cardiology",
        "Orthopaedics",
        "Neurology",
        "General Medicine",
        "Pediatrics",
    ],
    "timings": "Mon - Sat, 8 AM - 8 PM",
    "emergency": "+91 9493377718",
}

# ===============================
# UTILS
# ===============================
def norm(s):
    """Normalize text for fuzzy matching"""
    return re.sub(r"[^a-z0-9 ]+", "", s.lower()).strip()


def say_text(text):
    """Convert text to speech and play"""
    try:
        fp = BytesIO()
        gTTS(text).write_to_fp(fp)
        fp.seek(0)
        st.audio(fp, format="audio/mp3")
    except Exception as e:
        st.error(f"Speech error: {e}")


def find_doctor_by_name(name):
    """Find doctor by fuzzy name match"""
    name_norm = norm(name)
    for doc in viha["doctors"]:
        if norm(doc["name"]) in name_norm or name_norm in norm(doc["name"]):
            return doc
    matches = get_close_matches(name_norm, [norm(d["name"]) for d in viha["doctors"]], n=1, cutoff=0.6)
    if matches:
        for d in viha["doctors"]:
            if norm(d["name"]) == matches[0]:
                return d
    return None


def find_doctors_by_department(dep):
    """Find doctors by department"""
    dep_norm = dep.lower()
    return [d for d in viha["doctors"] if dep_norm in d["specialization"].lower()]


def fuzzy_department_lookup(txt):
    """Fuzzy match for department"""
    matches = get_close_matches(txt, [d.lower() for d in viha["departments"]], n=1, cutoff=0.6)
    return matches[0].title() if matches else None


def summarize_doctors(lst):
    """Format list of doctors"""
    if not lst:
        return "No doctors found in this department."
    return "\n".join(
        [
            f"• **{d['name']}** — {d['specialization']} ({d['experience']}, {d['availability']})"
            for d in lst
        ]
    )

# ===============================
# STYLES
# ===============================
st.markdown("""
<style>
html, body, [data-testid="stAppViewContainer"] {
  background: linear-gradient(180deg, #f9feff 0%, #e8f6f8 100%);
  color: #08313F;
  font-family: 'Poppins', sans-serif;
}
.viha-hero {
  display: flex; gap: 2rem; align-items: center;
  background: rgba(255,255,255,0.75);
  border-radius: 18px; padding: 1.6rem 2rem;
  box-shadow: 0 6px 20px rgba(0,0,0,0.06);
}
.viha-title { font-size: 2.3rem; font-weight: 800; color: #004B5A; }
.viha-sub { font-size: 1.2rem; font-weight: 600; color: #007A8E; margin-top: -0.3rem; }
.viha-chip {
  background: #E6F9FC; color: #007A8E; padding: .35rem .8rem;
  border-radius: 8px; margin-right: .5rem; border: 1px solid #C3EEFC;
}
.viha-answer {
  background: white; border-left: 4px solid #007A8E;
  border-radius: 10px; padding: 1rem; margin-top: .5rem;
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
}
</style>
""", unsafe_allow_html=True)

# ===============================
# VOICE ASSISTANT
# ===============================
def voice_to_text():
    """Capture voice and convert to text"""
    if not sr:
        st.warning("SpeechRecognition not installed. Please install it using 'pip install SpeechRecognition pyaudio'")
        return None
    try:
        r = sr.Recognizer()
        with sr.Microphone() as source:
            st.info("🎙️ Listening... (Speak now)")
            audio = r.listen(source, phrase_time_limit=6)
            text = r.recognize_google(audio)
            st.success(f"🗣️ You said: {text}")
            return text
    except sr.UnknownValueError:
        st.warning("Could not understand the audio.")
    except sr.RequestError:
        st.error("Speech service unavailable. Check your internet.")
    return None

# ===============================
# MAIN APP UI
# ===============================
st.markdown("<div class='viha-hero'><div><div class='viha-title'>🏥 Viha Care Hospital</div><div class='viha-sub'>Your Voice Assistant for Better Health</div></div></div>", unsafe_allow_html=True)
st.markdown("## 💬 Viha Voice Assistant")

col1, col2 = st.columns([1, 1])
user_query = col1.text_input("Ask anything (e.g., 'Cardiology', 'Dr. Arjun Mehta', 'hospital timings')")

if col2.button("🎙️ Speak"):
    voice_input = voice_to_text()
    if voice_input:
        user_query = voice_input

# ===============================
# PROCESS QUERY
# ===============================
if user_query:
    query = user_query.lower()
    answer = ""

    # Find by doctor name
    doc = find_doctor_by_name(query)
    if doc:
        answer = f"👨‍⚕️ **{doc['name']}** specializes in **{doc['specialization']}** with **{doc['experience']}** experience. Availability: {doc['availability']}."
    
    # Find by department
    elif any(dep.lower() in query for dep in [d.lower() for d in viha["departments"]]):
        for dep in viha["departments"]:
            if dep.lower() in query:
                lst = find_doctors_by_department(dep)
                answer = f"🩺 Doctors in **{dep}**:\n\n{summarize_doctors(lst)}"
                break

    # Fuzzy department lookup
    else:
        dep = fuzzy_department_lookup(query)
        if dep:
            lst = find_doctors_by_department(dep)
            answer = f"🩺 Doctors in **{dep}**:\n\n{summarize_doctors(lst)}"
        elif "timing" in query or "open" in query or "hours" in query:
            answer = f"🕒 Viha Hospital Timings: **{viha['timings']}**"
        elif "emergency" in query or "contact" in query or "phone" in query:
            info = viha["hospital_info"]
            answer = f"🚑 For emergencies, contact **{info['contact']}**.\n📍 Address: {info['address']}"
        elif "address" in query or "location" in query:
            answer = f"📍 Viha Hospital is located at: **{viha['hospital_info']['address']}**"
        elif "hospital" in query:
            info = viha["hospital_info"]
            answer = f"🏥 **{info['name']}** — Contact: {info['contact']}, Address: {info['address']}"
        else:
            answer = "❓ I'm sorry, I couldn't find relevant information. Try asking about departments, doctors, or timings."

    st.markdown(f"<div class='viha-answer'>{answer}</div>", unsafe_allow_html=True)
    say_text(answer)

else:
    st.info("🗣️ You can type your question or use voice input to talk to Viha Assistant.")

# ===============================
# END OF FILE
# ===============================
