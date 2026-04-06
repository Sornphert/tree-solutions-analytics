import streamlit as st

from tabs.suggestions import _build_data_summary
from utils.styles import section_header


def render(leads, purchases, meta, event_summaries, objections, webinar_summary, config):
    st.markdown(section_header("Chat with your data"), unsafe_allow_html=True)

    # ── API key check ──
    api_key = ""
    try:
        api_key = st.secrets.get("gemini_api_key", "")
    except FileNotFoundError:
        pass

    if not api_key:
        st.warning("To use the chatbot, add your Google Gemini API key to Streamlit secrets.")
        st.markdown("1. Get a free API key at [Google AI Studio](https://aistudio.google.com/app/apikey)")
        st.markdown("2. Add `gemini_api_key = \"your-key\"` to `.streamlit/secrets.toml`")
        return

    # ── Build data context ──
    summary = _build_data_summary(
        leads, purchases, meta, event_summaries, objections, webinar_summary, config
    )

    system_prompt = (
        "You are a helpful analytics assistant for a webinar-based online course business "
        "in Southeast Asia. You have access to the following program data:\n\n"
        f"{summary}\n\n"
        "Answer questions based on this data. Be specific — reference actual numbers. "
        "If the data doesn't contain enough information to answer, say so. "
        "Keep answers concise and actionable."
    )

    # ── Chat history ──
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    # Display chat history
    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ── User input ──
    if prompt := st.chat_input("Ask a question about your data..."):
        # Show user message
        st.session_state["chat_messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    import google.generativeai as genai

                    genai.configure(api_key=api_key)
                    model = genai.GenerativeModel("gemini-2.5-flash")

                    # Build conversation history for context
                    history_text = ""
                    for msg in st.session_state["chat_messages"][:-1]:  # exclude current
                        role = "User" if msg["role"] == "user" else "Assistant"
                        history_text += f"{role}: {msg['content']}\n\n"

                    full_prompt = (
                        f"{system_prompt}\n\n"
                        f"{history_text}"
                        f"User: {prompt}\n\n"
                        "Assistant:"
                    )

                    response = model.generate_content(full_prompt)
                    answer = response.text

                except Exception as e:
                    answer = f"Sorry, I encountered an error: {e}"

                st.markdown(answer)
                st.session_state["chat_messages"].append({"role": "assistant", "content": answer})
