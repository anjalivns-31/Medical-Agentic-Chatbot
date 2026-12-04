import io
import secrets
from uuid import uuid4

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app import history as chat_db
from app.agent import graph
from app.config import settings
from app.knowledge import clients
import io
import re
import secrets
import wave
from uuid import uuid4

app = FastAPI(title="Medical Agent Educational API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",")],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Conversation-ID"],
)


@app.on_event("startup")
def startup():
    chat_db.init_db()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    image_data: str | None = None  # data:image/png;base64,....


def get_groq_client():
    groq_client, _ = clients()
    return groq_client


def auth(authorization: str | None):
    if settings.api_token and not secrets.compare_digest(
        authorization or "", f"Bearer {settings.api_token}"
    ):
        raise HTTPException(status_code=401, detail="Invalid API token")


def inspect_image(image_data: str) -> str:
    try:
        header, encoded = image_data.split(",", 1)
        mime_type = header.split(";")[0].replace("data:", "")
    except ValueError:
        raise HTTPException(400, "image_data must be a base64 data URL")

    client = get_groq_client()
    response = client.chat.completions.create(
        model=settings.groq_vision_model,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Describe the visible features in this medical image "
                            "objectively. Do not make a definitive diagnosis."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{encoded}"},
                    },
                ],
            }
        ],
        temperature=0,
        max_completion_tokens=300,
    )
    return response.choices[0].message.content


@app.get("/")
def home():
    return {"message": "Medical AI Assistant API is running"}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "configured": bool(settings.groq_api_key and settings.pinecone_api_key),
        "tavily": bool(settings.tavily_api_key),
    }


# ---------------- Conversation history endpoints ----------------
@app.get("/api/conversations")
def list_conversations(authorization: str | None = Header(default=None)):
    auth(authorization)
    return {"conversations": chat_db.list_conversations()}


@app.get("/api/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str, authorization: str | None = Header(default=None)
):
    auth(authorization)
    return {
        "conversation_id": conversation_id,
        "messages": chat_db.get_messages(conversation_id),
    }


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str, authorization: str | None = Header(default=None)
):
    auth(authorization)
    chat_db.delete_conversation(conversation_id)
    return {"deleted": conversation_id}


# ---------------- Chat ----------------
@app.post("/api/chat")
def chat(
    payload: ChatRequest,
    authorization: str | None = Header(default=None),
    conversation_id: str | None = Header(default=None, alias="X-Conversation-ID"),
):
    auth(authorization)

    if not settings.groq_api_key or not settings.pinecone_api_key:
        raise HTTPException(503, "Set GROQ_API_KEY and PINECONE_API_KEY in .env")

    thread_id = (conversation_id or str(uuid4()))[:100]
    config = {"configurable": {"thread_id": thread_id}}

    # History ab server (SQLite) se aati hai
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in chat_db.get_messages(thread_id, limit=10)
    ]

    try:
        observation = ""
        if payload.image_data:
            observation = inspect_image(payload.image_data)

        state = graph.invoke(
            {
                "question": payload.message,
                "history": history,
                "image_description": observation,
                "kb": [],
                "web": [],
                "answer": "",
                "route": "",
            },
            config=config,
        )

        sources = [
            {
                "type": "pdf",
                "page": x["page"],
                "score": x["score"],
            }
            for x in state["kb"]
        ] + [
            {"type": "web", "url": x["url"], "title": x["title"]}
            for x in state.get("web", [])
        ]

        tools = ["pinecone"]
        if state["route"] == "web" and settings.tavily_api_key:
            tools.append("tavily")
        if observation:
            tools.append("vision")

        # Dono messages save karo
        chat_db.add_message(
            thread_id, "user", payload.message, has_image=bool(payload.image_data)
        )
        chat_db.add_message(thread_id, "assistant", state["answer"], sources=sources)

        return {
            "answer": state["answer"],
            "sources": sources,
            "tools": tools,
            "conversation_id": thread_id,
        }

    except HTTPException:
        raise
    except Exception as exc:
        print("Chat error:", repr(exc), flush=True)
        raise HTTPException(
            502,
            "AI service failed. Check server logs, credentials, "
            "Pinecone index, and connectivity.",
        )


# ---------------- Speech to text ----------------
@app.post("/api/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
):
    auth(authorization)

    data = await file.read(25_000_001)
    if len(data) > 25_000_000:
        raise HTTPException(413, "Audio exceeds 25 MB")

    try:
        client = get_groq_client()
        result = client.audio.transcriptions.create(
            model=settings.groq_stt_model,
            file=(file.filename or "voice.wav", data),
        )
        return {"text": result.text}
    except Exception as exc:
        print("Transcription error:", repr(exc))
        raise HTTPException(502, "Speech transcription unavailable")

# ---------------- Text to speech ----------------
def clean_for_speech(text: str) -> str:
    text = re.sub(r"\[PDF p\.[^\]]*\]", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # [title](url) -> title
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[#*_`>|~]", " ", text)
    text = re.sub(r"-{2,}", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def split_chunks(text: str, limit: int = 190):
    sentences = re.split(r"(?<=[.!?।])\s+", text)
    chunks, cur = [], ""
    for s in sentences:
        while len(s) > limit:
            cut = s.rfind(" ", 0, limit)
            if cut <= 0:
                cut = limit
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(s[:cut].strip())
            s = s[cut:].strip()
        if len(cur) + len(s) + 1 <= limit:
            cur = f"{cur} {s}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = s
    if cur:
        chunks.append(cur)
    return [c for c in chunks if c]


def merge_wavs(parts):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        for i, p in enumerate(parts):
            with wave.open(io.BytesIO(p), "rb") as r:
                if i == 0:
                    w.setparams(r.getparams())
                w.writeframes(r.readframes(r.getnframes()))
    return out.getvalue()


def groq_tts(text: str) -> bytes:
    client = get_groq_client()
    chunks = split_chunks(text)[:8]  # max ~1500 characters
    parts = []
    for chunk in chunks:
        speech = client.audio.speech.create(
            model=settings.groq_tts_model,
            voice=settings.groq_tts_voice,
            input=chunk,
            response_format="wav",
        )
        parts.append(speech.read())
    return merge_wavs(parts)


def gtts_fallback(text: str) -> bytes:
    from gtts import gTTS

    lang = "hi" if re.search(r"[\u0900-\u097F]", text) else "en"
    buf = io.BytesIO()
    gTTS(text=text[:1500], lang=lang).write_to_fp(buf)
    return buf.getvalue()


@app.post("/api/speak")
def speak(payload: dict, authorization: str | None = Header(default=None)):
    auth(authorization)

    text = clean_for_speech(str(payload.get("text", "")))[:3000]
    if not text:
        raise HTTPException(400, "Missing text")

    try:
        return Response(content=groq_tts(text), media_type="audio/wav")
    except Exception as exc:
        print("Groq TTS error:", repr(exc), flush=True)
        groq_error = str(exc)[:200]

    try:
        return Response(content=gtts_fallback(text), media_type="audio/mpeg")
    except Exception as exc:
        print("gTTS fallback error:", repr(exc), flush=True)
        raise HTTPException(
            502, f"Speech synthesis failed. Groq: {groq_error} | Fallback: {str(exc)[:100]}"
        )