import base64
from datetime import datetime
from io import BytesIO
import json
import re
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from groq import Groq
from ddgs import DDGS

st.set_page_config(page_title="Origin AI", page_icon="✨", layout="centered")
st.title("✨ Origin AI")
st.caption("Two-Way Voice, Vision, Math, School Subjects, Recipes & Live Search — in English & Hindi!")

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

@st.cache_data(ttl=3600)
def get_groq_models():
    try:
        all_models = [m.id for m in client.models.list().data]
        chat_models = [m for m in all_models if not any(b in m.lower() for b in ["whisper", "guard", "tts", "embed", "orpheus", "allam"])]
        if chat_models:
            chat_models.sort(key=lambda x: (0 if "gpt-oss-120b" in x else 1 if "qwen3.8" in x else 2 if "llama-4" in x else 3, x))
            return chat_models
    except Exception:
        pass
    return ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"]

available_models = get_groq_models()

def pick_vision_model(models_list):
    for m in models_list:
        if any(v in m.lower() for v in ["qwen3.8", "qwen3-vl", "llama-4", "muse-spark", "vision"]):
            return m
    return "qwen/qwen3.8-27b"

def encode_image_base64(img: Image.Image) -> str:
    img_copy = img.convert("RGB")
    img_copy.thumbnail((1280, 1280))
    buf = BytesIO()
    img_copy.save(buf, format="JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def transcribe_voice(audio_bytes: bytes) -> str:
    try:
        res = client.audio.transcriptions.create(
            file=("voice_input.wav", audio_bytes),
            model="whisper-large-v3",
            prompt="Origin AI, Minecraft, Bedrock, Java, Tulsidas, Surdas, Avengers Doomsday, Hindi, Hinglish, math, science.",
            response_format="text"
        )
        return str(res).strip()
    except Exception as e:
        st.error(f"Mic transcription error: {e}")
        return ""

def search_web(query: str) -> str:
    try:
        results = DDGS().text(query, max_results=3)
        return "\n".join([f"- {r.get('title', '')}: {r.get('body', '')}" for r in results]) if results else ""
    except Exception:
        return ""

def speak_instantly(text: str, voice_style: str = "Female (Lively)", speed: float = 1.35):
    clean = re.sub(r'\s+', ' ', re.sub(r'[*#`_~>•\-]', ' ', re.sub(r'\|', ', ', re.sub(r'\[[^\]]*\]', '', re.sub(r'\([^)]*\)', '', re.sub(r'<[^>]+>', ' ', text)))))).strip()
    if not clean:
        return
    has_hindi = bool(re.search(r'[\u0900-\u097F]', clean))
    lang = "hi-IN" if has_hindi else "en-IN"
    prefer_male = "Male" in voice_style
    safe_text = json.dumps(clean)
    components.html(f"""
    <div style="display:flex; align-items:center; gap:8px; font-family:sans-serif; font-size:14px;">
        <button onclick="startSpeech()" style="padding:5px 12px; border-radius:20px; border:1px solid #ccc; background:#f0f2f6; cursor:pointer;">🔊 Replay</button>
        <button onclick="window.speechSynthesis.cancel(); document.getElementById('status').innerText='Stopped';" style="padding:5px 12px; border-radius:20px; border:1px solid #ccc; background:#f0f2f6; cursor:pointer;">⏹️ Stop</button>
        <span id="status" style="color:#666;">Speaking ({speed}x)...</span>
    </div>
    <script>
        function startSpeech() {{
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance({safe_text});
            utter.lang = "{lang}";
            utter.rate = {speed};
            const voices = window.speechSynthesis.getVoices();
            const langVoices = voices.filter(v => v.lang.includes("{lang}") || v.lang.includes("{lang[:2]}"));
            if (langVoices.length > 0) {{
                const picked = langVoices.find(v => {str(prefer_male).lower()} ? /male|prabhat|madhur|ravi/i.test(v.name) : /female|neerja|swara|heera/i.test(v.name));
                utter.voice = picked || langVoices[0];
            }}
            utter.onstart = () => {{ document.getElementById("status").innerText = "Speaking ({speed}x)..."; }};
            utter.onend = () => {{ document.getElementById("status").innerText = "Done"; }};
            window.speechSynthesis.speak(utter);
        }}
        if (window.speechSynthesis.getVoices().length === 0) {{ window.speechSynthesis.onvoiceschanged = startSpeech; }} else {{ startSpeech(); }}
    </script>
    """, height=45)
st.session_state.setdefault("messages", [])
st.session_state.setdefault("api_history", [])
st.session_state.setdefault("last_audio_id", None)
st.session_state.setdefault("saved_chats", {})

MODES = ["All-in-One Helper", "Step-by-Step Math Solver", "School Subjects Tutor", "Cooking & Recipes Chef", "Daily Life & Ideas"]

with st.sidebar:
    st.header("✨ Origin AI Modes")
    mode = st.radio("Choose what Origin AI should focus on:", MODES)
    use_web = st.toggle("🌐 Live Internet Search (2026 Info)", value=True)
    voice_reply = st.toggle("🔊 Instant Voice Output", value=True)
    voice_style = st.selectbox("🎙️ Voice Style:", ["Female (Lively)", "Male (Clear)"]) if voice_reply else "Female (Lively)"
    voice_speed = st.slider("⚡ Reading Speed:", min_value=1.0, max_value=2.0, value=1.35, step=0.05) if voice_reply else 1.35
    selected_model = st.selectbox("⚡ AI Brain Model:", available_models, index=0)

    st.divider()
    st.header("📸 Upload a Photo")
    uploaded_file = st.file_uploader("Upload a person, worksheet, math problem, or food:", type=["png", "jpg", "jpeg", "webp"])
    uploaded_image = Image.open(uploaded_file) if uploaded_file is not None else None
    if uploaded_image is not None:
        st.image(uploaded_image, caption="Vision AI ready!", use_container_width=True)

    st.divider()
    st.header("💾 Saved Chats")
    if st.button("➕ New Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.api_history = []
        st.rerun()

    if st.session_state.messages:
        default_title = st.session_state.messages[0]["content"].replace("🎙️ ", "").replace("📸 *[Photo attached]*\n\n", "")[:28]
        chat_title = st.text_input("Chat name:", value=default_title, label_visibility="collapsed")
        if st.button("📌 Bookmark in Session", use_container_width=True):
            title = chat_title.strip() or f"Chat {len(st.session_state.saved_chats) + 1}"
            st.session_state.saved_chats[title] = {"mode": mode, "messages": list(st.session_state.messages), "api_history": list(st.session_state.api_history)}
            st.success(f"Saved '{title}'!")

        export_payload = json.dumps({"mode": mode, "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "messages": st.session_state.messages, "api_history": st.session_state.api_history}, ensure_ascii=False, indent=2)
        st.download_button("⬇️ Download Chat (.json)", data=export_payload, file_name=f"origin_ai_{datetime.now().strftime('%Y%m%d_%H%M')}.json", mime="application/json", use_container_width=True)

    if st.session_state.saved_chats:
        st.caption("Bookmarked Chats:")
        for title in list(st.session_state.saved_chats.keys()):
            c1, c2 = st.columns([4, 1])
            if c1.button(f"💬 {title}", key=f"load_{title}", use_container_width=True):
                st.session_state.messages = list(st.session_state.saved_chats[title]["messages"])
                st.session_state.api_history = list(st.session_state.saved_chats[title]["api_history"])
                st.rerun()
            if c2.button("🗑️", key=f"del_{title}"):
                del st.session_state.saved_chats[title]
                st.rerun()

    restored_file = st.file_uploader("📂 Restore Downloaded Chat (.json):", type=["json"], key="restore_chat")
    if restored_file is not None:
        try:
            loaded = json.loads(restored_file.getvalue().decode("utf-8"))
            if "messages" in loaded and st.button("✅ Open Restored Chat", use_container_width=True):
                st.session_state.messages = loaded["messages"]
                st.session_state.api_history = loaded.get("api_history", [])
                st.rerun()
        except Exception:
            st.error("Invalid chat file.")

LANGUAGE_RULE = "LANGUAGE RULE: You are fluent in English, Hindi (Devanagari), and Hinglish. Match the user's language and style. Be direct, fast, and helpful. Never use HTML tags like <br> or phonetic pronunciation guides."

INSTRUCTIONS = {
    "All-in-One Helper": LANGUAGE_RULE + "\nYou are Origin AI, a smart, friendly, all-in-one AI assistant. Identify people, objects, and text in images accurately.",
    "Step-by-Step Math Solver": LANGUAGE_RULE + "\nYou are Origin AI in Math Solver mode. Read every math problem from text or images carefully, solve step-by-step, show every formula, and bold the final answer.",
    "School Subjects Tutor": LANGUAGE_RULE + "\nYou are Origin AI in School Tutor mode. Answer worksheet questions and explain Science, SST, English, Hindi, and Coding clearly with bullets.",
    "Cooking & Recipes Chef": LANGUAGE_RULE + "\nYou are Origin AI in Chef mode. Include prep/cook time, exact ingredients, numbered steps, and quick tips.",
    "Daily Life & Ideas": LANGUAGE_RULE + "\nYou are Origin AI in Daily Life mode. Give practical advice, checklists, schedules, and creative ideas."
}

if st.session_state.get("current_mode") != mode:
    st.session_state.current_mode = mode
    st.session_state.messages = []
    st.session_state.api_history = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

voice_data = st.audio_input("🎙️ Speak to Origin AI (English or Hindi)")
text_prompt = st.chat_input("Or type your question here...")

prompt = None
from_voice = False

if voice_data is not None:
    audio_bytes = voice_data.getvalue()
    audio_id = hash(audio_bytes)
    if audio_id != st.session_state.last_audio_id:
        st.session_state.last_audio_id = audio_id
        with st.spinner("🎧 Listening..."):
            spoken_text = transcribe_voice(audio_bytes)
        if spoken_text:
            prompt = spoken_text
            from_voice = True

if text_prompt:
    prompt = text_prompt
    from_voice = False

if prompt:
    prefix = "🎙️ " if from_voice else ""
    display_text = f"📸 *[Photo attached]*\n\n{prefix}{prompt}" if uploaded_image is not None else f"{prefix}{prompt}"
    st.session_state.messages.append({"role": "user", "content": display_text})
    with st.chat_message("user"):
        if uploaded_image is not None:
            st.image(uploaded_image, width=250)
        st.markdown(f"{prefix}{prompt}")

    with st.chat_message("assistant"):
        if uploaded_image is not None:
            active_model = pick_vision_model(available_models)
            b64_img = encode_image_base64(uploaded_image)
            user_msg = {"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]}
            payload = [{"role": "system", "content": INSTRUCTIONS[mode]}, user_msg]
        else:
            active_model = selected_model
            extra = ""
            if use_web and mode != "Step-by-Step Math Solver":
                web = search_web(prompt)
                if web:
                    extra = f"\n\n[Live Web Search Results]:\n{web}\nUse these latest facts accurately:"
            payload = [{"role": "system", "content": INSTRUCTIONS[mode]}] + st.session_state.api_history[-6:] + [{"role": "user", "content": prompt + extra}]

        def stream_response():
            stream = client.chat.completions.create(model=active_model, messages=payload, temperature=0.6, max_tokens=1500, stream=True)
            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

        reply = st.write_stream(stream_response())

    st.session_state.api_history.append({"role": "user", "content": prompt})
    st.session_state.api_history.append({"role": "assistant", "content": reply})
    st.session_state.messages.append({"role": "assistant", "content": reply})
    if voice_reply and reply:
        speak_instantly(reply, voice_style, voice_speed)
