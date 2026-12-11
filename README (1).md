# Skincare Chatbot (RAG)
FastAPI backend + Streamlit frontend + Gemini + ChromaDB.

## Setup
```
pip install -r requirements.txt
cp .env.example .env     # add your GEMINI_API_KEY
```
## Run (two terminals, from project root)
```
cd backend && uvicorn main:app --reload
streamlit run frontend/app.py
```
Add more knowledge: drop .md/.txt files in `data/` and call `POST /ingest` (or restart backend).
