import os
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
BACKEND = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(page_title="Skincare Assistant", page_icon="🧴")
st.title("🧴 Skincare Assistant")

with st.sidebar:
    st.header("Your skin")
    skin_type = st.selectbox("Skin type", ["", "Oily", "Dry", "Combination", "Normal", "Sensitive"])
    concerns = st.text_input("Concerns (e.g. acne, pigmentation)")
    if st.button("Clear chat"):
        st.session_state.messages = []
    st.caption("General skincare information only, not medical advice.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if prompt := st.chat_input("Ask about skincare..."):
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        try:
            r = requests.post(f"{BACKEND}/chat", json={
                "message": prompt,
                "history": st.session_state.messages,
                "skin_type": skin_type,
                "concerns": concerns,
            }, timeout=60)
            reply = r.json()["reply"]
        except Exception as e:
            reply = f"Could not reach the backend: {e}"
        st.markdown(reply)
    st.session_state.messages += [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": reply},
    ]
