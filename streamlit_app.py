
# import streamlit as st
# import requests
# import base64
# import os

# from dotenv import load_dotenv

# load_dotenv()

# # -----------------------------
# # Configuration
# # -----------------------------

# API_URL = os.getenv(
#     "API_BASE_URL",
#     "http://127.0.0.1:8000"
# )

# API_TOKEN = os.getenv("API_TOKEN", "")

# st.set_page_config(
#     page_title="Medical AI Assistant",
#     page_icon="🩺",
#     layout="wide"
# )

# # -----------------------------
# # Session State
# # -----------------------------

# if "messages" not in st.session_state:
#     st.session_state.messages = []

# if "conversation_id" not in st.session_state:
#     st.session_state.conversation_id = None

# if "question" not in st.session_state:
#     st.session_state.question = ""

# if "last_answer" not in st.session_state:
#     st.session_state.last_answer = ""


# # -----------------------------
# # API Headers
# # -----------------------------

# def get_headers():

#     headers = {}

#     if API_TOKEN:
#         headers["Authorization"] = f"Bearer {API_TOKEN}"

#     if st.session_state.conversation_id:
#         headers["X-Conversation-ID"] = (
#             st.session_state.conversation_id
#         )

#     return headers


# # -----------------------------
# # Page UI
# # -----------------------------

# st.title("🩺 Medical AI Assistant")

# st.caption(
#     "AI-powered medical education assistant "
#     "using RAG, Groq, Pinecone and Tavily."
# )

# st.warning(
#     "This application provides educational information, "
#     "not a medical diagnosis or substitute for professional care."
# )

# # -----------------------------
# # Sidebar
# # -----------------------------

# with st.sidebar:

#     st.title("⚙️ Settings")

#     st.write("**Backend:** FastAPI")
#     st.write("**LLM:** Groq")
#     st.write("**Vector Database:** Pinecone")
#     st.write("**Web Search:** Tavily")
#     st.write("**Memory:** SQLite + LangGraph")

#     st.divider()

#     if st.button("🗑️ New Conversation"):

#         st.session_state.messages = []
#         st.session_state.conversation_id = None
#         st.session_state.last_answer = ""
#         st.session_state.question = ""

#         st.rerun()

#     st.caption(
#         "Medical AI Assistant | Educational Use Only"
#     )


# # -----------------------------
# # Display Chat History
# # -----------------------------

# for msg in st.session_state.messages:

#     if msg["role"] == "user":
#         with st.chat_message("user"):

#             if msg.get("image"):
#                 st.image(msg["image"], width=350)

#             st.markdown(msg["content"])

#     elif msg["role"] == "assistant":
#         with st.chat_message("assistant"):
#             st.markdown(msg["content"])

#             if msg.get("sources"):
#                 with st.expander("📚 View Sources"):
#                     for source in msg["sources"]:
#                         if source["type"] == "pdf":
#                             st.write(
#                                 f"PDF Page: {source['page']} "
#                                 f"| Score: {source['score']}"
#                             )
#                         elif source["type"] == "web":
#                             st.markdown(
#                                 f"[{source['title']}]({source['url']})"
#                             )

#             if msg.get("tools"):
#                 st.caption(
#                     "Tools used: " + ", ".join(msg["tools"])
#                 )


#         # if message["role"] == "assistant":

#         #     if message.get("sources"):

#         #         with st.expander("📚 View Sources"):

#         #             for source in message["sources"]:

#         #                 if source["type"] == "pdf":

#         #                     st.write(
#         #                         f"PDF Page: {source['page']} "
#         #                         f"| Score: {source['score']}"
#         #                     )

#         #                 elif source["type"] == "web":

#         #                     st.markdown(
#         #                         f"[{source['title']}]"
#         #                         f"({source['url']})"
#         #                     )

#         #     if message.get("tools"):

#         #         st.caption(
#         #             "Tools used: "
#         #             + ", ".join(message["tools"])
#         #         )


# # -----------------------------
# # Voice Input - Speech to Text
# # -----------------------------

# st.subheader("🎤 Voice Input")

