"""Writy \u2014 Notion-inspired content forge, premium edition."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, cast

import httpx
import streamlit as st

BACKEND_URL = "http://localhost:8000"
INPUT_TAG_OPTIONS: dict[str, str] = {
    "work_progress": "Work & Progress",
    "learning_growth": "Learning & Growth",
    "build_in_public": "Building in Public",
    "teaching_sharing": "Teaching & Sharing",
    "thoughts_emotions": "Thoughts & Emotions",
}

st.set_page_config(
    page_title="Writy",
    page_icon=":material/edit_note:",
    layout="wide",
    initial_sidebar_state="expanded",
)


FONT_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Geist:wght@300;400;500;600;700&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&display=swap');
</style>
"""


# ── Inline SVG Icons (Eva-icon style, monochrome) ─────────────────────────

_EVA = {
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "edit": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 3l5 5L8 21H3v-5L16 3z"/></svg>',
    "edit-2": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.83 2.83 0 114 4L7.5 20.5 2 22l1.5-5.5L17 3z"/></svg>',
    "file-text": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
    "star": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>',
    "checkmark-circle-2": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="16 10 11 15 8 12"/></svg>',
    "globe-2": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 014 10 15.3 15.3 0 01-4 10 15.3 15.3 0 01-4-10 15.3 15.3 0 014-10z"/></svg>',
    "person": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>',
    "settings-2": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 11-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.09A1.65 1.65 0 009 19.4a1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 11-2.83-2.83l.06-.06A1.65 1.65 0 004.68 15a1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.09A1.65 1.65 0 004.6 9a1.65 1.65 0 00-.33-1.82l-.06-.06a2 2 0 112.83-2.83l.06.06A1.65 1.65 0 009 4.68a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.09a1.65 1.65 0 001 1.51 1.65 1.65 0 001.82-.33l.06-.06a2 2 0 112.83 2.83l-.06.06A1.65 1.65 0 0019.4 9a1.65 1.65 0 001.51 1H21a2 2 0 010 4h-.09a1.65 1.65 0 00-1.51 1z"/></svg>',
}

_ICON_SIZE = {"sm": 14, "md": 18, "lg": 22}


def _e(name: str, size: str = "sm") -> str:
    svg = _EVA.get(name, "")
    w = _ICON_SIZE.get(size, 14)
    return f'<span class="writy-icon" aria-hidden="true" style="width:{w}px;height:{w}px">{svg.replace("viewBox", f"width=\"{w}\" height=\"{w}\" viewBox")}</span>'


def inject_css() -> None:
    st.markdown(FONT_CSS, unsafe_allow_html=True)
    project_root = Path(__file__).resolve().parents[1]
    tokens = (project_root / "tokens.css").read_text(encoding="utf-8")
    theme = (Path(__file__).resolve().parent / "theme.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{tokens}\n{theme}</style>", unsafe_allow_html=True)


def step_indicator(active: str) -> None:
    steps = [
        ("onboarding", "voice"),
        ("interview", "capture"),
        ("review", "forge"),
        ("output", "publish"),
    ]
    parts: list[str] = []
    for i, (key, label) in enumerate(steps):
        if key == active:
            cls = "active"
        elif steps.index((key, label)) < next(
            (index for index, (step_key, _) in enumerate(steps) if step_key == active),
            -1,
        ):
            cls = "done"
        else:
            cls = ""
        current = ' aria-current="step"' if cls == "active" else ""
        parts.append(
            f'<div class="writy-step {cls}"{current}>'
            f'<span class="writy-stage-index">{i + 1}.0</span>{label}</div>'
        )
    st.markdown(
        f'<nav class="writy-steps" aria-label="writing workflow">'
        f'{"".join(parts)}</nav>',
        unsafe_allow_html=True,
    )


def get_user_id() -> int:
    return 1


