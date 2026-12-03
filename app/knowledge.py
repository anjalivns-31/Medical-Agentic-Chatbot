
from functools import lru_cache

from groq import Groq
from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer

from app.config import settings


# Initialize AI clients and embedding model
@lru_cache()
def clients():

    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY is missing")

    if not settings.pinecone_api_key:
        raise ValueError("PINECONE_API_KEY is missing")

    groq_client = Groq(
        api_key=settings.groq_api_key
    )

    pinecone_client = Pinecone(
        api_key=settings.pinecone_api_key
    )

    return groq_client, pinecone_client


# Load embedding model only once
@lru_cache()
def get_embedding_model():

    return SentenceTransformer(
        settings.embedding_model
    )


# Create or connect Pinecone index
def ensure_index():

    _, pc = clients()

    index_name = settings.pinecone_index

    if not pc.has_index(index_name):

        pc.create_index(
            name=index_name,
            dimension=384,
            metric="cosine",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            )
        )

    return pc.Index(index_name)


# Generate embeddings locally
def embed(texts):

    model = get_embedding_model()

    vectors = model.encode(
        texts,
        normalize_embeddings=True
    )

    return vectors.tolist()


# Search knowledge base
def search_kb(query, top_k=5):

    index = ensure_index()

    vector = embed([query])[0]

    result = index.query(
        vector=vector,
        top_k=top_k,
        include_metadata=True
    )

    return [
        {
            "page": match.metadata.get("page"),
            "text": match.metadata.get("text", ""),
            "score": round(match.score, 3),
            "source": match.metadata.get("file", "Medical Book")
        }
        for match in result.matches
        if match.score >= 0.30
    ]
