# viha_app.py
import streamlit as st
from openai import OpenAI
import os, json
from io import BytesIO
from gtts import gTTS
import speech_recognition as sr
from dotenv import load_dotenv

# -------------------------------
# Load environment variables
# -------------------------------
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

# -------------------------------
# Page Setup
# -------------------------------
st.set_page_config(page_title="Viha Hospitals - Voice Chatbot", layout="wide")

# -------------------------------
# Custom CSS for Apollo-like UI
# -------------------------------
st.markdown("""
    <style>
    body {
        background-color: #f9fafc;
        font-family: 'Poppins', sans-serif;
    }
    .hero {
        background: linear-gradient(135deg, #eaf3ff, #fff8f0);
        padding: 3rem;
        border-radius: 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .hero h1 {
        color: #0056b3;
        font-size: 2.5rem;
        font-weight: 700;
    }
    .hero p {
        color: #333;
        font-size: 1.1rem;
        margin-top: 0.5rem;
    }
    .btn-primary {
        background-color: #0078ff;
        color: white;
        padding: 0.7rem 1.5rem;
        border-radius: 8px;
        text-decoration: none;
        font-weight: 600;
    }
    .section-title {
        text-align: center;
        font-size: 1.8rem;
        color: #004aad;
        font-weight: 700;
        margin-top: 3rem;
        margin-bottom: 1rem;
    }
    .card-container {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 1rem;
        margin-bottom: 2rem;
    }
    .info-card {
        background-color: white;
        padding: 1.5rem;
        width: 200px;
        border-radius: 15px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        text-align: center;
    }
    .info-card h3 {
        color: #0078ff;
        margin: 0.5rem 0;
    }
    .dept-card {
        padding: 1rem;
        border-radius: 12px;
        width: 180px;
        color: white;
        text-align: center;
        font-weight: 600;
    }
    .chat-box {
        background-color: white;
        padding: 2rem;
        border-radius: 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        margin-top: 2rem;
    }
    </style>
""", unsafe_allow_html=True)

# -------------------------------
# Load Viha Data
# -------------------------------
try:
    with open("viha_data.json", "r") as f:
        viha = json.load(f)
except FileNotFoundError:
    st.error("❌ 'viha_data.json' not found. Please make sure it's in the same folder as this script.")
    st.stop()

# -------------------------------
# HERO SECTION
# -------------------------------
col1, col2 = st.columns([1.5, 1])
with col1:
    st.markdown("""
    <div class="hero">
        <div>
            <h1>Consult Our Trusted Doctors, Book an Appointment</h1>
            <p>The best of modern healthcare to ensure you stay healthy, always.</p>
            <a class="btn-primary" href="#">Book Appointment</a>
        </div>
    </div>
    """, unsafe_allow_html=True)

# -------------------------------
# WHY CHOOSE VIHA
# -------------------------------
st.markdown('<div class="section-title">Why Choose Viha Hospitals?</div>', unsafe_allow_html=True)
st.markdown("""
<div class="card-container">
    <div class="info-card"><h3>73+</h3><p>Hospitals</p></div>
    <div class="info-card"><h3>400+</h3><p>Clinics</p></div>
    <div class="info-card"><h3>1000+</h3><p>Diagnostics</p></div>
    <div class="info-card"><h3>5000+</h3><p>Pharmacies</p></div>
    <div class="info-card"><h3>10000+</h3><p>Doctors</p></div>
</div>
""", unsafe_allow_html=True)

# -------------------------------
# CENTRES OF EXCELLENCE
# -------------------------------
st.markdown('<div class="section-title">Centres of Excellence</div>', unsafe_allow_html=True)

colors = ["#ff6b6b", "#feca57", "#48dbfb", "#1dd1a1", "#5f27cd", "#54a0ff"]
departments = ["Cardiology", "Orthopaedics", "Oncology", "Neurology", "Gastroenterology", "Nephrology & Urology"]

cols = st.columns(3)
for i, dept in enumerate(departments):
    with cols[i % 3]:
        st.markdown(f"""
        <div class="dept-card" style="background-color:{colors[i % len(colors)]}; margin:0.5rem;">
            {dept}
        </div>
        """, unsafe_allow_html=True)

# -------------------------------
# CHATBOT SECTION
# -------------------------------
st.markdown('<div class="section-title">Ask Viha AI Assistant</div>', unsafe_allow_html=True)

st.markdown('<div class="chat-box">', unsafe_allow_html=True)

if 'history' not in st.session_state:
    st.session_state['history'] = []

st.write("🎤 Press 'Record' to ask a question (8 seconds max):")

query = None
if st.button("🎙️ Record Voice"):
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("Recording... Speak now.")
        audio_data = recognizer.listen(source, phrase_time_limit=8)
        st.info("Processing audio...")
    try:
        query = recognizer.recognize_google(audio_data)
        st.success("✅ You said: " + query)
    except Exception as e:
        st.error("Speech recognition error: " + str(e))
        query = None

user_query = query if query else st.text_input("Or type your question here:")

if user_query:
    system_prompt = (
        "You are Viha Hospitals' virtual assistant. Respond clearly, briefly, and kindly. "
        "Use the following hospital info when relevant."
    )
    viha_context = (
        f"Timings: {viha.get('timings','N/A')}. "
        f"Emergency: {viha.get('emergency','N/A')}. "
        f"Departments: {', '.join(viha.get('departments', []))}."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "system", "content": viha_context},
        {"role": "user", "content": user_query}
    ]

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.3,
            max_tokens=400
        )
        answer = response.choices[0].message.content
        st.markdown(f"**💬 Viha Bot:** {answer}")
        st.session_state.history.append({"q": user_query, "a": answer})

        # Text-to-speech output
        tts = gTTS(answer)
        audio_fp = BytesIO()
        tts.write_to_fp(audio_fp)
        audio_fp.seek(0)
        st.audio(audio_fp, format='audio/mp3')

    except Exception as e:
        st.error(f"⚠️ Error with OpenAI API: {e}")

# Display chat history
if st.session_state.history:
    st.markdown("---")
    st.subheader("🕘 Chat History")
    for chat in reversed(st.session_state.history):
        st.markdown(f"**You:** {chat['q']}")
        st.markdown(f"**Viha Bot:** {chat['a']}")
        st.markdown("---")

st.markdown('</div>', unsafe_allow_html=True)