# audio_input = st.audio_input(
#     "Record your question"
# )

# if st.button(
#     "Convert Voice to Text",
#     disabled=audio_input is None
# ):

#     try:

#         files = {
#             "file": (
#                 audio_input.name or "voice.wav",
#                 audio_input.getvalue(),
#                 audio_input.type or "audio/wav"
#             )
#         }

#         response = requests.post(
#             f"{API_URL}/api/transcribe",
#             files=files,
#             headers=get_headers(),
#             timeout=120
#         )

#         response.raise_for_status()

#         transcribed_text = response.json()["text"]

#         st.session_state.question = transcribed_text

#         st.success("Voice converted successfully!")

#         st.rerun()

#     except requests.RequestException as e:

#         st.error(f"Transcription failed: {e}")


# # -----------------------------
# # Image Upload
# # -----------------------------

# st.subheader("🖼️ Upload Medical Image")

# uploaded_image = st.file_uploader(
#     "Upload an image (JPG, PNG, WEBP)",
#     type=["jpg", "jpeg", "png", "webp"]
# )

# image_data = None

# if uploaded_image:

#     image_bytes = uploaded_image.getvalue()

#     if len(image_bytes) > 5_000_000:

#         st.error("Image must be under 5 MB.")

#     else:

#         st.image(
#             image_bytes,
#             caption="Uploaded Image",
#             width=300
#         )

#         mime = uploaded_image.type

#         encoded = base64.b64encode(
#             image_bytes
#         ).decode("utf-8")

#         image_data = f"data:{mime};base64,{encoded}"


# # -----------------------------
# # User Question
# # -----------------------------

# st.subheader("💬 Ask Your Question")

# question = st.text_area(
#     "Enter your medical question:",
#     key="question",
#     placeholder="Ask something about medical conditions, symptoms, or health education...",
#     height=100
# )


# # -----------------------------
# # Send Question to FastAPI
# # -----------------------------

# if st.button("🚀 Send Message", type="primary"):

#     if not question.strip():

#         st.warning("Please enter a question.")

#     elif uploaded_image and image_data is None:

#         st.warning("Please upload a valid image under 5 MB.")

#     else:

#         user_message = {
#             "role": "user",
#             "content": question
#         }

#         history = [
#     {
#         "role": msg["role"],
#         "content": msg["content"]
#     }
#     for msg in st.session_state.messages[-10:]
# ]

#         payload = {
#             "message": question,
#             "history": history,
#             "image_data": image_data
#         }

#         try:

#             with st.spinner("AI is analyzing your question..."):

#                 response = requests.post(
#                     "http://127.0.0.1:8000/api/chat",
#                     json=payload,
#                     timeout=120
#                 )

#             if response.status_code == 200:

#                 result = response.json()

#                 # Display AI Answer
#                 answer = result.get("answer", "")

#                 st.subheader("🤖 AI Response")

#                 if answer:
#                     answer = answer.replace("<br>", " • ")
#                     st.markdown(answer)
#                 else:
#                     st.warning("No answer received from AI.")

#                 # Display Sources
#                 sources = result.get("sources", [])

#                 if sources:
#                     with st.expander("📚 View Sources"):
#                         st.json(sources)

#                 # Save Conversation ID
#                 st.session_state["conversation_id"] = result.get(
#                     "conversation_id"
#                 )

#             else:
#                 st.error(f"API Error: {response.status_code}")
#                 st.code(response.text)

#                 response.raise_for_status()

#                 result = response.json()

#             # Save conversation ID

#             st.session_state.conversation_id = (
#                 result["conversation_id"]
#             )

#             # Save user message

#             st.session_state.messages.append(
#                 user_message
#             )

#             # Save AI response

#             assistant_message = {
#                 "role": "assistant",
#                 "content": result["answer"],
#                 "sources": result.get("sources", []),
#                 "tools": result.get("tools", [])
#             }

#             st.session_state.messages.append(
#                 assistant_message
#             )

#             st.session_state.last_answer = result["answer"]

#             st.rerun()

#         except requests.RequestException as e:

#             st.error(f"Backend error: {e}")

