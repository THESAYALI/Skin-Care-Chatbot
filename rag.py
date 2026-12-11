import os
import glob
import chromadb
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection("skincare")

SYSTEM_PROMPT = """You are a friendly skincare assistant.
Use the CONTEXT to answer. If the context does not cover the question, say so and give only
general, well-established skincare guidance.
Rules:
- Give general skincare education, not medical diagnosis.
- For persistent acne, rashes, painful/bleeding/changing moles, or suspected infection or allergy,
  advise seeing a dermatologist.
- Suggest patch testing new products and introducing one active at a time.
- Keep answers short, practical and in simple language."""


def chunk_text(text: str, size: int = 800, overlap: int = 150):
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks


def ingest(folder: str = "data") -> int:
    total = 0
    for path in glob.glob(os.path.join(folder, "*.md")) + glob.glob(os.path.join(folder, "*.txt")):
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            chunks = chunk_text(f.read())
        if not chunks:
            continue
        collection.upsert(
            ids=[f"{name}-{i}" for i in range(len(chunks))],
            documents=chunks,
            metadatas=[{"source": name}] * len(chunks),
        )
        total += len(chunks)
    return total


def retrieve(query: str, k: int = 4):
    if collection.count() == 0:
        return []
    res = collection.query(query_texts=[query], n_results=k)
    return res["documents"][0]


def answer(question: str, history=None, skin_type: str = "", concerns: str = "") -> str:
    context = "\n---\n".join(retrieve(question))
    profile = f"Skin type: {skin_type or 'unknown'}. Concerns: {concerns or 'none stated'}."
    convo = ""
    for m in (history or [])[-6:]:
        convo += f"{m['role'].capitalize()}: {m['content']}\n"
    prompt = (
        f"{SYSTEM_PROMPT}\n\nUSER PROFILE: {profile}\n\nCONTEXT:\n{context}\n\n"
        f"CONVERSATION:\n{convo}\nUser: {question}\nAssistant:"
    )
    model = genai.GenerativeModel(MODEL)
    return model.generate_content(prompt).text
