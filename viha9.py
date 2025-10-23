# viha_app.py
import os, json, re
from io import BytesIO
from difflib import get_close_matches

import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS
import speech_recognition as sr
from openai import OpenAI

# -------------------------------
# Load environment variables
# -------------------------------
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    st.warning("OPENAI_API_KEY not set in environment. Text answers will fail without it.")
client = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# -------------------------------
# Page Setup
# -------------------------------
st.set_page_config(page_title="Viha Hospitals - Voice Chat", page_icon="🩺", layout="wide")

# -------------------------------
# Custom CSS for Apollo-like UI
# -------------------------------
st.markdown("""
    <style>
    :root {
        --primary: #0078ff;
        --accent: #004aad;
        --muted: #f9fafc;
        --text: #0f172a;
    }
    body {
        background-color: var(--muted);
        font-family: 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    .hero {
        background: linear-gradient(135deg, #eaf3ff, #fff8ef);
        padding: 2.5rem;
        border-radius: 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        border: 1px solid rgba(0,0,0,0.05);
    }
    .hero h1 {
        color: #0056b3;
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0;
    }
    .hero p {
        color: #333;
        font-size: 1.05rem;
        margin-top: 0.5rem;
    }
    .btn-primary {
        background-color: var(--primary);
        color: white !important;
        padding: 0.7rem 1.2rem;
        border-radius: 10px;
        text-decoration: none !important;
        font-weight: 700;
        display: inline-block;
        border: none;
    }
    .section-title {
        text-align: center;
        font-size: 1.6rem;
        color: var(--accent);
        font-weight: 800;
        margin-top: 2.2rem;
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
        padding: 1.2rem;
        width: 200px;
        border-radius: 15px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        text-align: center;
        border: 1px solid rgba(0,0,0,0.04);
    }
    .info-card h3 {
        color: var(--primary);
        margin: 0.4rem 0;
        font-weight: 900;
        font-size: 1.6rem;
    }
    .dept-card {
        padding: 1rem;
        border-radius: 12px;
        width: 100%;
        color: white;
        text-align: center;
        font-weight: 700;
        box-shadow: 0 8px 24px rgba(0,0,0,0.06);
        border: 1px solid rgba(255,255,255,0.4);
    }
    .chat-box {
        background-color: white;
        padding: 1.5rem;
        border-radius: 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        margin-top: 1rem;
        border: 1px solid rgba(0,0,0,0.04);
    }
    .pill {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        background: #eef5ff;
        color: #1d4ed8;
        font-size: 0.8rem;
        font-weight: 700;
        margin-left: 0.4rem;
    }
    </style>
""", unsafe_allow_html=True)

# -------------------------------
# Utility: Text Normalization
# -------------------------------
def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", s.lower()).strip()

# -------------------------------
# Load Viha Data
# -------------------------------
try:
    with open("viha_data.json", "r", encoding="utf-8") as f:
        viha = json.load(f)
except FileNotFoundError:
    st.error("❌ 'viha_data.json' not found in current path. Please place the file next to this app.")
    st.stop()
except json.JSONDecodeError as e:
    st.error(f"❌ 'viha_data.json' is not valid JSON. Error: {e}")
    st.stop()

timings = viha.get("timings", "N/A")
emergency = viha.get("emergency", "N/A")
departments = viha.get("departments", [])
doctors = viha.get("doctors", [])

# Precompute maps for fast lookup
doctor_names = [d.get("name", "") for d in doctors if isinstance(d, dict)]
doctor_name_norm_map = {norm(d.get("name","")): d for d in doctors if "name" in d}
department_norm_set = set(norm(dep) for dep in departments)

