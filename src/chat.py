"""Small floating data assistant shared by all pages."""

from pathlib import Path
import streamlit as st
import logging
from src.engagement import histograms
from src.generative import assist, configured_model
from src.questions import respond, SUGGESTIONS

ASSETS = Path(__file__).resolve().parents[1] / "assets"
widget = st.components.v2.component(
    "night_owl_chat",
    html=(ASSETS / "chat.html").read_text(encoding="utf-8"),
    css=(ASSETS / "chat.css").read_text(encoding="utf-8"),
    js=(ASSETS / "chat.js").read_text(encoding="utf-8"),
)


def reply(prompt, previous=None):
    try:
        return dict(prompt=prompt, **respond(prompt, histograms(), previous))
    except ValueError as error:
        return dict(prompt=prompt, error=str(error), actions=SUGGESTIONS[:3])
    except Exception:
        logging.exception("Question could not be evaluated")
        return dict(
            prompt=prompt,
            error="I could not calculate that reliably. Try a shorter question.",
            actions=SUGGESTIONS[:3],
        )


@st.fragment
def floating_chat():
    history = st.session_state.setdefault("owl_history", [])
    model = configured_model()
    view = dict(history=history, label=model.label, provider=model.provider)
    event = widget(key="owl", data=view, on_action_change=lambda: None).action
    if not isinstance(event, dict) or event.get("id") == st.session_state.get(
        "owl_last"
    ):
        return
    st.session_state.owl_last = event.get("id")
    if event.get("clear"):
        history.clear()
    elif isinstance(event.get("prompt"), str) and event["prompt"].strip():
        prompt = event["prompt"].strip()[:600]
        previous = history[-1] if history else None
        if event.get("ai") is True:
            result = assist(prompt, previous, model, reply)
        else:
            result = dict(reply(prompt,previous),mode="Analytics only")
        history.append(result)
        del history[:-8]
    st.rerun(scope="fragment")
