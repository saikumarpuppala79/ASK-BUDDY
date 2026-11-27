import os
import requests
import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage
def get_clean_text(content):
    # Gemini sometimes returns list of blocks
    if isinstance(content, list):
        # Join all text parts
        text = ""
        for part in content:
            if isinstance(part, dict) and "text" in part:
                text += part["text"]
            elif isinstance(part, str):
                text += part
            else:
                text += str(getattr(part, 'text', part))
        return text
    return str(content)

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key:
    st.error("OPENROUTER_API_KEY not found. Add it to your .env file.")
    st.stop()

BASE_URL = "https://openrouter.ai/api/v1"


@st.cache_data(ttl=3600)
def get_free_models():
    """Fetch the currently free models live from OpenRouter."""
    try:
        r = requests.get(f"{BASE_URL}/models", timeout=15)
        r.raise_for_status()
        free = []
        for m in r.json().get("data", []):
            p = m.get("pricing", {})
            if str(p.get("prompt")) == "0" and str(p.get("completion")) == "0":
                free.append(m["id"])
        return free
    except Exception:
        return []


def ask_free_model(history):
    """Try the free router first, then fall back to live free models."""
    candidates = ["openrouter/free"] + get_free_models()[:6]
    last_error = None
    for model_name in candidates:
        try:
            llm = ChatOpenAI(
                model=model_name,
                api_key=api_key,
                base_url=BASE_URL,
                temperature=0,
                timeout=60,
                max_retries=1,
            )
            res = llm.invoke(history)
            if res.content and str(res.content).strip():
                return res, model_name
        except Exception as e:
            last_error = e
            continue
    raise RuntimeError(f"All free models failed. Last error: {last_error}")


st.title("🤖 AskBuddy - AI QnA Bot")
st.markdown("My QnA bot running on OpenRouter free models!")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

query = st.chat_input("Ask anything?")
if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user"):
        st.markdown(query)

    try:
        history = []
        for m in st.session_state.messages:
            if m["role"] == "user":
                history.append(HumanMessage(content=m["content"]))
            else:
                history.append(AIMessage(content=m["content"]))

        with st.spinner("Thinking..."):
            res, used_model = ask_free_model(history)

        clean_response = get_clean_text(str(res.content))

        with st.chat_message("ai"):
            st.markdown(clean_response)
            st.caption(f"Model used: {used_model}")
        st.session_state.messages.append({"role": "ai", "content": clean_response})

    except Exception as e:
        st.error(f"OpenRouter Error: {str(e)}")

    





















































