def backend_get(endpoint: str, timeout: float = 30.0) -> dict[str, Any] | None:
    try:
        resp = httpx.get(f"{BACKEND_URL}{endpoint}", timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict):
            return data
        return None
    except httpx.TimeoutException:
        st.error(f"Backend timeout after {timeout}s on {endpoint}.")
        return None
    except httpx.HTTPStatusError:
        return None


def cached_backend_get(cache_key: str, endpoint: str) -> dict[str, Any] | None:
    key = f"backend_cache:{cache_key}"
    if key not in st.session_state:
        st.session_state[key] = backend_get(endpoint)
    return st.session_state[key]


def get_daily_session() -> dict[str, Any] | None:
    key = f"daily_session:{get_user_id()}:{date.today().isoformat()}"
    if key not in st.session_state:
        st.session_state[key] = backend_post(
            "/sessions/", params={"user_id": get_user_id()}
        )
    return st.session_state[key]


def backend_post(
    endpoint: str,
    data: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    timeout: float = 30.0,
) -> dict[str, Any] | None:
    try:
        resp = httpx.post(f"{BACKEND_URL}{endpoint}", json=data, params=params, timeout=timeout)
        resp.raise_for_status()
        json = resp.json()
        if isinstance(json, dict):
            return json
        return None
    except httpx.TimeoutException:
        st.error(f"Backend timeout after {timeout}s on {endpoint}.")
        return None
    except httpx.HTTPStatusError as e:
        st.error(f"Backend error: {e}")
        return None


def backend_patch(endpoint: str, data: dict[str, Any], timeout: float = 30.0) -> bool:
    try:
        resp = httpx.patch(f"{BACKEND_URL}{endpoint}", json=data, timeout=timeout)
        resp.raise_for_status()
        return True
    except httpx.TimeoutException:
        st.error(f"Backend timeout after {timeout}s on {endpoint}.")
        return False
    except httpx.HTTPStatusError as e:
        st.error(f"Backend error: {e}")
        return False


def backend_post_list(
    endpoint: str,
    data: dict[str, Any] | None = None,
    timeout: float = 30.0,
) -> list[dict[str, Any]] | None:
    try:
        resp = httpx.post(f"{BACKEND_URL}{endpoint}", json=data, timeout=timeout)
        resp.raise_for_status()
        json = resp.json()
        if isinstance(json, list):
            return cast("list[dict[str, Any]]", json)
        return None
    except httpx.TimeoutException:
        st.error(f"Backend timeout after {timeout}s on {endpoint}.")
        return None
    except httpx.HTTPStatusError as e:
        try:
            detail = e.response.json().get("detail", str(e))
            st.error(detail)
        except Exception:
            st.error(f"Backend error: {e}")
        return None


def page_header(icon_name: str, title: str) -> None:
    st.markdown(
        f'<div class="writy-page-head">{_e(icon_name, "md")}<h1>{title}</h1></div>',
        unsafe_allow_html=True,
    )


# ── Init State ──────────────────────────────────────────────────────────────

if "step" not in st.session_state:
    st.session_state.step = "interview"

user_id = get_user_id()
profile = cached_backend_get(f"profile:{user_id}", f"/voice_profile/{user_id}")
if not profile and st.session_state.step not in ("onboarding",):
    st.session_state.step = "onboarding"