#             if getattr(e, "response", None) is not None:
#                 st.error(e.response.text)


# # -----------------------------
# # Text to Speech
# # -----------------------------

# if st.session_state.last_answer:

#     st.divider()

#     st.subheader("🔊 Listen to AI Response")

#     if st.button("Generate Speech"):

#         try:

#             with st.spinner("Generating audio..."):

#                 response = requests.post(
#                     f"{API_URL}/api/speak",
#                     json={
#                         "text": st.session_state.last_answer
#                     },
#                     headers=get_headers(),
#                     timeout=120
#                 )

#                 response.raise_for_status()

#                 st.session_state.audio_bytes = (
#                     response.content
#                 )

#             st.audio(
#                 st.session_state.audio_bytes,
#                 format="audio/wav"
#             )

#         except requests.RequestException as e:

#             st.error(f"Speech generation failed: {e}")





import streamlit as st
import requests
import base64
import os

from dotenv import load_dotenv

load_dotenv()

# =====================================
# CONFIGURATION
# =====================================

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
)

DEFAULT_TOKEN = os.getenv("API_TOKEN", "")

st.set_page_config(
    page_title="Medical AI Assistant",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================
# SESSION STATE
# =====================================

defaults = {
    "messages": [],
    "conversation_id": None,
    "last_answer": "",
    "draft_question": "",
    "audio_bytes": None,
    "api_token": DEFAULT_TOKEN
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================
# CUSTOM CSS
# =====================================

st.markdown("""
<style>

/* Main application */

.stApp {
    background: #f4f8fa !important;
    color: #263746 !important;
}

.block-container {
    max-width: 1050px;
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

/* Hide unnecessary top header */

header[data-testid="stHeader"] {
    background: transparent;
}

/* Main title */

.main-header {
    background: #087b83;
    padding: 25px;
    border-radius: 12px 12px 0 0;
    color: white;
}

.main-header h2 {
    color: white !important;
    font-size: 26px;
    margin: 0;
}

.main-header p {
    color: #e3f6f6 !important;
    font-size: 14px;
    margin-top: 7px;
}

/* Disclaimer */

.disclaimer {
    background: #fff4d6;
    color: #785b18;
    padding: 14px 20px;
    border-radius: 0 0 10px 10px;
    margin-bottom: 25px;
    font-size: 13px;
}

/* All text */

.stApp p,
.stApp label,
.stApp h1,
.stApp h2,
.stApp h3,
.stApp span {
    color: #263746;
}

/* Chat messages */

div[data-testid="stChatMessage"] {
    background: #ffffff;
    border: 1px solid #e5edf0;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
}

/* Text area */

.stTextArea textarea {
    background: #ffffff !important;
    color: #263746 !important;
    border: 1px solid #cbd9df !important;
    border-radius: 12px !important;
    font-size: 15px !important;
}

.stTextArea textarea::placeholder {
    color: #84939c !important;
}

/* File uploader */

div[data-testid="stFileUploader"] {
    background: #ffffff !important;
    border: 1px dashed #a9c5ca !important;
    border-radius: 12px;
    padding: 10px;
}

div[data-testid="stFileUploader"] section {
    background: #ffffff !important;
}

/* Audio input */

div[data-testid="stAudioInput"] {
    background: #ffffff !important;
    border: 1px solid #d9e4e8 !important;
    border-radius: 12px;
    padding: 10px;
}

div[data-testid="stAudioInput"] button {
    color: #087b83 !important;
}

/* Buttons */

.stButton button {
    background: #ffffff;
    color: #087b83 !important;
    border: 1px solid #087b83 !important;
    border-radius: 9px;
    min-height: 40px;
    font-weight: 600;
}

.stButton button:hover {
    background: #e5f4f3 !important;
    color: #05656c !important;
}

/* Primary button */

.stButton button[kind="primary"] {
    background: #087b83 !important;
    color: white !important;
    border: none !important;
}

.stButton button[kind="primary"]:hover {
    background: #05656c !important;
}

/* Sidebar */

section[data-testid="stSidebar"] {
    background: #eaf2f5 !important;
}

section[data-testid="stSidebar"] p {
    color: #263746 !important;
}

/* Expanders */

div[data-testid="stExpander"] {
    background: white;
    border-radius: 10px;
    border: 1px solid #dce7eb;
}

/* Footer */

.footer {
    text-align: center;
    color: #82919a;
    font-size: 12px;
    padding: 20px;
}

</style>
""", unsafe_allow_html=True)


# =====================================
# API HEADERS
# =====================================

def get_headers():

    headers = {}

    if st.session_state.api_token:
        headers["Authorization"] = (
            f"Bearer {st.session_state.api_token}"
        )

    if st.session_state.conversation_id:
        headers["X-Conversation-ID"] = (
            st.session_state.conversation_id
        )

    return headers


# =====================================
# HEADER
# =====================================

st.markdown("""
<div class="main-header">
    <h2>🩺 Medical AI Assistant</h2>
    <p>Medical education • Knowledge base + web research</p>
</div>

<div class="disclaimer">
    ⚠️ Educational guidance only. Not a diagnosis.
    For severe symptoms, contact emergency services.
</div>
""", unsafe_allow_html=True)


# =====================================
# SIDEBAR
# =====================================

with st.sidebar:

    st.title("⚙️ Settings")

    st.write("**Backend:** FastAPI")
    st.write("**LLM:** Groq")
    st.write("**Vector Database:** Pinecone")
    st.write("**Web Search:** Tavily")
    st.write("**Memory:** SQLite + LangGraph")

    st.divider()

    # st.session_state.api_token = st.text_input(
    #     "API Access Token (optional)",
    #     value=st.session_state.api_token,
    #     type="password"
    # )

    if st.button(
        "🗑️ New Conversation",
        use_container_width=True
    ):

        st.session_state.messages = []
        st.session_state.conversation_id = None
        st.session_state.last_answer = ""
        st.session_state.draft_question = ""
        st.session_state.audio_bytes = None

        st.rerun()

    st.divider()

    st.caption(
        "Medical AI Assistant | Educational Use Only"
    )


# =====================================
# CHAT HISTORY
# =====================================

if not st.session_state.messages:

    with st.chat_message("assistant", avatar="🩺"):

        st.markdown(
            "Hello! Welcome to Medical AI Assistant. "
            "Ask a medical question, upload an image, "
            "or use voice input. I'll provide educational "
            "information with available sources."
        )


for msg in st.session_state.messages:

    if msg["role"] == "user":

        with st.chat_message("user", avatar="👤"):

            # Show image above the question

            if msg.get("image"):

                st.image(
                    msg["image"],
                    width=350
                )

            st.markdown(msg["content"])

    elif msg["role"] == "assistant":

        with st.chat_message("assistant", avatar="🩺"):

            st.markdown(msg["content"])

            # Sources

            if msg.get("sources"):

                with st.expander("📚 View Sources"):

                    for source in msg["sources"]:

                        if source.get("type") == "pdf":

                            st.write(
                                f"PDF Page: {source.get('page')} "
                                f"| Score: {source.get('score')}"
                            )

                        elif source.get("type") == "web":

                            st.markdown(
                                f"[{source.get('title', 'Source')}]"
                                f"({source.get('url', '')})"
                            )

            # Tools

            if msg.get("tools"):

                st.caption(
                    "Tools used: " +
                    ", ".join(msg["tools"])
                )


# =====================================
# QUESTION INPUT
# =====================================

st.divider()

st.subheader("💬 Ask Your Medical Question")

question = st.text_area(
    "Describe your symptoms or ask a question:",
    value=st.session_state.draft_question,
    height=100,
    placeholder="Type your medical question here..."
)


# =====================================
# IMAGE AND VOICE INPUT
# =====================================

col1, col2 = st.columns(2)

with col1:

    st.markdown("**🖼️ Upload Medical Image**")

    uploaded_image = st.file_uploader(
        "Upload JPG, PNG or WEBP",
        type=["jpg", "jpeg", "png", "webp"],
        key="medical_image"
    )

with col2:

    st.markdown("**🎤 Voice Input**")

    audio_input = st.audio_input(
        "Record your question",
        key="voice_input"
    )


# =====================================
# IMAGE PROCESSING
# =====================================

image_bytes = None
image_data = None

if uploaded_image:

    image_bytes = uploaded_image.getvalue()

    if len(image_bytes) > 5_000_000:

        st.error("Image must be under 5 MB.")

        image_bytes = None

    else:

        mime = uploaded_image.type

        encoded = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        image_data = (
            f"data:{mime};base64,{encoded}"
        )

        st.image(
            image_bytes,
            caption="Selected Medical Image",
            width=300
        )


# =====================================
# VOICE TRANSCRIPTION
# =====================================

if st.button(
    "🎙️ Convert Voice to Text",
    disabled=audio_input is None
):

    try:

        files = {
            "file": (
                audio_input.name or "voice.wav",
                audio_input.getvalue(),
                audio_input.type or "audio/wav"
            )
        }

        with st.spinner("Converting voice to text..."):

            response = requests.post(
                f"{API_URL}/api/transcribe",
                files=files,
                headers=get_headers(),
                timeout=120
            )

            response.raise_for_status()

            transcribed_text = response.json()["text"]

        st.session_state.draft_question = transcribed_text

        st.success("Voice converted successfully!")

        st.rerun()

    except requests.RequestException as e:

        st.error(f"Transcription failed: {e}")

        if e.response is not None:
            st.code(e.response.text)


# =====================================
# SEND MESSAGE
# =====================================

if st.button(
    "➤ Send Message",
    type="primary",
    use_container_width=True
):

    if not question.strip():

        st.warning("Please enter your question.")

    elif uploaded_image and image_data is None:

        st.warning("Please upload a valid image under 5 MB.")

    else:

        user_message = {
            "role": "user",
            "content": question,
            "image": image_bytes
        }

        history = [
            {
                "role": msg["role"],
                "content": msg["content"]
            }
            for msg in st.session_state.messages[-10:]
        ]

        payload = {
            "message": question,
            "history": history,
            "image_data": image_data
        }

        try:

            with st.spinner(
                "🩺 AI is analyzing your question..."
            ):

                response = requests.post(
                    f"{API_URL}/api/chat",
                    json=payload,
                    headers=get_headers(),
                    timeout=120
                )

                response.raise_for_status()

                result = response.json()

            answer = result.get("answer", "")

            if not answer:

                st.error("No answer received from AI.")

            else:

                # Save user message

                st.session_state.messages.append(
                    user_message
                )

                # Save assistant message

                st.session_state.messages.append({

                    "role": "assistant",

                    "content": answer,

                    "sources": result.get("sources", []),

                    "tools": result.get("tools", [])

                })

                st.session_state.conversation_id = (
                    result.get("conversation_id")
                )

                st.session_state.last_answer = answer

                st.session_state.draft_question = ""

                st.session_state.audio_bytes = None

                st.rerun()

        except requests.RequestException as e:

            st.error(f"Backend error: {e}")

            if e.response is not None:
                st.code(e.response.text)


# =====================================
# TEXT TO SPEECH
# =====================================

if st.session_state.last_answer:

    st.divider()

    st.subheader("🔊 Listen to AI Response")

    if st.button("🔊 Generate Speech"):

        try:

            with st.spinner("Generating speech..."):

                response = requests.post(
                    f"{API_URL}/api/speak",

                    json={
                        "text": st.session_state.last_answer
                    },

                    headers=get_headers(),

                    timeout=120
                )

                response.raise_for_status()

                st.session_state.audio_bytes = (
                    response.content
                )

            st.success("Speech generated successfully!")

        except requests.RequestException as e:

            st.error(f"Speech generation failed: {e}")

            if e.response is not None:
                st.code(e.response.text)

    if st.session_state.audio_bytes:

        st.audio(
            st.session_state.audio_bytes,
            format="audio/wav"
        )


# =====================================
# FOOTER
# =====================================

st.markdown("""
<div class="footer">
    Medical AI Assistant | Powered by FastAPI,
    Groq, Pinecone, Tavily and LangGraph
</div>
""", unsafe_allow_html=True)
