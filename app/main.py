
import base64
import io
import secrets

from pathlib import Path
from uuid import uuid4

from fastapi import (
    FastAPI, File, Form, Header,
    HTTPException, UploadFile
)

from fastapi.responses import (
    HTMLResponse, Response
)

from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field

from groq import Groq

from app.config import settings
from app.agent import graph
from app.knowledge import clients


ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="Medical Agent Educational API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins.split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-Conversation-ID"]
)

# app.mount(
#     "/static",
#     StaticFiles(directory=ROOT / "static"),
#     name="static"
# )


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=4000
    )

    history: list[dict[str, str]] = Field(
        default_factory=list,
        max_length=10
    )

    image_data: str | None = None


# Groq client
def get_groq_client():

    groq_client, _ = clients()

    return groq_client


# Authentication
def auth(authorization: str | None):

    if settings.api_token and not secrets.compare_digest(
        authorization or "",
        f"Bearer {settings.api_token}"
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid API token"
        )


# Image interpretation using Groq Vision
import base64
from groq import Groq
from app.config import settings


def inspect_image(image_data: str):

    try:
        # Extract MIME type and Base64 data
        header, encoded = image_data.split(",", 1)

        mime_type = header.split(";")[0].replace(
            "data:", ""
        )

        client = Groq(
            api_key=settings.groq_api_key
        )

        response = client.chat.completions.create(
            model=settings.groq_vision_model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Describe the visible features "
                                "in this medical image objectively. "
                                "Do not make a definitive diagnosis."
                            )
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": (
                                    f"data:{mime_type};base64,"
                                    f"{encoded}"
                                )
                            }
                        }
                    ]
                }
            ],
            temperature=0,
            max_completion_tokens=300
        )

        return response.choices[0].message.content

    except Exception as e:
        print("IMAGE PROCESSING ERROR:", repr(e))
        raise
# def inspect_image(data):

#     if not data:
#         return ""

#     try:

#         header, payload = data.split(",", 1)

#         mime = header.split(";")[0].split(":")[1]

#         raw = base64.b64decode(
#             payload,
#             validate=True
#         )

#         if (
#             mime not in (
#                 "image/jpeg",
#                 "image/png",
#                 "image/webp"
#             )
#             or len(raw) > 5_000_000
#         ):
#             raise ValueError(
#                 "Only JPEG/PNG/WebP under 5MB supported"
#             )

#     except (ValueError, IndexError) as exc:

#         raise HTTPException(
#             status_code=400,
#             detail=f"Invalid image: {exc}"
#         )

#     client = get_groq_client()

#     result = client.chat.completions.create(

#         model=settings.groq_vision_model,

#         messages=[
#             {
#                 "role": "user",
#                 "content": [
#                     {
#                         "type": "text",
#                         "text": (
#                             "Describe only objectively visible "
#                             "medical-relevant features. "
#                             "Do not diagnose or estimate severity. "
#                             "If image is unclear, say so."
#                         )
#                     },
#                     {
#                         "type": "image_url",
#                         "image_url": {
#                             "url": data
#                         }
#                     }
#                 ]
#             }
#         ],

#         max_completion_tokens=300
#     )

#     return result.choices[0].message.content or ""


@app.get("/", response_class=HTMLResponse)
def home():
    return {"message": "Medical AI Assistant API is running"}


@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "configured": bool(
            settings.groq_api_key
            and settings.pinecone_api_key
        ),
        "tavily": bool(settings.tavily_api_key)
    }


@app.post("/api/chat")
def chat(
    payload: ChatRequest,
    authorization: str | None = Header(default=None),
    conversation_id: str | None = Header(
        default=None,
        alias="X-Conversation-ID"
    )
):

    auth(authorization)

    if (
        not settings.groq_api_key
        or not settings.pinecone_api_key
    ):

        raise HTTPException(
            503,
            "Set GROQ_API_KEY and PINECONE_API_KEY in .env"
        )

    history = [
        x for x in payload.history
        if x.get("role") in ("user", "assistant")
        and isinstance(x.get("content"), str)
    ][:10]

    thread_id = conversation_id or str(uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    try:

        observation = inspect_image(
            payload.image_data
        )

        state = graph.invoke(

            {
                "question": payload.message,
                "history": history,
                "image_description": observation,
                "kb": [],
                "web": [],
                "answer": "",
                "route": ""
            },

            config=config
        )

        return {

            "answer": state["answer"],

            "sources": [
                {
                    "type": "pdf",
                    "page": x["page"],
                    "score": x["score"]
                }
                for x in state["kb"]
            ] + [
                {
                    "type": "web",
                    "url": x["url"],
                    "title": x["title"]
                }
                for x in state["web"]
            ],

            "tools": (
                ["pinecone"]
                + (
                    ["tavily"]
                    if state["route"] == "web"
                    and settings.tavily_api_key
                    else []
                )
                + (
                    ["vision"]
                    if observation else []
                )
            ),

            "conversation_id": thread_id
        }

    except HTTPException:
        raise

    except Exception as exc:

        print(
            "Chat error:",
            repr(exc),
            flush=True
        )

        raise HTTPException(
            502,
            "AI service failed. Check server logs, credentials, "
            "Pinecone index, and connectivity."
        )


# Speech to text using Groq Whisper
@app.post("/api/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None)
):

    auth(authorization)

    data = await file.read(25_000_001)

    if len(data) > 25_000_000:

        raise HTTPException(
            413,
            "Audio exceeds 25 MB"
        )

    audio = io.BytesIO(data)

    audio.name = file.filename or "voice.webm"

    try:

        client = get_groq_client()

        result = client.audio.transcriptions.create(

            model=settings.groq_stt_model,

            file=audio
        )

        return {
            "text": result.text
        }

    except Exception as exc:

        print("Transcription error:", repr(exc))

        raise HTTPException(
            502,
            "Speech transcription unavailable"
        )


# Text to speech using Groq
@app.post("/api/speak")
def speak(
    payload: dict,
    authorization: str | None = Header(default=None)
):

    auth(authorization)

    text = str(payload.get("text", ""))[:3000]

    if not text:

        raise HTTPException(
            400,
            "Missing text"
        )

    try:

        client = get_groq_client()

        speech = client.audio.speech.create(

            model=settings.groq_tts_model,

            voice="troy",

            input=text,

            response_format="wav"
        )

        audio_file = io.BytesIO()

        speech.write_to_file(audio_file)

        return Response(
            content=audio_file.getvalue(),
            media_type="audio/wav"
        )

    except Exception as exc:

        print("Speech error:", repr(exc))

        raise HTTPException(
            502,
            "Speech synthesis unavailable"
        )
