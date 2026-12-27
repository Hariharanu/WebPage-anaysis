"""Streamlit interface for the local website analyzer."""

from __future__ import annotations

import os

import ollama
import streamlit as st
from requests.exceptions import RequestException

from llm import INITIAL_REQUEST, MAX_HISTORY_MESSAGES, ask_ollama, system_message
from scraper import MAX_CONTEXT_CHARS, extract_page_text, fetch_html, validate_url
from speech import read_aloud_control


def clear_analysis() -> None:
    for key in ("analysis_url", "page_title", "page_context", "chat_messages"):
        st.session_state.pop(key, None)


st.set_page_config(page_title="Local Web Analyzer", page_icon="🔎", layout="centered")
st.title("Local Web Analyzer")
st.caption("Analyze a page and ask follow-up questions using a local Ollama model.")

with st.sidebar:
    st.header("Ollama settings")
    ollama_host = st.text_input(
        "Ollama host",
        value=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
    )
    model_name = st.text_input(
        "Model",
        value=os.getenv("OLLAMA_MODEL", "deepseek-r1:latest"),
    )
    context_limit = st.number_input(
        "Maximum scraped characters",
        min_value=4_000,
        max_value=60_000,
        value=MAX_CONTEXT_CHARS,
        step=2_000,
        help="The page text is cleaned and trimmed before it is sent to Ollama. The default is a practical fit for common 8K context models.",
    )

with st.form("analyze_form"):
    url_input = st.text_input("Website URL", placeholder="https://example.com")
    analyze_clicked = st.form_submit_button("Analyze website", type="primary")

if analyze_clicked:
    clear_analysis()
    try:
        normalized_url = validate_url(url_input)
        with st.spinner("Fetching and analyzing the page…"):
            final_url, html = fetch_html(normalized_url)
            page_title, page_context = extract_page_text(html, max_chars=int(context_limit))

            client = ollama.Client(host=ollama_host.strip())
            answer = ask_ollama(
                client,
                model_name.strip(),
                [
                    system_message(page_context),
                    {"role": "user", "content": INITIAL_REQUEST},
                ],
            )

        st.session_state.analysis_url = final_url
        st.session_state.page_title = page_title
        st.session_state.page_context = page_context
        st.session_state.chat_messages = [
            {"role": "user", "content": INITIAL_REQUEST},
            {"role": "assistant", "content": answer},
        ]
    except ValueError as exc:
        st.error(str(exc))
    except RequestException as exc:
        st.error(f"Could not fetch the page: {exc}")
    except ollama.ResponseError as exc:
        if getattr(exc, "status_code", None) == 404:
            st.error(f"Ollama could not find model '{model_name}'. Run `ollama pull {model_name}` and try again.")
        else:
            st.error(f"Ollama returned an error: {exc}")
    except (ollama.RequestError, RuntimeError) as exc:
        st.error(f"Could not get a response from Ollama at {ollama_host}: {exc}")
    except Exception as exc:
        st.error(f"Analysis failed: {exc}")

if st.session_state.get("page_context"):
    st.divider()
    st.subheader(st.session_state.page_title)
    st.caption(st.session_state.analysis_url)

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                read_aloud_control(message["content"])

    question = st.chat_input("Ask a question about this website")
    if question:
        recent_messages = st.session_state.chat_messages[-MAX_HISTORY_MESSAGES:]
        conversation = [
            system_message(st.session_state.page_context),
            *recent_messages,
            {"role": "user", "content": question},
        ]
        with st.spinner("Thinking with Ollama…"):
            try:
                client = ollama.Client(host=ollama_host.strip())
                answer = ask_ollama(client, model_name.strip(), conversation)
                st.session_state.chat_messages.extend(
                    [
                        {"role": "user", "content": question},
                        {"role": "assistant", "content": answer},
                    ]
                )
                st.rerun()
            except ollama.ResponseError as exc:
                st.error(f"Ollama returned an error: {exc}")
            except (ollama.RequestError, RuntimeError) as exc:
                st.error(f"Could not get a response from Ollama at {ollama_host}: {exc}")
            except Exception as exc:
                st.error(f"Chat request failed: {exc}")

    if st.button("Clear analysis", key="clear_analysis"):
        clear_analysis()
        st.rerun()
