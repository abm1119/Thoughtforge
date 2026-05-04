import streamlit as st
import httpx
from datetime import date

# Configuration
BACKEND_URL = "http://localhost:8000"
INPUT_TAG_OPTIONS = {
    "work_progress": "Work & Progress",
    "learning_growth": "Learning & Growth",
    "build_in_public": "Building in Public",
    "teaching_sharing": "Teaching & Sharing",
    "thoughts_emotions": "Thoughts & Emotions",
}

st.set_page_config(page_title="Post Mkr", page_icon="⚒️", layout="centered")


# Helper functions
def get_user_id():
    # Placeholder: In a real app, this would come from authentication
    return 1


def backend_request(method, endpoint, data=None, params=None, timeout: float = 30.0):
    url = f"{BACKEND_URL}{endpoint}"
    try:
        if method == "GET":
            response = httpx.get(url, params=params, timeout=timeout)
        elif method == "POST":
            response = httpx.post(url, json=data, params=params, timeout=timeout)
        elif method == "PATCH":
            response = httpx.patch(url, json=data, params=params, timeout=timeout)

        response.raise_for_status()
        return response.json()
    except httpx.TimeoutException:
        st.error(
            f"Backend timeout after {timeout}s on {endpoint}. "
            "Try again, or increase timeout for long-running actions."
        )
        return None
    except Exception as e:
        st.error(f"Backend error: {e}")
        return None


# App State
if "step" not in st.session_state:
    st.session_state.step = "interview"  # Default

# Check for profile
user_id = get_user_id()
profile = backend_request("GET", f"/voice_profile/{user_id}")
if not profile and st.session_state.step != "onboarding":
    st.session_state.step = "onboarding"

# --- Sidebar ---
with st.sidebar:
    st.title("Post Mkr")
    if st.button("Post Mkr"):
        st.session_state.step = "interview"
        st.rerun()
    if st.button("Voice Profile"):
        st.session_state.step = "onboarding"
        st.rerun()
    if st.button("Notion Settings"):
        st.session_state.step = "settings"
        st.rerun()


# --- Settings ---
def show_settings():
    st.title("Settings")
    st.subheader("Notion Integration")
    st.write("Connect ThoughtForge to your Notion workspace to archive your journey.")

    user_id = get_user_id()
    config = backend_request("GET", f"/notion-config/{user_id}")
    token_val = config.get("notion_token") if config else ""
    db_val = config.get("database_id") if config else ""

    with st.form("notion_config"):
        token = st.text_input("Notion API Token", type="password", value=token_val)
        database_id = st.text_input("Notion Database ID", value=db_val)
        submitted = st.form_submit_button("Save Configuration")
        if submitted:
            config_data = {
                "user_id": user_id,
                "notion_token": token,
                "database_id": database_id,
            }
            res = backend_request("POST", "/notion-config/", data=config_data)
            if res:
                st.success("Notion configuration saved!")

    st.markdown("---")
    st.subheader("Create or update archive database")
    st.write(
        "If you don't yet have a database, provide a parent page ID and click the button below."
    )
    with st.form("create_db"):
        page_id = st.text_input("Parent Page ID")
        create_db = st.form_submit_button("Create Database")
        if create_db and page_id:
            res = backend_request(
                "POST",
                f"/notion-config/{user_id}/create_database",
                data={"page_id": page_id},
            )
            if res and res.get("id"):
                st.success("Database created! ID: " + res["id"])
                # optionally update the database_id field in the form
                # we could refresh config on next render
            else:
                st.error("Failed to create database: " + str(res))


