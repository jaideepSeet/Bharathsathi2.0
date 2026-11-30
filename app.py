import os, json, html, io
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv
from deep_translator import GoogleTranslator
from gtts import gTTS
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    from google import genai
except Exception:
    genai = None

load_dotenv()
DATA = Path(__file__).parent / "data" / "schemes.json"
st.set_page_config(page_title="BhashaSathi 2.0", page_icon="🌐", layout="wide")

LANGUAGES = {"English":"en","Kannada":"kn","Hindi":"hi","Telugu":"te","Tamil":"ta","Malayalam":"ml","Marathi":"mr","Bengali":"bn"}

@st.cache_data
def load_data():
    return json.loads(DATA.read_text(encoding="utf-8"))

SCHEMES = load_data()

st.markdown("""
<style>
.stApp{background:#f2f6ff;color:#172554}
.block-container{max-width:1150px;padding-top:1.5rem}
.hero{background:linear-gradient(120deg,#123c9c,#536dfe);padding:30px;border-radius:18px;color:white;margin-bottom:22px}
.hero h1,.hero p{color:white!important}
.card{background:white;border:1px solid #dbe5ff;border-radius:14px;padding:20px;margin:12px 0;box-shadow:0 4px 14px #183b7a12;color:#172554}
.card h3{color:#1d4ed8}
.pill{display:inline-block;padding:5px 11px;border-radius:20px;background:#e0eaff;color:#1e40af;font-size:12px;font-weight:700}
</style>""", unsafe_allow_html=True)

def translate(text, target):
    if not text or target == "en": return text
    try: return GoogleTranslator(source="auto", target=target).translate(text)
    except Exception: return text

def retrieve(query, count=3):
    docs = [" ".join([s["name"],s["category"],s["summary"],s["eligibility"]," ".join(s["keywords"])]) for s in SCHEMES]
    v = TfidfVectorizer(stop_words="english")
    m = v.fit_transform(docs + [query])
    scores = cosine_similarity(m[-1],m[:-1]).ravel()
    ids = scores.argsort()[::-1][:count]
    return [(SCHEMES[i],float(scores[i])) for i in ids if scores[i] > 0]

def gemini_answer(question, matches, lang):
    key = os.getenv("GEMINI_API_KEY","").strip()
    if not key or genai is None: return None
    context = "\n\n".join(f"{s['name']}\nSummary: {s['summary']}\nEligibility: {s['eligibility']}\nDocuments: {s['documents']}\nOfficial source: {s['url']}" for s,_ in matches)
    prompt = f"""You are BhashaSathi, a careful public-service information assistant. Answer in {lang}. Use only the supplied records. Never claim official eligibility. Explain that final decisions are made by the relevant authority. If information is missing, say so. Use simple language.
Citizen question: {question}
Retrieved information:
{context}"""
    try:
        client = genai.Client(api_key=key)
        return client.models.generate_content(model="gemini-2.0-flash", contents=prompt).text
    except Exception as e:
        st.warning(f"Gemini unavailable; using local results. Details: {e}")
        return None

def render_card(s):
    st.markdown(f"""<div class="card">
    <span class="pill">{html.escape(s['category'])}</span>
    <h3>{html.escape(s['name'])}</h3>
    <p>{html.escape(s['summary'])}</p>
    <p><b>Who may qualify:</b> {html.escape(s['eligibility'])}</p>
    <p><b>Common documents:</b> {html.escape(s['documents'])}</p>
    <p><small>Source: {html.escape(s['source_name'])}</small></p>
    <a href="{html.escape(s['url'],quote=True)}" target="_blank">Visit official website ↗</a>
    </div>""", unsafe_allow_html=True)

def speak(text, lang):
    try:
        f=io.BytesIO(); gTTS(text=text,lang=lang).write_to_fp(f); f.seek(0); return f
    except Exception: return None

st.markdown("""<div class="hero"><h1>🌐 BhashaSathi 2.0</h1>
<p><b>AI Public Service Navigator</b></p>
<p>Understand public schemes, explore potential eligibility and prepare your next steps — in your language.</p></div>""",unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ Settings")
    language_name=st.selectbox("Preferred language",list(LANGUAGES))
    language_code=LANGUAGES[language_name]
    st.caption("Hackathon prototype — not an official government portal.")

tab1,tab2,tab3=st.tabs(["🤖 Scheme assistant","✅ Eligibility pre-check","📄 Document checklist"])

with tab1:
    st.subheader("Ask in your own language")
    question=st.text_area("Describe what help you need",placeholder="Example: I am a farmer in Karnataka. What support schemes can I explore?",height=110)
    if st.button("Find relevant schemes",type="primary"):
        if not question.strip(): st.warning("Please enter a question.")
        else:
            q_en=translate(question,"en") if language_code!="en" else question
            matches=retrieve(q_en)
            answer=gemini_answer(question,matches,language_name)
            if not answer:
                if matches:
                    answer="I found these potentially relevant schemes:\n\n"+"\n\n".join(f"**{s['name']}** — {s['summary']} Eligibility: {s['eligibility']} Please verify current rules on the official website." for s,_ in matches)
                else: answer="I could not find a close match in this demo dataset. Try terms such as farmer, student, health, housing, pension or business."
                if language_code!="en": answer=translate(answer,language_code)
            st.session_state["answer"]=answer
            st.session_state["matches"]=matches
    if "answer" in st.session_state:
        st.markdown("### Your guidance")
        st.write(st.session_state["answer"])
        audio=speak(st.session_state["answer"],language_code)
        if audio: st.audio(audio,format="audio/mp3")
        st.markdown("### Retrieved scheme information")
        for s,_ in st.session_state.get("matches",[]): render_card(s)

with tab2:
    st.subheader("Preliminary eligibility discovery")
    st.info("This is not an official eligibility decision. It helps identify schemes worth checking.")
    occupation=st.selectbox("Your situation",["Farmer","Student","Small business owner","Need housing support","Senior citizen","Other"])
    state=st.text_input("State",placeholder="Karnataka")
    income=st.selectbox("Approximate annual family income",["Prefer not to say","Below ₹1 lakh","₹1–2.5 lakh","₹2.5–5 lakh","Above ₹5 lakh"])
    age=st.selectbox("Age group",["Under 18","18–30","31–59","60 or above"])
    if st.button("Find schemes to check"):
        matches=retrieve(f"{occupation} {state} {income} {age}",4)
        if matches:
            for s,_ in matches: render_card(s)
        else: st.warning("No close match in this starter dataset. Check relevant official state and central portals.")

with tab3:
    st.subheader("Personal document checklist")
    scheme_names=[s["name"] for s in SCHEMES]
    selected=st.selectbox("Choose a scheme",scheme_names)
    item=next(s for s in SCHEMES if s["name"]==selected)
    st.write(f"### {selected}")
    for doc in item["documents"].split(","):
        st.checkbox(doc.strip(),key=f"{selected}_{doc.strip()}")
    st.caption("Document requirements vary. Confirm the exact list on the official portal.")

st.divider()
st.caption("BhashaSathi 2.0 • Hackathon prototype • Verify all scheme information with official authorities.")