# -------------------------------
# HERO SECTION
# -------------------------------
col1, col2 = st.columns([1.6, 1])
with col1:
    st.markdown("""
    <div class="hero">
        <div>
            <h1>Consult Our Trusted Doctors, Book an Appointment</h1>
            <p>The best of modern healthcare—fast, friendly, and reliable. Emergency services run 24×7.</p>
            <a class="btn-primary" href="#chat">Book Appointment</a>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.image("https://images.unsplash.com/photo-1584982751601-97dcc096659c?q=80&w=1200&auto=format&fit=crop", caption="Viha Care", use_column_width=True)

# -------------------------------
# WHY CHOOSE VIHA
# -------------------------------
st.markdown('<div class="section-title">Why Choose Viha <span class="pill">Trusted Network</span></div>', unsafe_allow_html=True)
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
colors = ["#ff6b6b", "#feca57", "#48dbfb", "#1dd1a1", "#a78bfa", "#fb7185"]
cols = st.columns(3)
for i, dept in enumerate(departments[:12] if departments else ["Cardiology","Orthopaedics","Oncology","Neurology","Gastroenterology","Urology"]):
    with cols[i % 3]:
        st.markdown(f"""
        <div class="dept-card" style="background-color:{colors[i % len(colors)]}; margin-bottom: 0.8rem;">
            {dept}
        </div>
        """, unsafe_allow_html=True)

# -------------------------------
# Helper: Search Doctors/Departments
# -------------------------------
def find_doctors_by_name(user_text: str):
    """Return (matches, used_fuzzy, suggested_name)"""
    if not user_text:
        return [], False, None
    t = norm(user_text)
    # Exact normalized match against known names inside text
    for nn, d in doctor_name_norm_map.items():
        if nn and nn in t:
            return [d], False, None
    # Fuzzy try: build candidate words/phrases from query
    name_targets = list(doctor_name_norm_map.keys())
    close = []
    for chunk in re.findall(r"[a-z0-9]+(?: [a-z0-9]+){0,3}", t):  # up to 4-gram
        close += get_close_matches(chunk, name_targets, n=1, cutoff=0.92)
    if close:
        # Deduplicate while preserving order
        seen = set()
        ordered = []
        for c in close:
            if c not in seen:
                seen.add(c)
                ordered.append(c)
        return [doctor_name_norm_map[c] for c in ordered], True, doctor_name_norm_map[ordered[0]]["name"] if ordered else None
    return [], False, None

def find_doctors_by_department(user_text: str):
    if not user_text:
        return []
    t = norm(user_text)
    hits = []
    for dep in departments:
        if norm(dep) in t:
            hits.append(dep)
    # Basic synonyms mapping (extend as needed)
    synonyms = {
        "heart": "Cardiology",
        "cardiologist": "Cardiology",
        "bone": "Orthopaedics",
        "ortho": "Orthopaedics",
        "cancer": "Oncology",
        "brain": "Neurology",
        "neuro": "Neurology",
    }
    for key, dep in synonyms.items():
        if key in t and dep not in hits:
            hits.append(dep)
    if not hits:
        # fuzzy department
        close = get_close_matches(t, [norm(d) for d in departments], n=1, cutoff=0.9)
        if close:
            for dep in departments:
                if norm(dep) == close[0]:
                    hits.append(dep)
                    break
    if not hits:
        return []
    # Gather doctors in any matched dept
    matched_docs = [d for d in doctors if d.get("department") in hits]
    return matched_docs

def summarize_doctors(docs):
    lines = []
    for d in docs:
        name = d.get("name","Unknown")
        dept = d.get("department","")
        avail = d.get("available","")
        extra = []
        if dept: extra.append(dept)
        if avail: extra.append(f"Available: {avail}")
        lines.append(f"• {name}" + (f" ({', '.join(extra)})" if extra else ""))
    return "\n".join(lines) if lines else "No doctors found."

# -------------------------------
# Smart Response Builder
# -------------------------------
def build_direct_answer(user_query: str):
    """
    Try to answer WITHOUT model when we have exact data:
    1) Doctor name mentioned -> return that doctor's details
    2) Department mentioned -> list doctors from that department
    Returns (answer_text or None)
    """
    if not user_query:
        return None

    # 1) Check for doctor by name (exact or fuzzy)
    name_matches, used_fuzzy, suggested = find_doctors_by_name(user_query)
    if name_matches:
        doc = name_matches[0]
        name = doc.get("name","Doctor")
        dept = doc.get("department","Department")
        avail = doc.get("available","Timings not listed")
        prefix = f"Here are the details for **{name}**:"
        if used_fuzzy and suggested:
            prefix = f"I think you meant **{suggested}**. Here are the details:"
        return (
            f"{prefix}\n\n"
            f"- Department: **{dept}**\n"
            f"- Availability: **{avail}**\n"
            f"- Hospital Timings: **{timings}**\n"
            f"- Emergency: **{emergency}**\n\n"
            f"If you'd like, I can proceed to book an appointment with **{name}**."
        )

    # 2) Check for department -> list doctors
    dept_docs = find_doctors_by_department(user_query)
    if dept_docs:
        header = "Here are the available specialists:\n\n"
        return header + summarize_doctors(dept_docs) + f"\n\nHospital Timings: **{timings}** · Emergency: **{emergency}**"

    return None

# -------------------------------
# System Prompt for Model
# -------------------------------
system_prompt = (
    "You are Viha Hospitals' virtual assistant. "
    "Use ONLY the provided hospital context to answer factual questions about doctors and departments. "
    "When the user mentions a doctor name, return their department and availability. "
    "When the user mentions a department or symptom, list relevant doctors. "
    "If a doctor is not in records, say: 'Doctor not found in Viha records.' "
    "Be concise and helpful."
)

# Build a compact, structured context string for the model
doctors_info = " | ".join(
    f"{d.get('name','Unknown')} ({d.get('department','Unknown')}; {d.get('available','No timings')})"
    for d in doctors
)
viha_context = (
    f"Timings: {timings}. "
    f"Emergency: {emergency}. "
    f"Departments: {', '.join(departments)}. "
    f"Doctors: {doctors_info}."
)

# -------------------------------
# CHATBOT SECTION
# -------------------------------
st.markdown('<div id="chat" class="section-title">Ask Viha AI Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="chat-box">', unsafe_allow_html=True)

if 'history' not in st.session_state:
    st.session_state['history'] = []

st.write("🎤 Press **Record** to ask a voice question (8 seconds) or type below.")

# Voice input
query = None
colv1, colv2 = st.columns([1,1])
with colv1:
    if st.button("🎙️ Record Voice"):
        recognizer = sr.Recognizer()
        try:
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
        except Exception as e:
            st.error("Microphone not available or permissions denied. " + str(e))
            query = None
with colv2:
    st.caption("Tip: If voice doesn’t work in browser, type your query below.")

# Text input
user_query = query if query else st.text_input("Or type your question (e.g., 'Book appointment with Dr. Priya', 'Is a cardiologist available today?')", key="typed_query")

# Booking simulation state
if 'pending_doctor' not in st.session_state:
    st.session_state['pending_doctor'] = None

# Handle query
if user_query:
    # 1) Try to directly answer from structured data (strong correlation)
    direct = build_direct_answer(user_query)

    if direct:
        answer = direct
    else:
        # 2) Fall back to model using our structured context
        if client is None:
            answer = "I couldn't reach the AI service. Meanwhile, please mention a doctor name or department to fetch details directly."
        else:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "system", "content": viha_context},
                {"role": "user", "content": user_query}
            ]
            try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=messages,
                    temperature=0.2,
                    max_tokens=400
                )
                answer = response.choices[0].message.content
            except Exception as e:
                answer = f"⚠️ Error with OpenAI API: {e}"

    # Push to UI
    st.markdown(f"**💬 Viha Bot:** {answer}")
    st.session_state.history.append({"q": user_query, "a": answer})

    # Speak out the answer
    try:
        tts = gTTS(answer)
        audio_fp = BytesIO()
        tts.write_to_fp(audio_fp)
        audio_fp.seek(0)
        st.audio(audio_fp, format='audio/mp3')
    except Exception as e:
        st.info(f"(Text-to-speech unavailable: {e})")

    # If the answer references a single doctor, offer quick booking CTA
    matches, _, _ = find_doctors_by_name(user_query)
    if matches:
        st.session_state['pending_doctor'] = matches[0].get("name")
    else:
        # If user asked by department and we have exactly one doctor, offer booking
        dept_docs = find_doctors_by_department(user_query)
        if len(dept_docs) == 1:
            st.session_state['pending_doctor'] = dept_docs[0].get("name")
        else:
            st.session_state['pending_doctor'] = None

# Booking CTA
if st.session_state.get('pending_doctor'):
    with st.container():
        st.markdown("---")
        st.subheader("Quick Action")
        c1, c2 = st.columns([1,2])
        with c1:
            st.write(f"Proceed to book an appointment with **{st.session_state['pending_doctor']}**?")
        with c2:
            if st.button("✅ Confirm Booking"):
                st.success(f"Appointment request placed for **{st.session_state['pending_doctor']}**. Our team will contact you to confirm the slot.")
                st.session_state['pending_doctor'] = None

# Display chat history
if st.session_state.history:
    st.markdown("---")
    st.subheader("🕘 Chat History")
    for chat in reversed(st.session_state.history[-20:]):
        st.markdown(f"**You:** {chat['q']}")
        st.markdown(f"**Viha :** {chat['a']}")
        st.markdown("---")

st.markdown('</div>', unsafe_allow_html=True)