# ── Sidebar ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:0.65rem;font-family:var(--font-display);font-size:1.7rem;color:var(--text);padding:0.3rem 0.65rem;margin-bottom:1rem">'
        f'{_e("edit", "md")} writy</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<div class="sidebar-section-title">workspace</div>', unsafe_allow_html=True)
    if st.button(
        "today’s capture",
        type="primary" if st.session_state.step == "interview" else "secondary",
        icon=":material/edit_note:",
        width="stretch",
    ):
        st.session_state.step = "interview"
        st.rerun()
    st.markdown('<div class="sidebar-section-title">your voice</div>', unsafe_allow_html=True)
    if st.button(
        "voice profile",
        type="primary" if st.session_state.step == "onboarding" else "secondary",
        icon=":material/record_voice_over:",
        width="stretch",
    ):
        st.session_state.step = "onboarding"
        st.rerun()
    if st.button(
        "settings",
        type="primary" if st.session_state.step == "settings" else "secondary",
        icon=":material/tune:",
        width="stretch",
    ):
        st.session_state.step = "settings"
        st.rerun()
    st.markdown("---")
    notion_config = cached_backend_get(
        f"notion:{user_id}", f"/notion-config/{user_id}"
    )
    connected = bool(notion_config and notion_config.get("notion_token"))
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:0.5rem;padding:0.5rem 0.65rem;font-size:0.8rem;color:var(--text-tertiary)">'
        f'{_e("globe-2", "sm")} archive {"connected" if connected else "not connected"}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div style="display:flex;align-items:center;gap:0.5rem;padding:0.5rem 0.65rem;font-size:0.8rem;color:var(--text-tertiary)">'
        f'{_e("person", "sm")} voice {"ready" if profile else "not set"}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div style="margin-top:2rem;padding:0.3rem 0.65rem;font-size:0.6875rem;color:var(--text-muted);font-family:var(--font-mono)">'
        f'writing system</div>',
        unsafe_allow_html=True,
    )


# ── Pages ───────────────────────────────────────────────────────────────────


def show_onboarding() -> None:
    inject_css()
    step_indicator("onboarding")
    page_header("edit-2", "make it sound like you")
    st.markdown(
        "A few details help each draft keep your cadence, vocabulary, and point of view.",
    )

    existing = profile or {}

    with st.form("voice_profile"):
        col1, col2 = st.columns(2)
        with col1:
            writing_style = st.text_input(
                "writing style",
                placeholder="e.g. casual, technical, storytelling\u2026",
                value=existing.get("writing_style", ""),
                autocomplete="off",
            )
        with col2:
            emoji_options = ["Never", "Sparingly", "Freely"]
            saved_emoji = existing.get("use_emojis", "Sparingly")
            use_emojis = st.selectbox(
                "emoji use",
                emoji_options,
                index=emoji_options.index(saved_emoji) if saved_emoji in emoji_options else 1,
            )
        primary_audience = st.text_input(
            "who you write for",
            placeholder="e.g. developers, founders, creators\u2026",
            value=existing.get("primary_audience", ""),
            autocomplete="off",
        )
        topics = st.text_input(
            "topics you return to",
            placeholder="e.g. AI, startups, writing\u2026",
            value=existing.get("topics", ""),
            autocomplete="off",
        )
        structure_options = ["Short punchy sentences", "Longer flowing prose"]
        saved_structure = existing.get("sentence_structure", "Short punchy sentences")
        sentence_structure = st.selectbox(
            "sentence rhythm",
            structure_options,
            index=structure_options.index(saved_structure) if saved_structure in structure_options else 0,
        )
        tone_sample_text = st.text_area(
            "a sample of your writing",
            value=existing.get("tone_sample_text", "") or existing.get("past_posts", ""),
            height=180,
            placeholder="Paste something you\u2019ve written before \u2014 Writy learns your tone from this\u2026",
        )
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button(
                "save voice profile", width="stretch", type="primary"
            )
        with col2:
            skip = st.form_submit_button("do this later", width="stretch")
        if submitted:
            saved_profile = backend_post(
                "/voice_profile/",
                data={
                    "user_id": user_id,
                    "writing_style": writing_style,
                    "use_emojis": use_emojis,
                    "primary_audience": primary_audience,
                    "topics": topics,
                    "sentence_structure": sentence_structure,
                    "tone_sample_text": tone_sample_text,
                },
            )
            if saved_profile:
                st.session_state[f"backend_cache:profile:{user_id}"] = saved_profile
                st.session_state.step = "interview"
                st.rerun()
        if skip:
            st.session_state.step = "interview"
            st.rerun()