# --- Onboarding / Voice Profile ---
def show_onboarding():
    st.title("Welcome to ThoughtForge")
    st.subheader("Let's set up your writing voice profile")
    user_id = get_user_id()
    existing = backend_request("GET", f"/voice_profile/{user_id}") or {}

    with st.form("voice_profile"):
        writing_style = st.text_input(
            "How would you describe your writing style?",
            placeholder="e.g. casual, technical, storytelling",
            value=existing.get("writing_style", ""),
        )
        emoji_options = ["Never", "Sparingly", "Freely"]
        saved_emoji = existing.get("use_emojis", "Sparingly")
        use_emojis = st.selectbox(
            "Do you use emojis?",
            emoji_options,
            index=emoji_options.index(saved_emoji) if saved_emoji in emoji_options else 1,
        )
        primary_audience = st.text_input(
            "Who is your primary audience?",
            placeholder="e.g. developers, founders",
            value=existing.get("primary_audience", ""),
        )
        topics = st.text_area(
            "What topics do you want to be known for?",
            value=existing.get("topics", ""),
        )
        structure_options = ["Short punchy sentences", "Longer flowing prose"]
        saved_structure = existing.get("sentence_structure", "Short punchy sentences")
        sentence_structure = st.selectbox(
            "Preferred sentence structure?",
            structure_options,
            index=structure_options.index(saved_structure)
            if saved_structure in structure_options
            else 0,
        )
        tone_sample_text = st.text_area(
            "Tone sample text (paste previous LinkedIn post or any personal writing)",
            value=existing.get("tone_sample_text", "") or existing.get("past_posts", ""),
            height=180,
            help="Saved in your profile and used to match your writing tone.",
        )

        submitted = st.form_submit_button("Save Profile")
        if submitted:
            profile_data = {
                "user_id": user_id,
                "writing_style": writing_style,
                "use_emojis": use_emojis,
                "primary_audience": primary_audience,
                "topics": topics,
                "sentence_structure": sentence_structure,
                "tone_sample_text": tone_sample_text,
            }
            res = backend_request("POST", "/voice_profile/", data=profile_data)
            if res:
                st.success("Profile saved!")
                st.session_state.step = "interview"
                st.rerun()

# --- Post Mkr ---
def show_interview():
    user_id = get_user_id()
    db_session = backend_request("POST", "/sessions/", params={"user_id": user_id})
    if not db_session:
        return

    st.title("Post Maker")
    st.write(f"Reflecting on {date.today().strftime('%A, %b %d')}")
    st.subheader("Universal Daily Capture")
    st.caption(
        "Write everything in one place: work updates, learnings, raw thoughts, and what you want to post."
    )

    universal_text = st.text_area(
        "Your full daily text",
        value=db_session.get("universal_capture") or db_session.get("raw_text") or "",
        height=320,
        placeholder="Paste your raw notes, thoughts, and draft lines for today's post...",
    )

    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Save"):
            payload = {
                "universal_capture": universal_text,
                "raw_text": universal_text,
            }
            backend_request("PATCH", f"/sessions/{db_session['id']}", data=payload)
            st.success("Saved")

    with col2:
        if st.button("Save & Review"):
            payload = {
                "universal_capture": universal_text,
                "raw_text": universal_text,
            }
            backend_request("PATCH", f"/sessions/{db_session['id']}", data=payload)
            st.session_state.step = "review"
            st.rerun()

