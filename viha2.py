# viha_app.py
import os, json, re
from io import BytesIO
from difflib import get_close_matches
from datetime import datetime, timedelta
import streamlit as st
from dotenv import load_dotenv
from gtts import gTTS

# optional
try: import speech_recognition as sr
except: sr = None
try: from openai import OpenAI
except: OpenAI = None

# ========== Setup ==========
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY) if (OPENAI_API_KEY and OpenAI) else None

st.set_page_config(page_title="Viha Hospitals", page_icon="🩺", layout="wide")

# ========== Styles ==========
st.markdown("""
<style>
/* Remove Streamlit system warnings */
#root .stAlert, div[data-testid="stNotification"] {display:none !important;}

/* Background */
html, body, [data-testid="stAppViewContainer"]{
  background: linear-gradient(180deg,#f9feff 0%,#e8f6f8 100%);
  color:#08313F;
  font-family:'Poppins',sans-serif;
}
.block-container{padding:2rem 2rem 3rem 2rem;}

/* Hero */
.viha-hero{
  display:flex;gap:2rem;align-items:center;
  background:rgba(255,255,255,0.75);
  border:1px solid rgba(0,0,0,0.05);
  border-radius:18px;
  box-shadow:0 6px 20px rgba(0,0,0,0.06);
  padding:1.6rem 2rem;
  backdrop-filter:blur(12px);
}
.viha-title{font-size:2.3rem;font-weight:800;color:#004B5A;margin:0;}
.viha-sub{font-size:1.2rem;font-weight:600;color:#007A8E;margin-bottom:1rem;}
.viha-p{color:#0A2F3A;font-size:1.05rem;line-height:1.6;}
.viha-chip{
  display:inline-block;background:#E6F9FC;color:#007A8E;
  border-radius:8px;padding:0.35rem 0.8rem;font-weight:600;margin-right:.5rem;
  border:1px solid #C3EEF5;
}

/* Card Grid */
.viha-section{padding:1rem 1rem;background:rgba(255,255,255,0.85);
  border-radius:16px;box-shadow:0 4px 20px rgba(0,0,0,0.05);margin-top:1rem;}
.viha-card{
  text-align:center;border-radius:14px;padding:1rem;
  background:white;border:1px solid #EAF5F7;
  box-shadow:0 3px 12px rgba(0,0,0,0.05);
  transition:transform .15s ease, box-shadow .15s ease;
}
.viha-card:hover{transform:translateY(-4px);
  box-shadow:0 10px 24px rgba(0,122,142,0.15);}
.viha-card-title{margin-top:.5rem;font-weight:700;color:#004B5A;}
.viha-card-icon{font-size:1.7rem;}

/* Gradient Buttons */
.stButton>button, .viha-btn{
  background:linear-gradient(135deg,#16C9E1,#007A8E);
  color:white !important;
  border:none;border-radius:10px;
  font-weight:700;
  padding:.55rem 1rem;
  width:100%;
  box-shadow:0 6px 18px rgba(0,122,142,0.25);
  transition:all .2s ease;
}
.stButton>button:hover{opacity:.93;transform:translateY(-1px);}
.stButton>button:active{transform:translateY(1px);}

/* Chat box */
.viha-answer{
  background:white;border-left:4px solid #007A8E;
  border-radius:10px;padding:1rem;margin-top:.5rem;
  box-shadow:0 2px 10px rgba(0,0,0,0.05);
  color:#0A2F3A;
}

/* Alerts */
.viha-alert{
  background:white;border:1px solid #FFD5B0;
  color:#7A3E00;font-weight:600;
  border-radius:10px;padding:.8rem 1rem;margin-top:1rem;
  box-shadow:0 3px 10px rgba(122,62,0,0.08);
}

/* Inputs */
input,textarea,select{color:#0A2F3A !important;}
input::placeholder,textarea::placeholder{color:#0A2F3A;opacity:.7;}
</style>
""", unsafe_allow_html=True)

