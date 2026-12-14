"""Session-only chat UI for the local sales assistant."""
import subprocess

import streamlit as st

from analytics_core import START
from .sally import Clarify, SummerOutsideScope, answer, pretty, summer_dates


CHAT_STYLE = """
<style>
.stMain:has(.st-key-sally_toolbar) {background:#fff}
.st-key-sally_toolbar [data-testid="stHorizontalBlock"] {flex-wrap:nowrap;gap:8px}
.st-key-sally_toolbar [data-testid="stColumn"] {min-width:0!important;flex:1 1 auto!important}
.st-key-sally_toolbar [data-testid="stColumn"]:not(:first-child) {flex:0 0 132px!important}
.st-key-sally_toolbar button {border-radius:22px;white-space:nowrap}
.st-key-sally_toolbar h1 {font-size:1.55rem!important}
.st-key-sally_welcome,.st-key-sally_thread,[data-testid="stBottom"] [data-testid="stChatInput"] {
    max-width:760px;margin-inline:auto;width:100%
}
.st-key-sally_welcome {padding-top:clamp(1rem,calc(31dvh - 130px),18rem)}
.sally-title {text-align:center;letter-spacing:-.04em;font-weight:650;
    font-size:clamp(26px,3vw,36px);line-height:1.2;margin-bottom:14px}
.sally-note {font-size:13px;color:#64747c;text-align:center;margin-top:6px}
.st-key-sally_welcome [data-testid="stChatInput"],
[data-testid="stBottom"]:has([data-testid="stChatInput"]) [data-testid="stChatInput"] {
    border:1.5px solid #bcc9ca!important;border-radius:26px!important;background:white!important;
    box-shadow:0 3px 14px #142f3b12,0 1px 3px #142f3b0c;padding:12px 14px!important;
    align-items:center;min-height:74px
}
[data-testid="stChatInput"]>div:has(textarea) {border-color:transparent!important;background:white}
[data-testid="stChatInput"]:focus-within {outline:2px solid #087c70;outline-offset:2px}
[data-testid="stChatInput"] textarea {font-size:17px!important;color:#162f3b;background:white}
[data-testid="stChatInput"] textarea::placeholder {color:#64747c;opacity:1}
[data-testid="stChatInput"] [data-baseweb="textarea"] {background:white}
[data-testid="stChatInput"] button {
    background:#087c70!important;color:white!important;border-radius:50%!important;
    width:40px!important;height:40px!important;min-width:40px;opacity:1!important
}
[data-testid="stChatInput"] button:disabled {background:#e1ece9!important;color:#31675e!important}
[data-testid="stChatInput"] button svg {display:none}
[data-testid="stBottom"],[data-testid="stBottom"]>div {background:white!important}
[data-testid="stChatInput"] button::before {content:"↑";font:600 25px/1 system-ui}
.st-key-sally_suggestions button {background:#fff;border:1px solid #dee5e6;border-radius:15px;
    padding:13px;min-height:74px;text-align:left;justify-content:flex-start}
.st-key-sally_suggestions button p {font-size:14px;line-height:1.38}
.st-key-sally_suggestions button:hover {background:#f5faf9;border-color:#9fc7bf}
.st-key-sally_thread {padding-bottom:48px}
.st-key-sally_thread [data-testid="stChatMessage"] {padding:14px 0;background:transparent}
.st-key-sally_thread [data-testid="stText"] {font:inherit;font-size:16px;line-height:1.6;overflow-wrap:anywhere}
.st-key-sally_thread [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    margin-left:auto;width:fit-content;max-width:85%;background:#f0f3f4;
    padding:12px 18px;border-radius:20px
}
.st-key-sally_thread [data-testid="stChatMessageAvatarUser"] {display:none}
@media(max-width:700px) {
    .st-key-sally_toolbar [data-testid="stColumn"]:not(:first-child) {flex-basis:112px!important}
    .st-key-sally_toolbar button {padding:5px 7px}
    .st-key-sally_toolbar button p {font-size:13px}
    .st-key-sally_welcome {padding-top:6vh}
    .st-key-sally_suggestions button {min-height:46px;padding:10px}
    .st-key-sally_suggestions [data-testid="stHorizontalBlock"] {gap:8px}
    .st-key-sally_thread [data-testid="stChatMessage"] {padding-block:8px}
}
</style>
"""


def retry_summer(question):
    state = st.session_state
    state.window = "Custom dates"
    state.dates = tuple(day.date() for day in summer_dates(START.year))
    state.range_chosen = True
    state.sally_retry = question


def show_reply(reply):
    with st.chat_message("user"):
        st.text(reply["question"])
    with st.chat_message("assistant", avatar=":material/auto_awesome:"):
        st.text(reply["text"])
        if reply.get("offer_summer"):
            st.button(f"Use summer {START.year} and retry", key=f"summer_{reply['id']}",
                      on_click=retry_summer, args=(reply["question"],))
        if "rows" in reply:
            st.caption(reply["source"] + "  ·  USD")
            with st.expander("View calculation data"):
                rows = reply["rows"]
                display = rows.copy()
                for col in rows.columns[1:]:
                    display[col] = rows[col].map(lambda x: pretty(col, x))
                st.dataframe(display, hide_index=True, width="stretch")
                st.caption("Refunds use issue dates. Return rate = refunds ÷ gross sales. Days to refund is an average.")
                st.download_button("Export answer", rows.round(2).to_csv(index=False),
                                   "sally.csv", "text/csv", key=f"answer_{reply['id']}")


def chat(orders, start, end, region, category):
    state = st.session_state
    scope = (start, end, region, category)
    if state.get("sally_scope") != scope:
        state.sally_scope = scope
        state.sally_history = []
    history = state.sally_history
    st.html(CHAT_STYLE)
    prompt = state.pop("sally_retry", None)
    if not history:
        # A nested Streamlit input sits in the document flow, above the examples.
        with st.container(key="sally_welcome"):
            st.html('<div class="sally-title">What would you like to know?</div>')
            typed = st.chat_input("Ask Sally about your sales data…", max_chars=600, key="first_prompt")
            examples = [
                ("Which region had the highest net sales?", "public"),
                ("Which category had the lowest return rate?", "category"),
                ("What was our best sales day?", "trending_up"),
            ]
            with st.container(key="sally_suggestions"):
                for col, (example, icon) in zip(st.columns(3), examples):
                    if col.button(example, icon=f":material/{icon}:", width="stretch"):
                        prompt = example
            st.html('<div class="sally-note">On-device sales agent · Changing filters starts a new chat.</div>')
    else:
        with st.container(key="sally_thread"):
            for reply in history:
                show_reply(reply)
        # At the root, Streamlit keeps the follow-up editor pinned while scrolling.
        typed = st.chat_input("Ask a follow-up…", max_chars=600, key="followup_prompt")
    prompt = (typed or prompt or "").strip()
    if prompt:
        with st.spinner("Sally is checking your data…"):
            try:
                reply = answer(prompt, history, orders, start, end)
            except SummerOutsideScope as error:
                reply = {"text": str(error), "offer_summer": True}
            except Clarify as error:
                reply = {"text": str(error)}
            except (RuntimeError, OSError, subprocess.SubprocessError, ValueError, KeyError):
                reply = {"text": "I couldn’t get a response from the on-device model. Try again or check that Apple Intelligence is enabled and the Swift tools are installed."}
        reply.update(question=prompt, id=history[-1]["id"] + 1 if history else 1)
        history.append(reply)
        del history[:-20]
        st.rerun()
