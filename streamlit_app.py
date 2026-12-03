
import streamlit as st
import requests
import base64
import os

from dotenv import load_dotenv

load_dotenv()

# -----------------------------
# Configuration
# -----------------------------

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
)

API_TOKEN = os.getenv("API_TOKEN", "")

st.set_page_config(
    page_title="Medical AI Assistant",
    page_icon="🩺",
    layout="wide"
)

# -----------------------------
# Session State
# -----------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "question" not in st.session_state:
    st.session_state.question = ""

if "last_answer" not in st.session_state:
    st.session_state.last_answer = ""


# -----------------------------
# API Headers
# -----------------------------

def get_headers():

    headers = {}

    if API_TOKEN:
        headers["Authorization"] = f"Bearer {API_TOKEN}"

    if st.session_state.conversation_id:
        headers["X-Conversation-ID"] = (
            st.session_state.conversation_id
        )

    return headers


# -----------------------------
# Page UI
# -----------------------------

st.title("🩺 Medical AI Assistant")

st.caption(
    "AI-powered medical education assistant "
    "using RAG, Groq, Pinecone and Tavily."
)

st.warning(
    "This application provides educational information, "
    "not a medical diagnosis or substitute for professional care."
)

# -----------------------------
# Sidebar
# -----------------------------

with st.sidebar:

    st.title("⚙️ Settings")

    st.write("**Backend:** FastAPI")
    st.write("**LLM:** Groq")
    st.write("**Vector Database:** Pinecone")
    st.write("**Web Search:** Tavily")
    st.write("**Memory:** SQLite + LangGraph")

    st.divider()

    if st.button("🗑️ New Conversation"):

        st.session_state.messages = []
        st.session_state.conversation_id = None
        st.session_state.last_answer = ""
        st.session_state.question = ""

        st.rerun()

    st.caption(
        "Medical AI Assistant | Educational Use Only"
    )


# -----------------------------
# Display Chat History
# -----------------------------

for msg in st.session_state.messages:

    if msg["role"] == "user":
        with st.chat_message("user"):

            if msg.get("image"):
                st.image(msg["image"], width=350)

            st.markdown(msg["content"])

    elif msg["role"] == "assistant":
        with st.chat_message("assistant"):
            st.markdown(msg["content"])

            if msg.get("sources"):
                with st.expander("📚 View Sources"):
                    for source in msg["sources"]:
                        if source["type"] == "pdf":
                            st.write(
                                f"PDF Page: {source['page']} "
                                f"| Score: {source['score']}"
                            )
                        elif source["type"] == "web":
                            st.markdown(
                                f"[{source['title']}]({source['url']})"
                            )

            if msg.get("tools"):
                st.caption(
                    "Tools used: " + ", ".join(msg["tools"])
                )


        # if message["role"] == "assistant":

        #     if message.get("sources"):

        #         with st.expander("📚 View Sources"):

        #             for source in message["sources"]:

        #                 if source["type"] == "pdf":

        #                     st.write(
        #                         f"PDF Page: {source['page']} "
        #                         f"| Score: {source['score']}"
        #                     )

        #                 elif source["type"] == "web":

        #                     st.markdown(
        #                         f"[{source['title']}]"
        #                         f"({source['url']})"
        #                     )

        #     if message.get("tools"):

        #         st.caption(
        #             "Tools used: "
        #             + ", ".join(message["tools"])
        #         )


# -----------------------------
# Voice Input - Speech to Text
# -----------------------------

st.subheader("🎤 Voice Input")

audio_input = st.audio_input(
    "Record your question"
)

if st.button(
    "Convert Voice to Text",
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

        response = requests.post(
            f"{API_URL}/api/transcribe",
            files=files,
            headers=get_headers(),
            timeout=120
        )

        response.raise_for_status()

        transcribed_text = response.json()["text"]

        st.session_state.question = transcribed_text

        st.success("Voice converted successfully!")

        st.rerun()

    except requests.RequestException as e:

        st.error(f"Transcription failed: {e}")


# -----------------------------
# Image Upload
# -----------------------------

st.subheader("🖼️ Upload Medical Image")

uploaded_image = st.file_uploader(
    "Upload an image (JPG, PNG, WEBP)",
    type=["jpg", "jpeg", "png", "webp"]
)

image_data = None

if uploaded_image:

    image_bytes = uploaded_image.getvalue()

    if len(image_bytes) > 5_000_000:

        st.error("Image must be under 5 MB.")

    else:

        st.image(
            image_bytes,
            caption="Uploaded Image",
            width=300
        )

        mime = uploaded_image.type

        encoded = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        image_data = f"data:{mime};base64,{encoded}"


# -----------------------------
# User Question
# -----------------------------

st.subheader("💬 Ask Your Question")

question = st.text_area(
    "Enter your medical question:",
    key="question",
    placeholder="Ask something about medical conditions, symptoms, or health education...",
    height=100
)


# -----------------------------
# Send Question to FastAPI
# -----------------------------

if st.button("🚀 Send Message", type="primary"):

    if not question.strip():

        st.warning("Please enter a question.")

    elif uploaded_image and image_data is None:

        st.warning("Please upload a valid image under 5 MB.")

    else:

        user_message = {
            "role": "user",
            "content": question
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

            with st.spinner("AI is analyzing your question..."):

                response = requests.post(
                    "http://127.0.0.1:8000/api/chat",
                    json=payload,
                    timeout=120
                )

            if response.status_code == 200:

                result = response.json()

                # Display AI Answer
                answer = result.get("answer", "")

                st.subheader("🤖 AI Response")

                if answer:
                    answer = answer.replace("<br>", " • ")
                    st.markdown(answer)
                else:
                    st.warning("No answer received from AI.")

                # Display Sources
                sources = result.get("sources", [])

                if sources:
                    with st.expander("📚 View Sources"):
                        st.json(sources)

                # Save Conversation ID
                st.session_state["conversation_id"] = result.get(
                    "conversation_id"
                )

            else:
                st.error(f"API Error: {response.status_code}")
                st.code(response.text)

                response.raise_for_status()

                result = response.json()

            # Save conversation ID

            st.session_state.conversation_id = (
                result["conversation_id"]
            )

            # Save user message

            st.session_state.messages.append(
                user_message
            )

            # Save AI response

            assistant_message = {
                "role": "assistant",
                "content": result["answer"],
                "sources": result.get("sources", []),
                "tools": result.get("tools", [])
            }

            st.session_state.messages.append(
                assistant_message
            )

            st.session_state.last_answer = result["answer"]

            st.rerun()

        except requests.RequestException as e:

            st.error(f"Backend error: {e}")

            if getattr(e, "response", None) is not None:
                st.error(e.response.text)


# -----------------------------
# Text to Speech
# -----------------------------

if st.session_state.last_answer:

    st.divider()

    st.subheader("🔊 Listen to AI Response")

    if st.button("Generate Speech"):

        try:

            with st.spinner("Generating audio..."):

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

            st.audio(
                st.session_state.audio_bytes,
                format="audio/wav"
            )

        except requests.RequestException as e:

            st.error(f"Speech generation failed: {e}")