def show_interview() -> None:
    inject_css()
    step_indicator("interview")

    db_session = get_daily_session()
    if not db_session:
        return

    today = date.today()
    page_header("file-text", "put the day into words")
    st.markdown(
        f'<div class="writy-step-header"><div class="writy-step-copy">'
        f'<p>Raw notes are the source. Write freely; shape them after.</p>'
        f'</div><time class="writy-step-date">{today.strftime("%A · %b %d, %Y")}</time></div>',
        unsafe_allow_html=True,
    )

    universal_text = st.text_area(
        "today’s raw notes",
        value=db_session.get("universal_capture") or db_session.get("raw_text") or "",
        height=360,
        placeholder="A meeting that changed your mind. Something you shipped. A question that stayed with you…",
        help="Fragments, decisions, lessons, and unfinished thoughts all belong here.",
        key=f"capture_editor_{db_session['id']}",
    )

    if universal_text:
        words = len(universal_text.split())
        chars = len(universal_text)
        mins = max(1, words // 200) if words else 0
        _stats = (
            f'<span class="writy-stat"><strong>{words}</strong> words</span>'
            f'<span class="writy-stat"><strong>{chars}</strong> characters</span>'
            f'<span class="writy-stat"><strong>{mins} min</strong> read</span>'
        )
        st.markdown(
            f'<div class="writy-stat-row" aria-live="polite">{_stats}</div>',
            unsafe_allow_html=True,
        )

    saved_at = st.session_state.get("draft_saved_for")
    if saved_at == db_session["id"]:
        st.caption("draft saved")

    col1, col2 = st.columns([1, 1.4], gap="small")
    with col1:
        save_draft = st.button(
            "save draft",
            icon=":material/bookmark:",
            width="stretch",
            key="save_capture_draft",
        )
    with col2:
        forge = st.button(
            "continue to forge",
            icon=":material/arrow_forward:",
            width="stretch",
            type="primary",
            key="continue_to_forge",
        )

    if save_draft or forge:
        saved = backend_patch(
            f"/sessions/{db_session['id']}",
            data={
                "universal_capture": universal_text,
                "raw_text": universal_text,
            },
        )
        if saved:
            db_session["universal_capture"] = universal_text
            db_session["raw_text"] = universal_text
            st.session_state[
                f"daily_session:{user_id}:{today.isoformat()}"
            ] = db_session
            st.session_state.draft_saved_for = db_session["id"]
        if saved and forge:
            st.session_state.step = "review"
            st.rerun()


def show_review() -> None:
    inject_css()
    step_indicator("review")

    db_session = get_daily_session()
    if not db_session:
        return

    page_header("star", "shape the first draft")
    st.markdown(
        "Choose where the ideas should go. You can tune the model and voice before generation."
    )

    editor_col, controls_col = st.columns([1.55, 1], gap="large")
    with editor_col:
        st.markdown(
            '<div class="writy-section-label">source notes</div>',
            unsafe_allow_html=True,
        )
        universal_text = st.text_area(
            "refine your source notes",
            value=db_session.get("universal_capture")
            or db_session.get("raw_text")
            or "",
            height=360,
            placeholder="Keep the details only you know. The model should not invent what isn’t here.",
            key=f"refine_source_{db_session['id']}",
        )
        source_words = len(universal_text.split())
        st.caption(f"{source_words} source words · your notes stay the source of truth")

    with controls_col:
        st.markdown(
            '<div class="writy-section-label">destinations</div>',
            unsafe_allow_html=True,
        )
        selected_tags = st.multiselect(
            "Choose the themes in these notes",
            list(INPUT_TAG_OPTIONS.keys()),
            default=list(INPUT_TAG_OPTIONS.keys()),
            format_func=lambda key: INPUT_TAG_OPTIONS[key],
        )
        content_types = st.multiselect(
            "Make drafts for",
            ["LinkedIn Post", "Twitter Thread", "Blog Article", "YouTube Script"],
            default=["LinkedIn Post"],
        )

        with st.expander("model and voice controls"):
            model_options = {
                "groq": [
                    "openai/gpt-oss-120b",
                    "llama-3.1-405b-instruct",
                    "gemma-7b-it",
                    "gemma2-9b-it",
                ],
                "cohere": [
                    "command-a-03-2025",
                    "command-r-plus-08-2024",
                    "command-r-08-2024",
                    "command-r7b-12-2024",
                ],
            }
            selected_provider = st.selectbox("provider", ["groq", "cohere"])
            selected_model = st.selectbox(
                "model",
                ["use provider default", "custom model"] + model_options[selected_provider],
            )
            if selected_model == "custom model":
                selected_model = st.text_input(
                    "custom model name",
                    placeholder=model_options[selected_provider][0],
                    autocomplete="off",
                )
            elif selected_model == "use provider default":
                selected_model = (
                    "openai/gpt-oss-120b"
                    if selected_provider == "groq"
                    else "command-a-03-2025"
                )

            apply_linkedin_framework = st.checkbox(
                "Use the LinkedIn structure", value=False
            )
            has_tone_sample = bool(
                profile
                and (
                    profile.get("tone_sample_text")
                    or profile.get("past_posts")
                )
            )
            apply_saved_tone = st.checkbox(
                "Match my saved writing sample",
                value=has_tone_sample,
                disabled=not has_tone_sample,
                help=(
                    "Add a writing sample in your voice profile to enable this."
                    if not has_tone_sample
                    else None
                ),
            )

    if st.button(
        "generate drafts",
        icon=":material/auto_awesome:",
        width="stretch",
        type="primary",
        key="generate_drafts",
    ):
        if not selected_tags or not content_types:
            st.error("Choose at least one theme and one destination to continue.")
            return
        if not selected_model.strip():
            st.error("Enter a model name or choose one from the list.")
            return
        with st.spinner("Forging your content\u2026"):
            saved = backend_patch(
                f"/sessions/{db_session['id']}",
                data={
                    "universal_capture": universal_text,
                    "raw_text": universal_text,
                },
            )
            if not saved:
                return
            db_session["universal_capture"] = universal_text
            db_session["raw_text"] = universal_text
            st.session_state[
                f"daily_session:{user_id}:{date.today().isoformat()}"
            ] = db_session
            result = backend_post_list(
                f"/generate/{db_session['id']}", timeout=180.0,
                data={
                    "content_types": content_types,
                    "apply_linkedin_framework": apply_linkedin_framework,
                    "apply_saved_tone": apply_saved_tone,
                    "selected_input_tags": selected_tags,
                    "provider": selected_provider,
                    "model": selected_model,
                },
            )
            if result:
                st.session_state.generated_content = result
                st.session_state.step = "output"
                st.rerun()
            else:
                st.error("No drafts were returned. Check the backend response and try again.")


def show_output() -> None:
    inject_css()
    step_indicator("output")
    page_header("checkmark-circle-2", "drafts, ready to refine")
    st.markdown(
        "Review each version, copy the text, or send a finished draft to your archive."
    )

    for index, content in enumerate(st.session_state.generated_content, start=1):
        ct = content["content_type"]
        with st.container(border=True):
            st.markdown(
                f'<div class="writy-micro-label">draft {index:02d} · {ct.lower()}</div>',
                unsafe_allow_html=True,
            )
            if content.get("title"):
                st.markdown(f"### {content['title']}")
            st.markdown(content["content_body"])

            with st.expander("copy or download the plain text"):
                st.code(content["content_body"], language=None, wrap_lines=True)

            action_col, archive_col, edit_col = st.columns(
                [1, 1.2, 1], gap="small"
            )
            with action_col:
                st.download_button(
                    "download draft",
                    data=content["content_body"],
                    file_name=f"writy-{ct.lower().replace(' ', '-')}.txt",
                    mime="text/plain",
                    key=f"download_{content['id']}",
                    width="stretch",
                    icon=":material/download:",
                )
            with archive_col:
                if content.get("notion_page_id"):
                    st.markdown(
                        f"[open in notion](https://www.notion.so/{content['notion_page_id']})"
                    )
                elif st.button(
                    "save to notion",
                    key=f"notion_{content['id']}",
                    width="stretch",
                    icon=":material/archive:",
                ):
                    result = backend_post(
                        f"/sync/{content['id']}", timeout=90.0
                    )
                    if result and result.get("status") == "success":
                        content["notion_page_id"] = result.get("page_id")
                        st.rerun()
                    else:
                        st.error((result or {}).get("message", "Notion could not save this draft. Check the connection in settings and try again."))
            with edit_col:
                if st.button(
                    "refine source",
                    key=f"refine_{content['id']}",
                    width="stretch",
                    icon=":material/edit:",
                ):
                    st.session_state.step = "review"
                    st.rerun()

    st.markdown(
        '<div class="writy-section-label">next session</div>',
        unsafe_allow_html=True,
    )
    if st.button(
        "return to today’s notes",
        width="stretch",
        icon=":material/arrow_back:",
    ):
        st.session_state.step = "interview"
        st.rerun()


def show_settings() -> None:
    inject_css()
    step_indicator("settings")
    page_header("settings-2", "where drafts go")
    st.markdown("Connect an archive to keep the work you publish.")

    config = cached_backend_get(f"notion:{user_id}", f"/notion-config/{user_id}")
    token_val = config.get("notion_token") if config else ""
    db_val = config.get("database_id") if config else ""

    with st.form("notion_config"):
        token = st.text_input("notion integration token", type="password", value=token_val)
        database_id = st.text_input(
            "archive database id", value=db_val, autocomplete="off"
        )
        if st.form_submit_button(
            "save archive connection", width="stretch", type="primary"
        ):
            saved_config = backend_post(
                "/notion-config/",
                data={
                    "user_id": user_id,
                    "notion_token": token,
                    "database_id": database_id,
                },
            )
            if saved_config:
                st.session_state[f"backend_cache:notion:{user_id}"] = saved_config
                st.caption("archive connection saved")

    st.markdown('<div class="writy-section-label">new archive</div>', unsafe_allow_html=True)
    st.markdown("Create a database inside a Notion page you already own.")
    with st.form("create_db"):
        page_id = st.text_input("parent page id", autocomplete="off")
        if st.form_submit_button(
            "create archive database", width="stretch"
        ):
            if page_id:
                res = backend_post(
                    f"/notion-config/{user_id}/create_database",
                    data={"page_id": page_id},
                )
                if res and res.get("id"):
                    st.session_state[f"backend_cache:notion:{user_id}"] = {
                        "notion_token": token_val,
                        "database_id": res["id"],
                    }
                    st.caption("archive database created")
                else:
                    st.error(
                        f"Notion could not create the archive. Verify the parent page id and integration access. Details: {res}"
                    )


# ── Router ──────────────────────────────────────────────────────────────────

if st.session_state.step == "onboarding":
    show_onboarding()
elif st.session_state.step == "interview":
    show_interview()
elif st.session_state.step == "review":
    show_review()
elif st.session_state.step == "output":
    show_output()
elif st.session_state.step == "settings":
    show_settings()

st.markdown(
    '<footer class="writy-footer">'
    '<p class="writy-footer-line">notes become work worth sharing.</p>'
    '<div class="writy-footer-meta"><span>writy · writing system</span>'
    '<span>capture → shape → publish</span></div>'
    '</footer>',
    unsafe_allow_html=True,
)