# --- Review & Generate ---
def show_review():
    user_id = get_user_id()
    db_session = backend_request("POST", "/sessions/", params={"user_id": user_id})
    if not db_session:
        return

    st.title("Universal Input Review")
    universal_text = st.text_area(
        "Universal Daily Capture (single draft input)",
        value=db_session.get("universal_capture") or db_session.get("raw_text") or "",
        height=260,
        help="Only this input is sent to the LLM.",
    )

    st.divider()
    st.subheader("Toggle Input Tags")
    st.caption(
        "Select which tags should guide the LLM. Only selected tags will be applied."
    )
    selected_tags = st.multiselect(
        "Active tags",
        list(INPUT_TAG_OPTIONS.keys()),
        default=list(INPUT_TAG_OPTIONS.keys()),
        format_func=lambda k: INPUT_TAG_OPTIONS[k],
    )

    st.divider()
    st.subheader("AI Model Selection")
    st.caption("Choose your preferred AI provider and model for content generation.")
    
    # Provider selection
    provider_options = ["groq", "cohere"]
    selected_provider = st.selectbox(
        "AI Provider",
        provider_options,
        index=0,  # Default to Groq
        help="Select which AI provider to use for content generation."
    )
    
    # Model selection based on provider
    model_options = {
        "groq": [
            "openai/gpt-oss-120b",
            "llama-3.1-405b-instruct",
            "gemma-7b-it",
            "gemma2-9b-it"
        ],
        "cohere": [
            "command-a-03-2025",
            "command-r-plus-08-2024",
            "command-r-08-2024",
            "command-r7b-12-2024"
        ]
    }
    
    selected_model = st.selectbox(
        "Model",
        ["Custom..."] + model_options[selected_provider],
        index=0,  # Default to first model
        help=f"Available models for {selected_provider.upper()} provider. Select 'Custom...' to enter your own model name."
    )
    
    # Custom model input
    if selected_model == "Custom...":
        custom_model = st.text_input(
            "Enter custom model name",
            placeholder=f"e.g., {model_options[selected_provider][0]}",
            help="Enter the exact model name as provided by the AI provider."
        )
        selected_model = custom_model if custom_model else model_options[selected_provider][0]

    st.divider()
    st.subheader("Generate Content")
    content_types = st.multiselect(
        "Select platforms",
        ["LinkedIn Post", "Twitter Thread", "Blog Article", "YouTube Script"],
        default=["LinkedIn Post"],
    )
    apply_linkedin_framework = st.checkbox(
        "Apply LinkedIn consistency framework (optional)",
        value=False,
        help="Uses a Hook -> Body (2-3 Day Rule) -> CTA structure for LinkedIn posts.",
    )
    apply_saved_tone = st.checkbox(
        "Apply saved tone sample",
        value=True,
        help="Uses your saved tone sample text as voice reference when polishing.",
    )

    if st.button("Generate"):
        if not selected_tags:
            st.error("Select at least one input tag before generating.")
            return
        with st.spinner("Forging your content..."):
            backend_request(
                "PATCH",
                f"/sessions/{db_session['id']}",
                data={"universal_capture": universal_text, "raw_text": universal_text},
            )
            payload = {
                "content_types": content_types,
                "apply_linkedin_framework": apply_linkedin_framework,
                "apply_saved_tone": apply_saved_tone,
                "selected_input_tags": selected_tags,
                "provider": selected_provider,
                "model": selected_model,
            }
            res = backend_request(
                "POST", f"/generate/{db_session['id']}", data=payload, timeout=180.0
            )
            if res:
                st.session_state.generated_content = res
                st.session_state.step = "output"
                st.rerun()

# --- Output Display ---
def show_output():
    st.title("Your Forged Content")

    for content in st.session_state.generated_content:
        with st.container(border=True):
            st.subheader(content["content_type"])
            if content.get("title"):
                st.markdown(f"**Title:** {content['title']}")
            st.write(content["content_body"])
            # notion link if synced
            if content.get("notion_page_id"):
                link = f"https://www.notion.so/{content['notion_page_id']}"
                st.markdown(f"[View in Notion]({link})")
            col1, col2 = st.columns(2)
            with col1:
                st.button(
                    f"Copy {content['content_type']}", key=f"copy_{content['id']}"
                )
            with col2:
                if st.button(f"Sync to Notion", key=f"notion_{content['id']}"):
                    res = backend_request("POST", f"/sync/{content['id']}", timeout=90.0)
                    if res and res.get("status") == "success":
                        st.success("Synced to Notion!")
                        # update local state so link can be shown
                        content["notion_page_id"] = res.get("page_id")
                    else:
                        if res:
                            msg = res.get("message", str(res))
                            st.error(f"Sync failed: {msg}")
                            if res.get("details"):
                                st.text(str(res.get("details")))
                        else:
                            st.error("Sync failed: unknown error")

    if st.button("Start New Session"):
        st.session_state.step = "interview"
        st.rerun()


# --- Main App Logic ---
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