# ========== Load Data ==========
def load_viha():
    try:
        with open("viha_data.json","r",encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        st.error("❌ viha_data.json missing!")
        st.stop()
viha=load_viha()
timings=viha.get("timings","N/A")
emergency=viha.get("emergency","N/A")
departments=viha.get("departments",[])
doctors=viha.get("doctors",[])

# ========== Utilities ==========
def norm(s): return re.sub(r"[^a-z0-9 ]+","",s.lower()).strip()
doctor_name_norm_map={norm(d.get("name","")):d for d in doctors if "name" in d}

def find_doctors_by_department(dep):
    return [d for d in doctors if d.get("department","").lower()==dep.lower()]
def fuzzy_department_lookup(txt):
    if not departments:return None
    m=get_close_matches(txt,departments,n=1,cutoff=0.6)
    return m[0] if m else None
def find_doctor_by_name(txt):
    t=norm(txt)
    for k,v in doctor_name_norm_map.items():
        if k in t:return v
    g=get_close_matches(t,list(doctor_name_norm_map.keys()),n=1,cutoff=0.7)
    return doctor_name_norm_map.get(g[0]) if g else None
def summarize_doctors(lst):
    return "\n".join([f"• **{d['name']}** — {d['department']} | {d['available']}" for d in lst]) if lst else "No doctors found."
def say_text(t):
    try:
        fp=BytesIO(); gTTS(t).write_to_fp(fp); fp.seek(0)
        st.audio(fp,format="audio/mp3")
    except: pass

# ========== Session ==========
if "page" not in st.session_state: st.session_state.page="home"
if "selected_dept" not in st.session_state: st.session_state.selected_dept=None
if "show_form" not in st.session_state: st.session_state.show_form=False
def go_home(): st.session_state.page="home"; st.session_state.selected_dept=None; st.session_state.show_form=False
def go_dept(d): st.session_state.page="dept"; st.session_state.selected_dept=d; st.session_state.show_form=False

# ========== Components ==========
def hero_section():
    local_img="stethoscope.png"
    img=local_img if os.path.exists(local_img) else "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Stethoscope_icon.png/512px-Stethoscope_icon.png"
    c1,c2=st.columns([1.2,1])
    with c1:
        st.markdown(f"""
        <div class='viha-hero'>
          <div style='flex:1'>
            <div class='viha-title'>VIHA HOSPITALS</div>
            <div class='viha-sub'>Your Trusted Health Partner</div>
            <p class='viha-p'>Comprehensive, compassionate care — connecting patients with the right specialists and services quickly.</p>
            <div style='margin-top:1rem;'>
              <span class='viha-chip'>🕒 Timings: {timings}</span>
              <span class='viha-chip'>🚑 Emergency: {emergency}</span>
            </div>
          </div>
        </div>""",unsafe_allow_html=True)
    with c2:
        st.image(img,use_column_width=True,caption="Care with precision")

def search_and_voice():
    st.markdown("### 🔎 Search doctors or departments")
    q=st.text_input("Type your query (e.g., 'Cardiology', 'Dr. A...')",key="search")
    c1,c2=st.columns([1,1])
    voice=None
    with c1:
        if st.button("🔍 Search"): return q
    with c2:
        if st.button("🎧 Record Voice") and sr:
            r=sr.Recognizer()
            with sr.Microphone() as src:
                st.info("Listening for 7s...")
                a=r.listen(src,phrase_time_limit=7)
                voice=r.recognize_google(a)
                st.success(f"You said: {voice}")
                return voice
    return q

def department_grid():
    st.markdown("### 🏥 Our Specialities")
    if not departments:
        st.markdown("<div class='viha-alert'>⚠ No departments configured.</div>",unsafe_allow_html=True)
        return
    icons=["❤️","🩺","🧠","🦴","👶","🧬","💉","🫀","👁️","🦷","🫁"]
    for i in range(0,len(departments),4):
        cols=st.columns(4)
        for j,col in enumerate(cols):
            idx=i+j
            if idx>=len(departments):continue
            with col:
                st.markdown(f"<div class='viha-card'><div class='viha-card-icon'>{icons[idx%len(icons)]}</div><div class='viha-card-title'>{departments[idx]}</div></div>",unsafe_allow_html=True)
                if st.button("View Doctors",key=f"dept{idx}"): go_dept(departments[idx])

def chat_assistant():
    st.markdown("### 💬 Viha Voice Assistant")
    q=st.text_input("Ask anything (timings, departments, availability)...",key="chat")
    c1,c2=st.columns([1,1])
    if c1.button("Ask") and q:
        doc=find_doctor_by_name(q)
        if doc: ans=f"**{doc['name']}** is available in **{doc['department']}** at **{doc['available']}**."
        else:
            dep=None
            for d in departments:
                if d.lower() in q.lower(): dep=d
            if not dep: dep=fuzzy_department_lookup(q)
            if dep:
                lst=find_doctors_by_department(dep)
                ans=f"Here are doctors in **{dep}**:\n\n{summarize_doctors(lst)}"
            else: ans="I'm sorry, I couldn't find that information."
        st.markdown(f"<div class='viha-answer'>{ans}</div>",unsafe_allow_html=True)
        say_text(ans)
    if c2.button("🔈 Read last answer"):
        pass

def appointment_form(dept,doc=None):
    st.markdown("### 📅 Book Appointment")
    with st.form("form",clear_on_submit=True):
        c1,c2=st.columns([1,1])
        with c1:
            n=st.text_input("Full Name *")
            p=st.text_input("Phone *")
            a=st.number_input("Age",0,120,25)
        with c2:
            d=st.date_input("Preferred Date",datetime.today())
            t=st.time_input("Preferred Time",datetime.now().time())
            dept_sel=st.selectbox("Department",departments,index=max(0,departments.index(dept) if dept in departments else 0))
        docs=[x.get("name","") for x in find_doctors_by_department(dept_sel)] or ["Any available doctor"]
        doc_sel=st.selectbox("Doctor",docs,index=docs.index(doc) if doc in docs else 0)
        c=st.text_area("Describe your concern (optional)")
        if st.form_submit_button("Confirm Appointment"):
            if not n or not p: st.error("Please fill required fields.")
            else:
                st.success(f"✅ Appointment booked with **{doc_sel}** on **{d} at {t}**")

def department_page():
    d=st.session_state.selected_dept
    st.header(f"🔷 {d}")
    lst=find_doctors_by_department(d)
    if not lst:
        st.markdown("<div class='viha-alert'>⚠ No doctors found.</div>",unsafe_allow_html=True)
    for i,x in enumerate(lst):
        with st.expander(f"{x['name']} — {x['available']}"):
            st.write(f"**Qualification:** {x.get('qualification','N/A')}")
            st.write(f"**Experience:** {x.get('experience','N/A')}")
            st.write(f"**Room/OP:** {x.get('room','N/A')}")
            if st.button("Book Appointment",key=f"b{i}"): st.session_state.show_form=True; st.session_state.pre_doc=x["name"]
    st.markdown("---")
    c1,c2=st.columns(2)
    if c1.button("⬅️ Back to Home"): go_home()
    if c2.button("📅 Book Appointment"): st.session_state.show_form=True
    if st.session_state.show_form:
        appointment_form(d,st.session_state.get("pre_doc"))

def home_page():
    hero_section()
    q=search_and_voice()
    if q:
        for d in departments:
            if d.lower() in q.lower(): go_dept(d); st.experimental_rerun()
    department_grid()
    st.markdown("---")
    chat_assistant()

# ========== Router ==========
if st.session_state.page=="home": home_page()
else: department_page()
