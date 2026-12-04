import base64
import os

import requests
import streamlit as st

st.set_page_config(
    page_title="MedGuide AI",
    page_icon="🩺",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ---------------- Styling (sirf CSS, koi JS nahi) ----------------
st.markdown(
    """
    <style>
    .block-container {max-width: 820px; padding-top: 1.2rem;}
    [data-testid="stHeader"] {background: transparent;}

    .mg-header {
        background: #0f6674; color: #fff; padding: 1rem 1.3rem;
        border-radius: 14px 14px 0 0;
        display: flex; justify-content: space-between; align-items: center;
    }
    .mg-title {font-size: 1.6rem; font-weight: 700; line-height: 1.2; color: #fff;}
    .mg-sub {font-size: 0.85rem; opacity: 0.9; color: #fff;}
    .mg-badge {
        background: rgba(255,255,255,0.18); padding: 0.2rem 0.8rem;
        border-radius: 999px; font-size: 0.8rem; white-space: nowrap; color: #fff;
    }
    .mg-warn {
        background: #fdf1d6; color: #6b4e00; padding: 0.6rem 1.3rem;
        font-size: 0.85rem; border-radius: 0 0 14px 14px; margin-bottom: 1rem;
    }

    /* Chat bubbles: text color hamesha dark, taaki dark mode me bhi dikhe */
    [data-testid^="stChatMessageAvatar"] {display: none;}
    [data-testid="stChatMessage"] {
        background: #eceff1; border-radius: 16px; padding: 0.7rem 1rem;
        width: fit-content; max-width: 88%;
    }
    [data-testid="stChatMessage"] * {color: #1f2933 !important;}
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
        background: #d3eeea; margin-left: auto; flex-direction: row-reverse;
    }

    /* Primary buttons teal */
    button[kind="primary"],
    button[data-testid="stBaseButton-primary"] {
        background-color: #0f6674 !important;
        border-color: #0f6674 !important;
        color: #ffffff !important;
    }
    button[kind="primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover {
        background-color: #0b4f5a !important;
        border-color: #0b4f5a !important;
    }

    /* Message box */
    textarea {border-radius: 12px !important;}

    /* Sidebar */
    section[data-testid="stSidebar"] {background: #f3f6f8;}
    section[data-testid="stSidebar"] .stButton button {
        text-align: left; width: 100%; font-size: 0.85rem;
        white-space: normal; height: auto; padding: 0.45rem 0.6rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
import base64
import os
import uuid

import requests
import streamlit as st
# ---------------- Session state ----------------
defaults = {
    "conv_id": str(uuid.uuid4()),
    "messages": [],
    "uploader_key": 0,
    "tts_audio": None,
    "input_text": "",
    "pending": None,
    "voice_error": None,
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)
# ---------------- API helpers ----------------
def api_url():
    return st.session_state.get("api_url", os.getenv("API_URL", "http://127.0.0.1:8000")).rstrip("/")


def headers(extra=None):
    h = {}
    token = st.session_state.get("api_token", os.getenv("API_TOKEN", "")).strip()
    if token:
        h["Authorization"] = f"Bearer {token}"
    if extra:
        h.update(extra)
    return h


@st.cache_data(ttl=15, show_spinner=False)
def check_health(url):
    try:
        r = requests.get(f"{url}/api/health", timeout=3)
        return r.status_code == 200 and r.json().get("status") == "ok"
    except Exception:
        return False


def list_conversations():
    try:
        r = requests.get(f"{api_url()}/api/conversations", headers=headers(), timeout=15)
        r.raise_for_status()
        return r.json().get("conversations", [])
    except Exception:
        return []


def load_conversation(conv_id):
    r = requests.get(f"{api_url()}/api/conversations/{conv_id}", headers=headers(), timeout=15)
    r.raise_for_status()
    return r.json().get("messages", [])


def delete_conversation(conv_id):
    requests.delete(f"{api_url()}/api/conversations/{conv_id}", headers=headers(), timeout=15)

def send_chat(message, image_data=None):
    payload = {"message": message}
    if image_data:
        payload["image_data"] = image_data
    extra = {
        "Content-Type": "application/json",
        "X-Conversation-ID": st.session_state.conv_id,
    }
    r = requests.post(
        f"{api_url()}/api/chat", json=payload, headers=headers(extra), timeout=180
    )
    if r.status_code != 200:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(f"{r.status_code}: {detail}")
    return r.json()

def transcribe(audio_bytes):
    r = requests.post(
        f"{api_url()}/api/transcribe",
        files={"file": ("voice.wav", audio_bytes, "audio/wav")},
        headers=headers(),
        timeout=120,
    )
    r.raise_for_status()
    return r.json().get("text", "")


def speak(text):
    r = requests.post(
        f"{api_url()}/api/speak", json={"text": text}, headers=headers(), timeout=180
    )
    if r.status_code != 200:
        try:
            detail = r.json().get("detail", r.text)
        except Exception:
            detail = r.text
        raise RuntimeError(f"{r.status_code}: {detail}")
    return r.content, r.headers.get("content-type", "audio/wav")


# ---------------- Callbacks ----------------
def new_chat():
    st.session_state.conv_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.tts_audio = None
    st.session_state.input_text = ""

def on_send():
    text = st.session_state.input_text.strip()
    if text:
        st.session_state.pending = text
        st.session_state.input_text = ""


def on_voice():
    audio = st.session_state.get("voice_audio")
    if not audio:
        return
    try:
        text = transcribe(audio.getvalue())
        st.session_state.input_text = (st.session_state.input_text + " " + text).strip()
    except Exception as e:
        st.session_state.voice_error = f"Voice transcription failed: {e}"


def on_read():
    answers = [m for m in st.session_state.messages if m["role"] == "assistant"]
    if not answers:
        return
    try:
        st.session_state.tts_audio = speak(answers[-1]["content"])
    except Exception as e:
        st.session_state.voice_error = f"Read answer failed: {e}"

# ---------------- Render helpers ----------------
def render_sources(sources):
    if not sources:
        return
    parts = []
    for s in sources:
        if s.get("type") == "pdf":
            parts.append(f"PDF p.{s.get('page')}")
        else:
            parts.append(f"[{s.get('title') or s.get('url')}]({s.get('url')})")
    st.caption("Sources: " + " | ".join(parts))


def render_message(msg):
    role = msg["role"]
    with st.chat_message(role):
        if msg.get("has_image"):
            st.caption("🖼 Image attached")
        st.markdown(msg["content"])
        if role == "assistant":
            render_sources(msg.get("sources"))


# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("## 🩺 MedGuide AI")
    if st.button("➕ New chat",  width="stretch", type="primary"):
        new_chat()
        st.rerun()

    st.markdown("### 💬 Chat history")
    convs = list_conversations()
    if not convs:
        st.caption("Abhi koi purani chat nahi hai.")
    for c in convs:
        col1, col2 = st.columns([5, 1])
        label = ("👉 " if c["id"] == st.session_state.conv_id else "") + c["title"]
        if col1.button(label, key=f"open_{c['id']}"):
            try:
                st.session_state.messages = load_conversation(c["id"])
                st.session_state.conv_id = c["id"]
                st.session_state.tts_audio = None
            except Exception as e:
                st.error(f"Load failed: {e}")
            st.rerun()
        if col2.button("🗑", key=f"del_{c['id']}", help="Delete chat"):
            delete_conversation(c["id"])
            if c["id"] == st.session_state.conv_id:
                new_chat()
            st.rerun()

# ---------------- Header ----------------
connected = check_health(api_url())
badge = "● Connected" if connected else "● Offline"
st.markdown(
    f"""
    <div class="mg-header">
        <div>
            <div class="mg-title">🩺 MedGuide AI</div>
            <div class="mg-sub">Medical education • Knowledge base + web research</div>
        </div>
        <div class="mg-badge">{badge}</div>
    </div>
    <div class="mg-warn">
        Educational guidance only. Not a diagnosis. For severe symptoms,
        contact emergency services.
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------- Chat area ----------------
chat_area = st.container()
with chat_area:
    if not st.session_state.messages:
        with st.chat_message("assistant"):
            st.markdown(
                "Welcome to the Medical AI Assistant! "
            )
    for msg in st.session_state.messages:
        render_message(msg)
        if st.session_state.tts_audio:
            audio_bytes, audio_mime = st.session_state.tts_audio
            st.audio(audio_bytes, format=audio_mime)

# ---------------- Input area ----------------
if st.session_state.voice_error:
    st.error(st.session_state.voice_error)
    st.session_state.voice_error = None

st.text_area(
    "Message",
    key="input_text",
    placeholder="Describe your symptoms or ask a question...",
    height=100,
    label_visibility="collapsed",
)

c_img, c_voice, c_read, c_send = st.columns([1, 1, 1.4, 1])

with c_img:
    with st.popover("🖼 Image",  width="stretch"):
        uploaded = st.file_uploader(
            "Medical image upload karo",
            type=["png", "jpg", "jpeg", "webp"],
            key=f"uploader_{st.session_state.uploader_key}",
        )
        if uploaded:
            st.image(uploaded,  width="stretch")

with c_voice:
    with st.popover("🎤 Voice",  width="stretch"):
        st.audio_input("Bolkar poocho", key="voice_audio", on_change=on_voice)

with c_read:
    st.button("🔊 Read answer", on_click=on_read,  width="stretch")

with c_send:
    st.button("Send ➜", on_click=on_send, type="primary",  width="stretch")

if uploaded:
    st.caption(f"🖼 Image attached: {uploaded.name}")

# ---------------- Process new message ----------------
if st.session_state.pending:
    prompt = st.session_state.pending
    st.session_state.pending = None
    st.session_state.tts_audio = None

    image_data = None
    if uploaded:
        b64 = base64.b64encode(uploaded.getvalue()).decode()
        image_data = f"data:{uploaded.type};base64,{b64}"

    user_msg = {
        "role": "user",
        "content": prompt,
        "has_image": bool(image_data),
        "sources": [],
    }
    st.session_state.messages.append(user_msg)

    with chat_area:
        render_message(user_msg)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Thinking..."):
                    data = send_chat(prompt, image_data)
                st.session_state.conv_id = data["conversation_id"]
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": data["answer"],
                        "sources": data.get("sources", []),
                        "has_image": False,
                    }
                )
                st.session_state.uploader_key += 1  # image reset
                st.rerun()
            except Exception as e:
                st.session_state.messages.pop()  # failed user msg hata do
                st.error(f"Error: {e}")