# appbot.py
import streamlit as st
from openai import OpenAI
import os
import json
from io import BytesIO
from gtts import gTTS
import speech_recognition as sr
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)

# Streamlit app setup
st.set_page_config(page_title="Viha Hospitals - Voice Chatbot", layout="centered")
st.title("🏥 Viha Hospitals - Voice Chatbot")
st.write("Ask health questions or hospital-specific queries. (Note: This is not a replacement for professional medical advice.)")

# Load Viha knowledge base
try:
    with open("viha_data.json", "r") as f:
        viha = json.load(f)
except FileNotFoundError:
    st.error("❌ 'viha_data.json' not found. Please make sure it's in the same folder as this script.")
    st.stop()

# Sidebar: hospital info
st.sidebar.header("📘 Viha Quick Info")
st.sidebar.write(f"**Timings:** {viha.get('timings', 'N/A')}")
st.sidebar.write("**Departments:** " + ", ".join(viha.get("departments", [])))
st.sidebar.write("**Emergency:** " + viha.get("emergency", "N/A"))

# Initialize session state
if 'history' not in st.session_state:
    st.session_state['history'] = []

# Record voice input
st.write("🎤 Press the 'Record' button and speak (8 seconds max):")
query = None

if st.button("Record (prototype)"):
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("Recording... Please speak now.")
        audio_data = recognizer.listen(source, phrase_time_limit=8)
        st.info("Processing audio...")

    try:
        query = recognizer.recognize_google(audio_data)
        st.success("✅ You said: " + query)
    except Exception as e:
        st.error("Could not transcribe audio: " + str(e))
        query = None

# Text input fallback
user_query = query if query else st.text_input("Or type your question here:")

# When user asks a question
if user_query:
    system_prompt = (
        "You are Viha Hospitals' virtual medical assistant. "
        "Answer empathetically and clearly. Provide Viha-specific information when relevant, "
        "using the provided context. Keep responses short and easy to understand."
    )

    # Add hospital context
    viha_context = (
        f"Viha Hospitals details: Timings - {viha.get('timings','N/A')}. "
        f"Emergency - {viha.get('emergency','N/A')}. "
        f"Departments - {', '.join(viha.get('departments', []))}."
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "system", "content": "Context: " + viha_context},
        {"role": "user", "content": user_query}
    ]

    try:
        # Call OpenAI Chat API (new syntax)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.2,
            max_tokens=400
        )

        answer = response.choices[0].message.content
        st.markdown("**💬 Viha Bot:** " + answer)

        # Save conversation
        st.session_state.history.append({"q": user_query, "a": answer})

        # Text-to-speech
        tts = gTTS(answer)
        audio_fp = BytesIO()
        tts.write_to_fp(audio_fp)
        audio_fp.seek(0)
        st.audio(audio_fp, format='audio/mp3')

    except Exception as e:
        st.error(f"⚠️ Error communicating with OpenAI API: {e}")

# Display chat history
if st.session_state.history:
    st.markdown("---")
    st.subheader("🕘 Chat History")
    for chat in reversed(st.session_state.history):
        st.markdown(f"**You:** {chat['q']}")
        st.markdown(f"**Viha Bot:** {chat['a']}")
        st.markdown("---")
