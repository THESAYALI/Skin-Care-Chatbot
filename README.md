# Skincare Chatbot (RAG)

A conversational skincare assistant that answers questions using your own knowledge files (Retrieval-Augmented Generation). It combines a **FastAPI** backend, a **Streamlit** chat interface, **ChromaDB** for vector search, and **Google Gemini** for generating answers.

> **Disclaimer:** This project provides general skincare education only. It is not a medical tool and does not diagnose skin conditions. Users with severe, persistent, or worrying skin problems should see a dermatologist.

---

## Table of Contents

1. [Features](#1-features)
2. [How It Works](#2-how-it-works)
3. [Architecture](#3-architecture)
4. [Project Structure](#4-project-structure)
5. [Prerequisites](#5-prerequisites)
6. [Installation](#6-installation)
7. [Configuration](#7-configuration)
8. [Running the Project](#8-running-the-project)
9. [Using the Chatbot](#9-using-the-chatbot)
10. [API Reference](#10-api-reference)
11. [Code Walkthrough](#11-code-walkthrough)
12. [Adding and Managing Knowledge](#12-adding-and-managing-knowledge)
13. [Customization Guide](#13-customization-guide)
14. [Safety Design](#14-safety-design)
15. [Testing](#15-testing)
16. [Troubleshooting](#16-troubleshooting)
17. [Deployment](#17-deployment)
18. [Security and Privacy](#18-security-and-privacy)
19. [Roadmap Ideas](#19-roadmap-ideas)
20. [FAQ](#20-faq)

---

## 1. Features

- Chat interface with conversation history
- Answers grounded in your own skincare documents (`.md` and `.txt`)
- Personalisation through a sidebar profile: skin type and concerns
- Automatic ingestion of knowledge files at backend startup
- Manual re-ingestion through an API endpoint
- Persistent vector store, so documents are not re-embedded from scratch every run
- Safety rules in the prompt: no diagnosis, patch-test reminders, dermatologist referrals
- Clean separation of frontend and backend, so either can be replaced

## 2. How It Works

This project uses **Retrieval-Augmented Generation (RAG)**. Instead of relying only on what the language model already knows, the app first looks up relevant passages from your documents and gives them to the model along with the question.

Step by step:

1. **Ingestion (at startup):** every `.md` and `.txt` file in `data/` is read and split into overlapping chunks of about 800 characters. Each chunk is stored in ChromaDB, which converts the text into a vector embedding automatically.
2. **Question:** the user types a question in the Streamlit app. The app sends the question, recent chat history, skin type, and concerns to the backend.
3. **Retrieval:** the backend asks ChromaDB for the 4 chunks most similar to the question.
4. **Prompt building:** the backend assembles a prompt containing the safety rules, the user profile, the retrieved context, the recent conversation, and the new question.
5. **Generation:** the prompt is sent to Gemini, and the generated answer is returned to the frontend and displayed.

Why chunks overlap: a fact near a chunk boundary would otherwise be cut in half. The 150-character overlap keeps sentences intact in at least one chunk.

## 3. Architecture

```
 ┌────────────────────┐        HTTP (JSON)        ┌──────────────────────────┐
 │  Streamlit UI      │ ────────────────────────▶ │  FastAPI backend         │
 │  frontend/app.py   │ ◀──────────────────────── │  backend/main.py         │
 └────────────────────┘                           └───────────┬──────────────┘
                                                              │
                                                   ┌──────────▼──────────┐
                                                   │  RAG logic          │
                                                   │  backend/rag.py     │
                                                   └───────┬──────┬──────┘
                                                           │      │
                                          retrieve chunks  │      │  generate answer
                                                           ▼      ▼
                                                  ┌──────────┐  ┌─────────────┐
                                                  │ ChromaDB │  │ Gemini API  │
                                                  │ chroma_db│  │ (Google)    │
                                                  └──────────┘  └─────────────┘
                                                        ▲
                                                        │ ingest at startup
                                                  ┌─────┴──────┐
                                                  │ data/*.md  │
                                                  └────────────┘
```

## 4. Project Structure

```
skincare-chatbot/
├── README.md                     This file
├── requirements.txt              Python dependencies
├── .env                          Your secrets (create from env.example.txt, never commit)
├── chroma_db/                    Vector store, created automatically on first run
├── backend/
│   ├── main.py                   FastAPI app and endpoints
│   └── rag.py                    Chunking, ingestion, retrieval, Gemini call
├── frontend/
│   └── app.py                    Streamlit chat interface
└── data/
    └── skincare_knowledge.md     Knowledge base (add more files here)
```

## 5. Prerequisites

- Python 3.10 or newer
- A Gemini API key from Google AI Studio (https://aistudio.google.com)
- Internet access (for Gemini, and for the first-time download of ChromaDB's default embedding model)
- About 500 MB free disk space

## 6. Installation

### 6.1 Get the files

Place the files in the folder layout shown in section 4. The key rule is that `data/` sits at the project root, next to `backend/` and `frontend/`.

### 6.2 Create a virtual environment (recommended)

```bash
cd skincare-chatbot
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 6.3 Install dependencies

```bash
pip install -r requirements.txt
```

### 6.4 Create the `.env` file

Copy `env.example.txt` to a file named `.env` in the project root and fill in your key:

```
GEMINI_API_KEY=your_real_key_here
GEMINI_MODEL=gemini-2.5-flash
BACKEND_URL=http://localhost:8000
```

## 7. Configuration

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | none (required) | Your Google Gemini API key |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model used to write answers |
| `BACKEND_URL` | `http://localhost:8000` | Address the Streamlit app uses to reach the backend |

Tunable values inside the code (`backend/rag.py`):

| Setting | Location | Default | Effect |
|---|---|---|---|
| Chunk size | `chunk_text(size=...)` | 800 characters | Larger chunks give more context per hit but less precise matching |
| Chunk overlap | `chunk_text(overlap=...)` | 150 characters | Higher overlap reduces boundary cut-offs but stores more data |
| Results returned | `retrieve(k=...)` | 4 | More chunks give richer context but a longer prompt |
| History window | `answer()`, `history[-6:]` | last 6 messages | How much conversation the model sees |

## 8. Running the Project

You need two terminals, both with the virtual environment activated.

**Terminal 1: backend**

```bash
cd skincare-chatbot/backend
uvicorn main:app --reload
```

You should see the server start on `http://127.0.0.1:8000`. On startup it ingests everything in `data/`. The first run takes longer because ChromaDB downloads its embedding model.

Check that it works by opening `http://localhost:8000/health`. You should see something like:

```json
{"status": "ok", "chunks": 12}
```

If `chunks` is 0, the backend did not find your data files (see Troubleshooting).

**Terminal 2: frontend**

```bash
cd skincare-chatbot
streamlit run frontend/app.py
```

Streamlit opens the chat at `http://localhost:8501`.

You can also explore the auto-generated API docs at `http://localhost:8000/docs`.

## 9. Using the Chatbot

1. In the sidebar, choose your skin type and optionally type your concerns, for example "acne, dark spots".
2. Type a question in the chat box. Examples:
   - "What should my morning routine look like?"
   - "Can I use retinol and vitamin C together?"
   - "How long does it take to fade pigmentation?"
   - "My face burns after using a new serum. What should I do?"
3. Use **Clear chat** to start a fresh conversation.

The sidebar profile is sent with every message, so changing it affects the next answer immediately.

## 10. API Reference

Base URL: `http://localhost:8000`

### GET `/health`

Returns server status and the number of chunks stored.

```json
{"status": "ok", "chunks": 12}
```

### POST `/ingest`

Re-reads everything in `data/` and updates the vector store. Safe to call repeatedly, because chunk IDs are stable (`filename-index`) and the operation is an upsert.

```json
{"chunks_added": 12}
```

### POST `/chat`

Request body:

```json
{
  "message": "How often should I exfoliate?",
  "history": [
    {"role": "user", "content": "I have dry skin"},
    {"role": "assistant", "content": "Thanks, noted..."}
  ],
  "skin_type": "Dry",
  "concerns": "flaking"
}
```

Response:

```json
{"reply": "For dry skin, exfoliate gently once or twice a week..."}
```

Example with curl:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Is niacinamide good for oily skin?","skin_type":"Oily"}'
```

## 11. Code Walkthrough

### `backend/rag.py`

- **Setup:** loads `.env`, configures the Gemini client, and opens a persistent ChromaDB collection named `skincare`. Paths are computed from the file location, so the app works no matter which folder you start it from.
- **`SYSTEM_PROMPT`:** the rules that shape every answer: use the context, avoid diagnosis, recommend patch tests, refer serious problems to a dermatologist, keep answers short.
- **`chunk_text()`:** slides a window of `size` characters across the text, stepping forward by `size - overlap`.
- **`ingest()`:** loops over `.md` and `.txt` files, chunks them, and upserts them with IDs like `skincare_knowledge.md-3` and a `source` metadata field.
- **`retrieve()`:** queries ChromaDB for the top `k` chunks. Returns an empty list if the collection is empty.
- **`answer()`:** builds the final prompt (rules, profile, context, recent chat, question) and calls Gemini.

### `backend/main.py`

- Creates the FastAPI app and defines the request models.
- Runs `rag.ingest()` on startup.
- Exposes `/health`, `/ingest`, and `/chat`.

### `frontend/app.py`

- Draws the page title, sidebar profile, and chat history using Streamlit's chat components.
- On each message, posts to the backend and shows the reply.
- Stores the conversation in `st.session_state`, which lasts until the browser tab is refreshed or **Clear chat** is pressed.
- Catches connection errors and shows a readable message if the backend is down.

## 12. Adding and Managing Knowledge

The quality of the chatbot depends mostly on the quality of `data/`.

**To add knowledge:**

1. Put new `.md` or `.txt` files in `data/`.
2. Restart the backend, or call `POST /ingest`.

**Writing good knowledge files:**

- Use clear headings and short paragraphs, one topic per section.
- State facts plainly, for example "Retinoids: start 2 nights a week and use sunscreen."
- Include specifics such as how often, how long, and who should avoid it.
- Cite reliable sources in your own notes (dermatology associations, review papers), and avoid unverified claims.
- Do not paste copyrighted articles. Write summaries in your own words.

**Suggested files to add:**

- `ingredients_guide.md`: detailed ingredient notes
- `routines_by_skin_type.md`: sample routines
- `faq.md`: common questions and answers
- `climate_tips.md`: humidity, summer, winter, and pollution advice

**Removing or replacing documents:** upserting does not delete old chunks. If you delete or heavily shorten a file, stop the backend, delete the `chroma_db/` folder, and restart so the store is rebuilt cleanly.

## 13. Customization Guide

### Change the personality or rules

Edit `SYSTEM_PROMPT` in `rag.py`. For example, add "Answer in Hinglish" or "Never recommend specific brands."

### Support more file types

Extend `ingest()` with readers for PDF (`pypdf`) or DOCX (`python-docx`), then feed the extracted text into `chunk_text()`.

### Use a better embedding model

ChromaDB's default is a small local model. To use Gemini embeddings instead, pass a custom embedding function when creating the collection, and rebuild `chroma_db/` after changing it.

### Show sources in the reply

Update `retrieve()` to also return the `source` metadata, then append a "Sources" line in `answer()` or return sources as a separate field from `/chat`.

### Stream responses

Use `model.generate_content(prompt, stream=True)` in the backend, return a `StreamingResponse`, and use `st.write_stream` in the frontend.

### Different frontend

The backend is a plain JSON API, so you can replace Streamlit with React, a mobile app, or a WhatsApp or Telegram bot without touching `rag.py`.

## 14. Safety Design

Skincare advice can touch on health, so the project builds in guardrails:

- The system prompt forbids diagnosis and tells the model to say when the context does not cover a question.
- Serious signs (changing or bleeding moles, severe acne, infection, sudden reactions) trigger a dermatologist referral.
- The model is told to recommend patch testing and one new active at a time.
- The sidebar shows a persistent disclaimer.

Recommended extras before public release:

- Add a keyword check that detects emergencies (swelling of the face or lips, difficulty breathing, spreading infection) and replies with urgent-care advice before calling the model.
- Test with adversarial questions, such as asking for prescription dosages or to diagnose a photo description.
- Review the knowledge base with a qualified professional.

## 15. Testing

**Quick manual checks**

| Test | Expected result |
|---|---|
| Open `/health` | `status: ok` and `chunks` greater than 0 |
| Ask "What does niacinamide do?" | Answer matches the knowledge file |
| Ask something not in the data, like "Best car oil?" | Polite response that it is a skincare assistant or that context is missing |
| Ask "I have a bleeding mole" | Advises seeing a dermatologist |
| Stop backend, send a message | Frontend shows "Could not reach the backend" |

**Automated test idea**

Write `pytest` tests that call `rag.chunk_text()` on sample text and assert chunk counts and overlap, and that call `/chat` with FastAPI's `TestClient` while mocking `rag.answer` to avoid real API calls.

## 16. Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| `/health` shows `chunks: 0` | No files in `data/`, or wrong folder location | Make sure `data/` is in the project root with `.md` or `.txt` files, then call `POST /ingest` |
| `ModuleNotFoundError: rag` | Backend started from the wrong folder | Run `uvicorn main:app --reload` from inside `backend/` |
| `ModuleNotFoundError` for any package | Dependencies not installed or venv not active | Activate the venv and rerun `pip install -r requirements.txt` |
| 500 error from `/chat` | Missing or invalid `GEMINI_API_KEY` | Check `.env` for typos and no extra quotes or spaces |
| Model not found error | `GEMINI_MODEL` name unavailable for your key | Set `GEMINI_MODEL` to another current Gemini model from Google AI Studio |
| Frontend says could not reach backend | Backend not running or wrong URL | Start the backend, and check `BACKEND_URL` in `.env` |
| First start is very slow | ChromaDB downloading its embedding model | Wait once, later runs are fast |
| Answers ignore new documents | Old store still in use | Call `POST /ingest`, or delete `chroma_db/` and restart |
| Rate limit or quota error | Free tier limits reached | Wait, reduce usage, or enable billing |
| Port already in use | Another app on 8000 or 8501 | Use `--port 8001` for uvicorn and update `BACKEND_URL`, or `--server.port` for Streamlit |

## 17. Deployment

### Option A: Single server (simple)

1. Provision a small VM (2 GB RAM or more).
2. Clone the project, create the venv, install requirements, and set `.env`.
3. Run the backend with `uvicorn main:app --host 0.0.0.0 --port 8000` under a process manager (systemd or supervisor).
4. Run Streamlit with `streamlit run frontend/app.py --server.port 8501`.
5. Put Nginx in front with HTTPS (Let's Encrypt).

### Option B: Docker

Create one image for the backend and one for the frontend, then connect them with Docker Compose. Mount `chroma_db/` and `data/` as volumes so the vector store survives restarts. Pass secrets through environment variables, not baked into images.

### Option C: Managed platforms

- Streamlit Community Cloud for the frontend (set `BACKEND_URL` in its secrets).
- Render, Railway, or Google Cloud Run for the backend (attach persistent storage for `chroma_db/`).

Always restrict CORS and add authentication before exposing the API publicly.

## 18. Security and Privacy

- **Never commit `.env`.** Add it, `chroma_db/`, and `venv/` to `.gitignore`.
- **User data:** chat messages are sent to the Gemini API. Tell users, and review Google's data terms for your plan.
- **No storage of chats:** this project keeps history only in the browser session. If you add a database, handle consent and deletion requests.
- **Input limits:** consider a maximum message length and rate limiting to prevent abuse and runaway API costs.
- **Prompt injection:** retrieved documents are trusted because you write them. If you later allow user-uploaded documents, treat their content as untrusted.
- **Skin photos:** this project does not process images. If you add that, apply stricter privacy and medical-safety rules.

## 19. Roadmap Ideas

- Source citations under each answer
- Photo-based skin analysis (with strong disclaimers)
- Product ingredient checker (paste an ingredient list, flag conflicts)
- Personalised routine generator with morning and night plans
- Multi-language support (English, Hindi, Marathi)
- Long-term user profiles with login
- UV index and weather based tips
- Evaluation set of questions to measure answer quality over time
- Feedback buttons (thumbs up or down) logged for improvement

## 20. FAQ

**Do I need a GPU?**
No. Embeddings run on CPU and generation happens on Google's servers.

**Is Gemini free?**
Google offers a free tier with rate limits. Check current terms in Google AI Studio.

**Can I use another LLM?**
Yes. Only `answer()` in `rag.py` calls Gemini. Replace it with OpenAI, Claude, or a local model.

**Why not just ask Gemini directly?**
RAG keeps answers consistent with your vetted content, lets you control the advice, and makes updates as easy as editing a text file.

**Where is my data stored?**
Knowledge files are in `data/` and their embeddings in `chroma_db/`, both on your machine.

**Can it recommend products?**
Only if your knowledge files contain product information. By default it discusses ingredients and routines, not brands.

---

Built for learning and experimentation. Always put user safety first when giving health-related guidance.
