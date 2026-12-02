import time
import json
import requests
import streamlit as st
import logging


# ==================================================
# CONFIGURATION
# ==================================================

API_URL = "http://127.0.0.1:8000/api/blog"
AUTH_API_URL = "http://127.0.0.1:8000/api/auth"

st.set_page_config(
    page_title="AI Blog Generator",
    page_icon="✍️",
    layout="wide"
)


# ==================================================
# SESSION STATE
# ==================================================

DEFAULTS = {
    # Authentication
    "access_token": None,
    "authenticated": False,
    "user": None,
    "auth_mode": "Login",
    "auth_error": None,
    "auth_success": None,
    "thread_id": None,

    # Human review
    "review_plan": None,
    "review_submitted": False,
    "edit_mode": False,

    # Workflow progress
    "completed_stages": [],
    "current_stage": None,

    # Blog content
    "draft_blog": None,
    "generated_blog": None,

    # Draft and critique status
    "sections_prepared": False,
    "draft_preparing": False,
    "critique_started": False,
    "critique_score": None,
    "critique_completed": False,

    # Application status
    "error": None,
    "generation_notice": None,
    "new_blog_pending": False,
    "generation_started": False,
    "workflow_waiting_for_review": False,
    "router_needs_research": None,
    "researched_urls": [],

    # Individual section generation progress
    "section_tasks": [],
    "section_progress": {},

    "scroll_to_progress": False,

    # Markdown Assistant
    "chat_documents": [],
    "selected_chat_file_id": None,
    "chat_messages": [],
    "chat_documents_loaded": False,
    "chat_error": None,

    # Persistent conversations
    "chat_conversations": {},
    "chat_messages_by_file": {},

    "pending_chat_jobs": {},
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# CUSTOM CSS
# ==================================================


st.markdown("""
<style>

/* =========================================
   GENERAL PAGE STYLING
========================================= */

.stApp,
[data-testid="stAppViewContainer"] {
    background-color: #FFFBF5 !important;
}

.block-container {
    max-width: 1400px;
    width: 95%;
    padding-top: 2rem !important;
    padding-bottom: 3rem !important;
}

/* Hide Streamlit header and toolbar */
header[data-testid="stHeader"] {
    display: none !important;
}

div[data-testid="stToolbar"],
div[data-testid="stDecoration"] {
    display: none !important;
}

/* Main title */
.stApp h1 {
    color: #7C2D12 !important;
    text-align: center;
    font-size: 40px;
    font-weight: 800;
    margin-bottom: 8px;
}

/* Subtitle */
[data-testid="stCaptionContainer"] {
    color: #57534E !important;
    font-size: 15px;
}

/* Section headings */
.stApp h2,
.stApp h3 {
    color: #7C2D12 !important;
    font-weight: 750;
}

.stApp h2 {
    font-size: 26px;
}

.stApp h3 {
    font-size: 23px;
}

/* Normal text */
.stApp p,
.stApp label,
.stApp .stMarkdown {
    color: #292524;
}

/* =========================================
   USER EMAIL - TOP LEFT
========================================= */

div[data-testid="stColumn"]:has(a[href^="mailto:"]) {
    position: fixed !important;
    top: 15px !important;
    left: 5px !important;
    width: auto !important;
    z-index: 99999 !important;
}

div[data-testid="stColumn"]:has(a[href^="mailto:"])
div[data-testid="stMarkdownContainer"] {
    text-align: left !important;
}

/* =========================================
   MY BLOGS DROPDOWN - TOP RIGHT
========================================= */

.st-key-my_blogs_header {
    position: fixed !important;
    top: 15px !important;
    right: 125px !important;
    width: auto !important;
    z-index: 99999 !important;
}

/* My Blogs trigger */
.st-key-my_blogs_header div[data-testid="stPopover"] > button {
    width: auto !important;
    min-width: 120px !important;
    height: 40px !important;
    min-height: 40px !important;
    padding: 8px 14px !important;
    border-radius: 8px !important;
    background: #C2410C !important;
    color: #FFFFFF !important;
    border: none !important;
    font-size: 14px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
}

.st-key-my_blogs_header div[data-testid="stPopover"] > button:hover {
    background: #9A3412 !important;
}

/* My Blogs dropdown panel */
.st-key-my_blogs_header div[data-testid="stPopoverBody"] {
    width: 360px !important;
    min-width: 320px !important;
    max-width: 90vw !important;
    max-height: 70vh !important;
    overflow-y: auto !important;
    background: #FFFBF5 !important;
    border: 1px solid #E7D8CB !important;
    border-radius: 12px !important;
    box-shadow: 0 8px 28px rgba(41, 37, 36, 0.18) !important;
}

/* My Blogs dropdown text */
.st-key-my_blogs_header
div[data-testid="stPopoverBody"] p,
.st-key-my_blogs_header
div[data-testid="stPopoverBody"] h1,
.st-key-my_blogs_header
div[data-testid="stPopoverBody"] h2,
.st-key-my_blogs_header
div[data-testid="stPopoverBody"] h3 {
    color: #292524 !important;
}

/* =========================================
   LOGOUT BUTTON - TOP RIGHT
========================================= */

.st-key-logout_header {
    position: fixed !important;
    top: 15px !important;
    right: 15px !important;
    width: auto !important;
    z-index: 99999 !important;
}

.st-key-logout_header div[data-testid="stButton"] {
    width: auto !important;
}

.st-key-logout_header button {
    width: auto !important;
    min-width: 85px !important;
    height: 40px !important;
    min-height: 40px !important;
    padding: 8px 18px !important;
    margin: 0 !important;
}

/* =========================================
   TEXT INPUTS
========================================= */

div[data-testid="stTextInput"] input {
    background-color: #FFFFFF !important;
    color: #000000 !important;
    border: 1px solid #D6BBA9 !important;
    border-radius: 8px !important;
    height: 48px !important;
    font-size: 15px !important;
}

div[data-testid="stTextInput"] input::placeholder {
    color: #78716C !important;
    opacity: 1 !important;
}

div[data-testid="stTextInput"] input:focus {
    border-color: #EA580C !important;
    box-shadow: 0 0 0 1px #EA580C !important;
}

/* Text area */
div[data-testid="stTextArea"] textarea {
    background-color: #FFFFFF !important;
    color: #000000 !important;
    border: 1px solid #D6BBA9 !important;
    border-radius: 8px !important;
}

/* Number input */
div[data-testid="stNumberInput"] input {
    background-color: #FFFFFF !important;
    color: #000000 !important;
}

/* =========================================
   BUTTONS
========================================= */

div[data-testid="stButton"] button,
div[data-testid="stDownloadButton"] button {
    width: 100%;
    min-height: 48px;
    background-color: #C2410C !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 8px !important;
    font-size: 15px;
    font-weight: 600;
}

div[data-testid="stButton"] button:hover,
div[data-testid="stDownloadButton"] button:hover {
    background-color: #9A3412 !important;
    color: #FFFFFF !important;
}

/* Disabled buttons */
div[data-testid="stButton"] button:disabled {
    background-color: #D6A17F !important;
    color: #FFFFFF !important;
    opacity: 0.8;
}

/* =========================================
   DIVIDERS AND EXPANDERS
========================================= */

hr {
    margin-top: 15px;
    margin-bottom: 15px;
    border-color: #E7D8CB !important;
}

div[data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E7D8CB !important;
    border-radius: 10px !important;
}

/* =========================================
   CONTENT BOXES AND PROGRESS DASHBOARD
========================================= */

div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E7D8CB !important;
    border-radius: 12px !important;
    padding: 12px !important;
}

/* Status messages */
div[data-testid="stAlert"] {
    border-radius: 9px !important;
    border: 1px solid #E7D8CB !important;
}

/* Success */
div[data-testid="stAlert"][kind="success"] {
    background-color: #F0FDF4 !important;
}

/* Information */
div[data-testid="stAlert"][kind="info"] {
    background-color: #FFF7ED !important;
}

/* Warning */
div[data-testid="stAlert"][kind="warning"] {
    background-color: #FFFBEB !important;
}

/* =========================================
   MARKDOWN ASSISTANT - FLOATING POPOVER
========================================= */

/* Only position the Markdown Assistant popover */
.st-key-markdown_assistant div[data-testid="stPopover"] {
    position: fixed !important;
    right: 20px !important;
    bottom: 24px !important;
    left: auto !important;
    top: auto !important;
    width: auto !important;
    z-index: 99999 !important;
}

/* Floating circular trigger */
.st-key-markdown_assistant div[data-testid="stPopover"] > button {
    width: 60px !important;
    height: 60px !important;
    min-width: 60px !important;
    min-height: 60px !important;
    max-width: 60px !important;
    max-height: 60px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    background: #7C2D12 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
    box-shadow: 0 4px 16px rgba(124, 45, 18, 0.28) !important;
    font-size: 25px !important;
    overflow: hidden !important;
}

/* Center the robot icon */
.st-key-markdown_assistant
div[data-testid="stPopover"] > button p {
    font-size: 30px !important;
    color: #FFFFFF !important;
    line-height: 1 !important;
    margin: 0 !important;
}

/* Hover */
.st-key-markdown_assistant
div[data-testid="stPopover"] > button:hover {
    background: #9A3412 !important;
    transform: translateY(-2px);
}

/* Chat panel */
.st-key-markdown_assistant div[data-testid="stPopoverBody"] {
    width: 800px !important;
    min-width: 800px !important;
    max-width: 90vw !important;
    height: 600px !important;
    min-height: 600px !important;
    max-height: 85vh !important;
    overflow-y: auto !important;
    background: #FFFBF5 !important;
    border: 1px solid #E7D8CB !important;
    border-radius: 14px !important;
    box-shadow: 0 8px 28px rgba(41, 37, 36, 0.18) !important;
}

/* Chat panel text */
.st-key-markdown_assistant
div[data-testid="stPopoverBody"] p,
.st-key-markdown_assistant
div[data-testid="stPopoverBody"] li,
.st-key-markdown_assistant
div[data-testid="stPopoverBody"] span {
    color: #292524 !important;
}

/* Chat panel headings */
.st-key-markdown_assistant
div[data-testid="stPopoverBody"] h1,
.st-key-markdown_assistant
div[data-testid="stPopoverBody"] h2,
.st-key-markdown_assistant
div[data-testid="stPopoverBody"] h3 {
    color: #7C2D12 !important;
}

/* Markdown Assistant heading */
.markdown-assistant-heading {
    color: #7C2D12 !important;
    font-size: 19px;
    font-weight: 750;
    margin-bottom: 2px;
}

.markdown-assistant-subtitle {
    color: #78716C !important;
    font-size: 12px;
    margin-bottom: 12px;
}

/* =========================================
   RESPONSIVE ADJUSTMENTS
========================================= */

@media (max-width: 768px) {

    .st-key-my_blogs_header {
        right: 105px !important;
    }

    .st-key-my_blogs_header
    div[data-testid="stPopoverBody"] {
        width: 300px !important;
        min-width: 280px !important;
    }

    .st-key-markdown_assistant
    div[data-testid="stPopoverBody"] {
        width: 90vw !important;
        min-width: 90vw !important;
        max-width: 90vw !important;
        height: 70vh !important;
    }
}


/* My Blogs button */
.st-key-my_blogs_header div[data-testid="stPopover"] > button {
    background: #DDB99E !important;
    color: #FFFFFF !important;
}

/* My Blogs hover */
.st-key-my_blogs_header div[data-testid="stPopover"] > button:hover {
    background: #CFA582 !important;
    color: #FFFFFF !important;
}

/* Logout button */
.st-key-logout_header button {
    background: #C2410C !important;
    color: #FFFFFF !important;
}

/* Logout hover */
.st-key-logout_header button:hover {
    background: #9A3412 !important;
    color: #FFFFFF !important;
}

/* Ensure inner text and icons are also white */
.st-key-my_blogs_header button *,
.st-key-logout_header button * {
    color: #FFFFFF !important;
}

/* =========================================
   CENTERED PAGE SUBTITLE
========================================= */

.page-subtitle {
    width: 100%;
    text-align: center !important;
    color: #78716C !important;
    font-size: 15px;
    margin-top: 12px;
    margin-bottom: 25px;
    line-height: 1.6;
}

/* =========================================
   CHATBOT - FIXED CIRCULAR LAUNCHER
========================================= */

/* Main chatbot container */
.st-key-markdown_assistant {
    position: fixed !important;
    right: 25px !important;
    bottom: 25px !important;
    width: 60px !important;
    height: 60px !important;
    z-index: 999999 !important;
}

/* Popover wrapper */
.st-key-markdown_assistant [data-testid="stPopover"] {
    position: relative !important;
    width: 60px !important;
    height: 60px !important;
}

/* Actual chatbot trigger */
.st-key-markdown_assistant [data-testid="stPopover"] button {
    width: 60px !important;
    height: 60px !important;
    min-width: 60px !important;
    min-height: 60px !important;
    max-width: 60px !important;
    max-height: 60px !important;

    display: flex !important;
    align-items: center !important;
    justify-content: center !important;

    padding: 0 !important;
    margin: 0 !important;

    border-radius: 50% !important;
    background-color: #7C2D12 !important;
    color: #FFFFFF !important;

    border: 2px solid #FFFFFF !important;
}

/* Make robot emoji visible */
.st-key-markdown_assistant [data-testid="stPopover"] button p,
.st-key-markdown_assistant [data-testid="stPopover"] button span {
    font-size: 30px !important;
    color: #FFFFFF !important;
    line-height: 1 !important;
    margin: 0 !important;
}

/* Hide dropdown arrow */
.st-key-markdown_assistant [data-testid="stPopover"] button svg {
    display: none !important;
}

/* Hover */
.st-key-markdown_assistant [data-testid="stPopover"] button:hover {
    background-color: #9A3412 !important;
    transform: translateY(-2px);
}

/* =========================================
   MARKDOWN ASSISTANT - LARGE CHAT WINDOW
========================================= */

/* Target only the Markdown Assistant popup */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading) {
    position: fixed !important;

    width: 850px !important;
    min-width: 850px !important;
    max-width: calc(100vw - 50px) !important;

    height: 700px !important;
    min-height: 650px !important;
    max-height: calc(100vh - 130px) !important;

    right: 650px !important;
    bottom: 120px !important;
    left: auto !important;
    top: auto !important;

    box-sizing: border-box !important;
    overflow-y: auto !important;

    background: #FFFBF5 !important;
    border: 1px solid #E7D8CB !important;
    border-radius: 16px !important;

    box-shadow: 0 8px 30px rgba(41, 37, 36, 0.22) !important;
}

/* Responsive layout */
@media (max-width: 900px) {
    div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading) {
        width: calc(100vw - 30px) !important;
        min-width: 0 !important;
        max-width: calc(100vw - 30px) !important;

        height: 75vh !important;
        min-height: 400px !important;
        max-height: 75vh !important;

        right: 15px !important;
        bottom: 90px !important;
    }
}

/* =========================================
   MARKDOWN ASSISTANT - FIX CHAT TEXT VISIBILITY
========================================= */

/* Chat window text */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading) {
    color: #292524 !important;
}

/* Assistant messages and Markdown content */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"],
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] p,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] span,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] li,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] strong,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] em {
    color: #292524 !important;
    opacity: 1 !important;
}

/* Chat response headings */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] h1,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] h2,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stMarkdownContainer"] h3 {
    color: #7C2D12 !important;
    opacity: 1 !important;
}

/* Chat message text */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
[data-testid="stChatMessage"] {
    color: #292524 !important;
    opacity: 1 !important;
}

/* Input placeholder */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading)
textarea {
    color: #292524 !important;
    background: #FFFFFF !important;
}

/* Links */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading) a {
    color: #C2410C !important;
}

/* Code blocks */
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading) pre,
div[data-testid="stPopoverBody"]:has(.markdown-assistant-heading) code {
    color: #292524 !important;
}

</style>
""", unsafe_allow_html=True)


def show_user_friendly_error(error, action="complete your request"):

    if isinstance(error, requests.exceptions.ConnectionError):
        return (
            "We're having trouble connecting to our server. "
            "Please try again in a few moments."
        )

    elif isinstance(error, requests.exceptions.Timeout):
        return (
            "The request is taking longer than expected. "
            "Please try again."
        )

    elif isinstance(error, requests.exceptions.HTTPError):

        status_code = (
            error.response.status_code
            if error.response is not None
            else None
        )

        error_messages = {
            400: "Some of the information you entered is invalid. Please check and try again.",
            401: "Your email or password is incorrect. Please check your details and try again.",
            403: "You don't have permission to perform this action.",
            404: "We couldn't find what you're looking for.",
            409: "This email is already registered. Please log in instead.",
            422: "Please check the information you entered and try again.",
            500: "Something went wrong on our end. Please try again later.",
            503: "Our service is temporarily unavailable. Please try again later."
        }

        return error_messages.get(
            status_code,
            f"We couldn't {action}. Please try again later."
        )

    return f"We couldn't {action}. Please try again later."


def show_temporary_error(message, duration=3):
    """Display an error message temporarily."""

    error_placeholder = st.empty()
    error_placeholder.error(message)

    time.sleep(duration)

    error_placeholder.empty()


# ==================================================
# AUTHENTICATION
# ==================================================

def api_headers():
    """Return the bearer token header for protected backend endpoints."""
    token = st.session_state.get("access_token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}



def api_request(method, url, **kwargs):
    """Send API request and refresh expired access token automatically."""

    headers = kwargs.pop("headers", {}) or {}
    headers.update(api_headers())
    

    # First API request
    response = requests.request(
        method,
        url,
        headers=headers,
        **kwargs
    )

    print("ORIGINAL API STATUS:", response.status_code)

    if response.status_code != 401:
        return response

    print("ACCESS TOKEN EXPIRED. STARTING REFRESH...")

    refresh_token = st.session_state.get("refresh_token")

    if not refresh_token:
        print("REFRESH TOKEN NOT FOUND")
        clear_authentication()
        return response

    try:
        # Request new tokens
        refresh_start = time.perf_counter()

        refresh_response = requests.post(
            f"{AUTH_API_URL}/refresh",
            json={"refresh_token": refresh_token},
            timeout=20
        )

        refresh_duration = time.perf_counter() - refresh_start

        print(f"REFRESH API TIME: {refresh_duration:.2f} seconds")

        print("REFRESH API STATUS:", refresh_response.status_code)

        refresh_response.raise_for_status()

        token_data = refresh_response.json()

        new_access_token = token_data.get("access_token")
        new_refresh_token = token_data.get("refresh_token")

        if not new_access_token or not new_refresh_token:
            raise ValueError("Refresh response did not contain both tokens.")

        # Save new tokens
        st.session_state.access_token = new_access_token
        st.session_state.refresh_token = new_refresh_token

        print("NEW TOKENS SAVED SUCCESSFULLY")

        # Retry original request
        headers.update(api_headers())

        retry_response = requests.request(
            method,
            url,
            headers=headers,
            **kwargs
        )

        print("RETRY API STATUS:", retry_response.status_code)

        return retry_response

    except (requests.RequestException, ValueError) as exc:
        print("TOKEN REFRESH FAILED:", exc)
        clear_authentication()
        return response



def clear_user_data():
    """Clear account-specific cached data and active UI state."""
    st.session_state.my_blogs = None
    st.session_state.selected_blog_id = None

    st.session_state.chat_documents = []
    st.session_state.selected_chat_file_id = None
    st.session_state.chat_messages = []
    st.session_state.chat_documents_loaded = False
    st.session_state.chat_error = None
    st.session_state.chat_conversations = {}
    st.session_state.chat_messages_by_file = {}
    st.session_state.pending_chat_jobs = {}

    st.session_state.thread_id = None
    st.session_state.job_status = None
    st.session_state.last_event_id = 0
    st.session_state.review_plan = None
    st.session_state.review_submitted = False
    st.session_state.edit_mode = False
    st.session_state.completed_stages = []
    st.session_state.current_stage = None
    st.session_state.generated_blog = None
    st.session_state.draft_blog = None
    st.session_state.sections_prepared = False
    st.session_state.draft_preparing = False
    st.session_state.critique_started = False
    st.session_state.critique_score = None
    st.session_state.critique_completed = False
    st.session_state.generation_started = False
    st.session_state.workflow_waiting_for_review = False
    st.session_state.generation_notice = None
    st.session_state.new_blog_pending = False
    st.session_state.router_needs_research = None
    st.session_state.researched_urls = []
    st.session_state.section_tasks = []
    st.session_state.section_progress = {}
    st.session_state.scroll_to_progress = False
    st.session_state.clear_topic_on_next_run = True
    st.session_state.processing_job_events = False
    st.session_state.error = None
    st.session_state.generation_notice = None
    st.session_state.new_blog_pending = False


def clear_authentication():
    """Clear the local JWT and user-specific UI state on logout."""
    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.auth_error = None
    st.session_state.auth_success = None
    clear_user_data()


def login_user(email, password):
    """Authenticate against POST /api/auth/login and save the JWT."""
    response = requests.post(
        f"{AUTH_API_URL}/login",
        json={
            "email": email.strip(), "password": password
        },
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()

    access_token = payload.get("access_token")
    refresh_token = payload.get("refresh_token")

    if not access_token:
        raise ValueError("Login response did not contain an access_token.")

    if not refresh_token:
        raise ValueError("Login response did not contain an refresh_token.")

    clear_user_data()
    st.session_state.access_token = access_token
    st.session_state.refresh_token = refresh_token

    st.session_state.authenticated = True
    st.session_state.user = payload.get("user") or {"email": email.strip()}

    st.session_state.auth_error = None
    st.session_state.auth_success = None


def show_authentication_page():
    """Render signup/login and stop the app until authentication succeeds."""
    st.markdown(
        "<div style='text-align:center; margin-top:7vh;'>"
        "<h1 style='color:#7C2D12;'>✍️ AI Blog Generator</h1>"
        "<p style='color:#57534E;'>Sign in to create and manage your blogs.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    _, auth_col, _ = st.columns([1, 1.25, 1])

    with auth_col:
        st.markdown("### Welcome")

        selected_mode = st.radio(
            "Choose an option",
            ["Login", "Sign up"],
            horizontal=True,
            key="auth_mode_selector",
            label_visibility="collapsed",
        )

        st.session_state.auth_mode = selected_mode

        if st.session_state.auth_error:
            st.error(st.session_state.auth_error)

        if st.session_state.auth_success:
            st.success(st.session_state.auth_success)

        # ==================================================
        # LOGIN
        # ==================================================

        if selected_mode == "Login":

            with st.form("login_form"):
                email = st.text_input(
                    "Email",
                    placeholder="you@example.com",
                )

                password = st.text_input(
                    "Password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Login",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:

                if not email.strip() or not password:
                    st.session_state.auth_error = (
                        "Please enter your email and password."
                    )
                    st.rerun()

                try:
                    login_user(email, password)
                    st.rerun()

                except requests.exceptions.RequestException as exc:
                    st.session_state.auth_error = show_user_friendly_error(
                        exc,
                        action="log you in",
                    )
                    st.rerun()

                except (ValueError, TypeError):
                    st.session_state.auth_error = (
                        "We couldn't log you in. Please try again."
                    )
                    st.rerun()

        # ==================================================
        # SIGN UP
        # ==================================================

        else:

            with st.form("signup_form"):
                name = st.text_input(
                    "Full name",
                    placeholder="Your name",
                )

                email = st.text_input(
                    "Email",
                    placeholder="you@example.com",
                )

                password = st.text_input(
                    "Password",
                    type="password",
                )

                confirm_password = st.text_input(
                    "Confirm password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Create account",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:

                if not name.strip() or not email.strip() or not password:
                    st.session_state.auth_error = (
                        "Please complete all fields."
                    )
                    st.rerun()

                if password != confirm_password:
                    st.session_state.auth_error = (
                        "Passwords do not match. Please try again."
                    )
                    st.rerun()

                try:
                    signup_response = requests.post(
                        f"{AUTH_API_URL}/signup",
                        json={
                            "name": name.strip(),
                            "email": email.strip(),
                            "password": password,
                        },
                        timeout=20,
                    )

                    signup_response.raise_for_status()

                    # Signup creates the account; login obtains its JWT.
                    login_user(email, password)
                    st.rerun()

                except requests.exceptions.RequestException as exc:
                    st.session_state.auth_error = show_user_friendly_error(
                        exc,
                        action="create your account",
                    )
                    st.rerun()

                except (ValueError, TypeError):
                    st.session_state.auth_error = (
                        "We couldn't create your account. Please try again."
                    )
                    st.rerun()

    st.stop()


if (
    not st.session_state.get("authenticated")
    or not st.session_state.get("access_token")
):
    show_authentication_page()




# ==================================================
# MY BLOGS
# ==================================================

def load_user_blogs(force_refresh=False):
    """Fetch blogs belonging to the authenticated user."""

    if (
        not force_refresh
        and st.session_state.get("my_blogs") is not None
    ):
        return st.session_state.my_blogs

    try:
        response = api_request(
            "GET",
            f"{API_URL}/my-blogs",
            timeout=30,
        )

        response.raise_for_status()

        st.session_state.my_blogs = response.json()

        return st.session_state.my_blogs

    except requests.RequestException as exc:
        st.error(
            show_user_friendly_error(
                exc,
                action="load your blogs",
            )
        )
        return None
    

def get_user_blog(blog_id):
    """Fetch one blog's complete Markdown content."""

    try:
        response = api_request(
            "GET",
            f"{API_URL}/my-blogs/{blog_id}",
            timeout=30,
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException as exc:
        st.error(
            show_user_friendly_error(
                exc,
                action="open this blog",
            )
        )
        return None
    

# ==================================================
# BLOG PREVIEW MODAL
# ==================================================

def clear_selected_blog():
    st.session_state.selected_blog_id = None


@st.dialog(
    "Blog Preview",
    width="large",
    on_dismiss=clear_selected_blog,
)
def show_blog_dialog(blog):

    st.markdown(f"## {blog['title']}")

    st.divider()

    # Display complete Markdown content.
    st.markdown(
        blog["content"],
        unsafe_allow_html=False,
    )

    st.divider()

    # Download button.
    safe_filename = "".join(
        c if c.isalnum() or c in (" ", "-", "_") else ""
        for c in blog["title"]
    ).strip().replace(" ", "_")

    st.download_button(
        label="⬇ Download Blog",
        data=blog["content"],
        file_name=f"{safe_filename or 'blog'}.md",
        mime="text/markdown",
        use_container_width=True,
        key=f"download_blog_{blog['id']}",
        on_click="ignore",
    )


# ==================================================
# MY BLOGS UI
# ==================================================

def render_my_blogs():

    with st.expander("📚 My Blogs", expanded=False):

        col1, col2 = st.columns([5, 1])

        with col1:
            st.caption("Your previously generated blogs")

        with col2:
            if st.button(
                "↻ Refresh",
                key="refresh_my_blogs",
            ):
                st.session_state.my_blogs = None
                st.rerun()
        blogs = load_user_blogs()

        if blogs is None:
            return

        if not blogs:
            st.info("You haven't generated any blogs yet.")
            return

        for blog in blogs:

            if st.button(
                f"📄 {blog['title']}",
                key=f"open_blog_{blog['id']}",
                use_container_width=True,
            ):

                blog_details = get_user_blog(blog["id"])

                if blog_details:
                    st.session_state.selected_blog_id = blog["id"]
                    show_blog_dialog(blog_details)



def cancel_blog_generation(thread_id: str):
    """Request cancellation of a blog generation job."""

    try:
        response = api_request(
            "POST",
            f"{API_URL}/cancel/{thread_id}",
            timeout=20,
        )

        response.raise_for_status()

        data = response.json()

        if (
            not isinstance(data, dict)
            or data.get("thread_id") != thread_id
            or data.get("status")
            not in {
                "cancellation_requested",
                "cancelled",
                "completed",
                "failed",
            }
        ):
            raise ValueError("Invalid cancellation response from server.")

        st.session_state.error = None
        return data["status"]

    except requests.exceptions.HTTPError as exc:
        st.session_state.error = get_backend_error_message(
            exc.response,
            "We couldn't stop blog generation. Please try again.",
        )
        return None

    except requests.exceptions.RequestException as exc:
        st.session_state.error = show_user_friendly_error(
            exc,
            action="stop blog generation",
        )
        return None

    except (ValueError, KeyError, TypeError):
        st.session_state.error = (
            "The server returned an invalid response while stopping "
            "blog generation."
        )
        return None


def get_backend_error_message(response, fallback):
    """Prefer a useful API error detail, with a safe fallback."""
    if response is not None:
        try:
            detail = response.json().get("detail")
        except (ValueError, AttributeError):
            detail = None

        if isinstance(detail, str) and detail.strip():
            return detail.strip()

    return fallback



# ==================================================
# WORKFLOW STAGES
# ==================================================

STAGES = [
    "Understanding your blog topic",
    "Researching relevant information",
    "Creating your blog outline",
    "Writing blog sections",
    "Putting together your blog draft",
    "Checking blog quality",
    "Refining and improving your blog",
    "Your blog is ready!",
]

STAGE_ALIASES = {
    "router": "Understanding your blog topic",

    "research": "Researching relevant information",
    "submit_evidence": "Researching relevant information",

    "blog structure": "Creating your blog outline",
    "planner": "Creating your blog outline",

    "writing blog sections": "Writing blog sections",
    "worker": "Writing blog sections",

    "preparing draft": "Putting together your blog draft",
    "draft": "Putting together your blog draft",
    "draft preparation": "Putting together your blog draft",

    "reviewing blog quality": "Checking blog quality",
    "critique": "Checking blog quality",

    "improving blog": "Refining and improving your blog",
    "revision": "Refining and improving your blog",

    "reducer": "Your blog is ready!",
    "blog generation completed": "Your blog is ready!",
}




# =========================================
# HEADER: USER | MY BLOGS | LOGOUT
# =========================================

header_user_col, header_blogs_col, header_logout_col = st.columns(
    [8, 1, 1]
)

with header_user_col:
    current_user = st.session_state.get("user") or {}
    current_email = current_user.get("email", "Signed in")
    st.caption(f"Logged in as: {current_email}")

with header_blogs_col:
    with st.container(key="my_blogs_header"):
        with st.popover("📚 My Blogs"):
            st.markdown("### Your Generated Blogs")

            if st.button("↻ Refresh", key="refresh_my_blogs_header"):
                st.session_state.my_blogs = None
                st.rerun()

            blogs = load_user_blogs()

            if blogs is None:
                pass

            elif not blogs:
                st.info("No blogs available yet.")
            else:
                for blog in blogs:
                    if st.button(
                        f"📄 {blog['title']}",
                        key=f"header_blog_{blog['id']}",
                        use_container_width=True,
                    ):
                        blog_details = get_user_blog(blog["id"])

                        if blog_details:
                            show_blog_dialog(blog_details)

with header_logout_col:
    with st.container(key="logout_header"):
        if st.button("Logout", key="logout_button"):

            thread_id = st.session_state.get("thread_id")
            job_status = st.session_state.get("job_status")

            if (
                thread_id
                and job_status in {
                    "queued",
                    "running",
                    "waiting_for_review",
                }
            ):
                cancel_blog_generation(thread_id)

            clear_authentication()
            st.rerun()


# =========================================
# MAIN HEADING
# =========================================

st.title("✍️ AI Blog Generator")

st.markdown(
    """
    <div class="page-subtitle">
        Transform your ideas into engaging blogs with
        AI-powered research, intelligent planning and automated writing.
    </div>
    """,
    unsafe_allow_html=True,
)

# ==================================================
# BLOG INPUT
# ==================================================

st.markdown("### Enter a topic to start generating your blog.")

if st.session_state.pop("clear_topic_on_next_run", False):
    st.session_state.blog_topic = ""

topic = st.text_input(
    "Blog Topic",
    placeholder=(
        "e.g. Artificial Intelligence, "
        "Generative AI, Machine Learning..."
    ),
    label_visibility="collapsed",
    key="blog_topic",
)

generate_button = st.button(
    "✨ Generate Blog",
    type="primary",
    disabled=not topic.strip()
)

# ==================================================
# AUTO SCROLL TO GENERATION PROGRESS
# ==================================================

def scroll_to_progress():

    if st.session_state.get("scroll_to_progress", False):

        st.iframe(
            """
            <script>
                window.parent.scrollTo({
                    top: 0,
                    behavior: "smooth"
                });
            </script>
            """,
            height=0,
        )

        st.session_state.scroll_to_progress = False


# ==================================================
# PLACEHOLDERS
# ==================================================

# ==================================================
# PLACEHOLDERS
# ==================================================

# Initialize and reserve placeholders during the full app run.
starting_placeholder = st.empty()
starting_placeholder.empty()

# Generation dashboard
progress_placeholder = st.empty()
progress_placeholder.empty()

sections_placeholder = st.empty()
sections_placeholder.empty()

# Human review
review_placeholder = st.empty()
review_placeholder.empty()

draft_placeholder = st.empty()
draft_placeholder.empty()

critique_placeholder = st.empty()
critique_placeholder.empty()

blog_placeholder = st.empty()
blog_placeholder.empty()

status_placeholder = st.empty()
status_placeholder.empty()


scroll_to_progress()

# ==================================================
# PROGRESS DISPLAY
# ==================================================

def show_stages():
    if st.session_state.get("processing_job_events", False):
        return

    with progress_placeholder.container():

        st.divider()

        st.subheader("⚙️ Generation Progress")

        for index, stage in enumerate(STAGES, start=1):

            if stage in st.session_state.completed_stages:

                st.success(
                    f"✓ {stage} completed"
                )

            elif stage == st.session_state.current_stage:

                st.info(
                    f"⏳ {stage} in progress..."
                )

            else:

                st.write(
                    f"○ {stage}"
                )

        show_router_research_results()

    # Display section progress immediately below stages
    show_section_progress()


## Process job event


# ==================================================
# PROCESS BACKGROUND JOB EVENTS
# ==================================================

def process_job_event(event):

    event_type = event.get("event_type")
    event_data = event.get("event_data") or {}

    if not isinstance(event_data, dict):
        event_data = {}

    # --------------------------------------
    # STAGE EVENTS
    # --------------------------------------

    if event_type == "stage":

        message = event_data.get("message", "")
        stage = event_data.get("stage", "")

        # Create a normalized event for existing stage handlers.
        normalized_event = {
            "type": "stage",
            "stage": stage,
            "message": message,
            "data": event_data,
        }

        normalized_message = str(message).lower().strip()

        if (
            normalized_message.endswith("completed")
            or normalized_message.endswith("generated")
        ):
            handle_stage_completed(
                message,
                normalized_event,
            )

        elif (
            normalized_message.endswith("started")
            or normalized_message.endswith("in progress")
            or "resumed" in normalized_message
        ):
            handle_stage_started(message)

    # --------------------------------------
    # SECTIONS PREPARED
    # --------------------------------------

    elif event_type == "sections_prepared":

        initialize_section_progress()

        st.session_state.review_plan = None
        st.session_state.review_submitted = False
        st.session_state.edit_mode = False
        st.session_state.workflow_waiting_for_review = False

        handle_sections_prepared()

    elif event_type == "sections_started":

        initialize_section_progress()
        task_ids = event_data.get("task_ids", [])
        for task_id in task_ids:
            st.session_state.section_progress[str(task_id)] = "writing"
        show_section_progress()

    # --------------------------------------
    # INDIVIDUAL SECTION COMPLETED
    # --------------------------------------

    elif event_type == "section_completed":

        handle_section_completed({
            "data": event_data
        })

    # --------------------------------------
    # DRAFT PREPARATION
    # --------------------------------------

    elif event_type == "draft_preparing":

        st.session_state.draft_preparing = True
        st.session_state.current_stage = "Preparing draft"

        show_stages()

    # --------------------------------------
    # DRAFT READY
    # --------------------------------------

    elif event_type == "draft":

        draft = event_data.get("draft", "")

        if draft:
            handle_draft_ready(draft)
        else:
            st.warning("The backend sent an empty draft.")

    # --------------------------------------
    # CRITIQUE
    # --------------------------------------

    elif event_type == "critique_started":

        handle_critique_started()

    elif event_type == "critique_completed":

        score = event_data.get("score")

        if score is not None:
            handle_critique_completed(score)

    # --------------------------------------
    # HUMAN REVIEW INTERRUPT
    # --------------------------------------

    elif event_type == "interrupt":

        handle_interrupt(event)

    # --------------------------------------
    # WORKFLOW COMPLETED
    # --------------------------------------

    elif event_type == "complete":

        st.session_state.generated_blog = event_data.get(
            "blog", ""
        )

        # Mark all remaining sections as ready.
        for section_id in list(
            st.session_state.section_progress
        ):
            st.session_state.section_progress[section_id] = "ready"

        show_section_progress()

        st.session_state.review_plan = None
        st.session_state.review_submitted = False
        st.session_state.edit_mode = False
        st.session_state.workflow_waiting_for_review = False

        st.session_state.draft_preparing = False
        st.session_state.critique_started = False
        st.session_state.current_stage = "Completed"
        st.session_state.generation_notice = None

        if (
            "Blog generation completed"
            not in st.session_state.completed_stages
        ):
            st.session_state.completed_stages.append(
                "Blog generation completed"
            )

        if not st.session_state.get("processing_job_events", False):
            starting_placeholder.empty()

        show_stages()

    # --------------------------------------
    # ERROR
    # --------------------------------------

    elif event_type == "error":

        message = event_data.get("message")
        st.session_state.error = (
            message.strip()
            if isinstance(message, str) and message.strip()
            else (
                "Something went wrong while generating your blog. "
                "Please try again. If the problem continues, contact support."
            )
        )
        st.session_state.job_status = "failed"
        st.session_state.generation_started = False


# ==================================================
# NORMALIZE STAGE
# ==================================================

def normalize_stage(message):

    message = message.strip()

    suffixes = (
        " completed",
        " generated",
        " started",
        " in progress",
    )

    for suffix in suffixes:

        if message.lower().endswith(suffix):

            message = message[:-len(suffix)].strip()
            break

    normalized_stage = STAGE_ALIASES.get(message.lower())

    if normalized_stage:
        return normalized_stage

    return next(
        (
            stage
            for stage in STAGES
            if stage.lower() == message.lower()
        ),
        None,
    )


# ==================================================
# STAGE STARTED
# ==================================================

def handle_stage_started(message):

    stage = normalize_stage(message)

    if not stage:
        return

    if stage in st.session_state.completed_stages:
        return

    st.session_state.current_stage = stage

    show_stages()


# ==================================================
# STAGE COMPLETED
# ==================================================

def handle_stage_completed(message, event=None):

    stage = normalize_stage(message)

    if not stage:
        return

    if stage not in st.session_state.completed_stages:

        st.session_state.completed_stages.append(stage)

    # Capture router response
    if event:

        data = event.get("data", {})

        if not isinstance(data, dict):
            data = {}

        needs_research = event.get(
            "needs_research",
            data.get("needs_research")
        )

        if needs_research is not None:

            st.session_state.router_needs_research = needs_research

            if stage == STAGE_ALIASES["router"]:
                st.session_state.current_stage = (
                    STAGE_ALIASES["research"]
                    if needs_research
                    else STAGE_ALIASES["planner"]
                )

    if stage == STAGE_ALIASES["research"]:

        # Capture researched page URLs
        if event:

            data = event.get("data", {})

            if not isinstance(data, dict):
                data = {}

            urls = event.get(
                "researched_urls",
                data.get("researched_urls", [])
            )

            if urls:

                st.session_state.researched_urls = [
                    item.get("url") if isinstance(item, dict) else item
                    for item in urls
                    if (
                        isinstance(item, str)
                        or (
                            isinstance(item, dict)
                            and item.get("url")
                        )
                    )
                ]

    if st.session_state.current_stage == stage:

        st.session_state.current_stage = None

    show_stages()

# ==================================================
# BLOG STATUS
# ==================================================
def get_blog_status(thread_id):
    try:
        response = api_request(
            "GET",
            f"{API_URL}/status/{thread_id}",
            timeout=15,
        )

        response.raise_for_status()
        return response.json()

    except requests.RequestException as exc:
        st.session_state.error = show_user_friendly_error(
            exc,
            action="check your blog generation progress",
        )
        return None


def get_blog_events(thread_id, after_id=0):
    try:
        response = api_request(
            "GET",
            f"{API_URL}/events/{thread_id}",
            params={"after_id": after_id},
            timeout=15,
        )

        response.raise_for_status()
        return response.json().get("events", [])

    except requests.RequestException as exc:
        st.session_state.error = show_user_friendly_error(
            exc,
            action="retrieve your blog generation updates",
        )
        return []


@st.fragment(run_every="2s")
def monitor_generation():

    # This placeholder belongs to the fragment.
    status_placeholder = st.empty()

    thread_id = st.session_state.get("thread_id")

    if not thread_id:
        return

    # Fetch latest job status.
    status_data = get_blog_status(thread_id)

    if status_data is None:

        if st.session_state.get("error"):
            status_placeholder.error(st.session_state.error)

        return

    job_status = status_data.get("status")
    st.session_state.job_status = job_status

    current_stage = status_data.get("current_stage")

    if current_stage == "Starting":
        current_stage = "Router"

    current_stage = normalize_stage(current_stage) if current_stage else None

    if current_stage in st.session_state.completed_stages:
        if (
            current_stage == STAGE_ALIASES["router"]
            and st.session_state.router_needs_research is not None
        ):
            current_stage = (
                STAGE_ALIASES["research"]
                if st.session_state.router_needs_research
                else STAGE_ALIASES["planner"]
            )
        else:
            current_stage = None

    st.session_state.current_stage = current_stage

    # Fetch only unprocessed events.
    events = get_blog_events(
        thread_id,
        after_id=st.session_state.last_event_id,
    )

    if st.session_state.get("error"):
        status_placeholder.error(st.session_state.error)
        if (
            st.session_state.get("new_blog_pending")
            and job_status in {"completed", "failed", "cancelled"}
        ):
            start_new_blog()
            st.rerun()
        if job_status == "failed":
            st.session_state.generation_started = False
            st.rerun()
        return

    st.session_state.processing_job_events = True

    try:

        for event in events:

            process_job_event(event)

            st.session_state.last_event_id = max(
                st.session_state.last_event_id,
                event["id"],
            )

    finally:
        st.session_state.processing_job_events = False

    # Check errors generated while processing events.
    if st.session_state.get("job_status") == "failed":
        job_status = "failed"

    if (
        st.session_state.get("new_blog_pending")
        and job_status in {"completed", "failed", "cancelled"}
    ):
        start_new_blog()
        st.rerun()

    if (
        st.session_state.get("error")
        and job_status != "failed"
    ):
        status_placeholder.error(st.session_state.error)
        return

    # Handle human-review interrupt.
    if job_status == "waiting_for_review":

        # Only show review if the workflow is still waiting.
        if not st.session_state.get("review_submitted", False):
            st.session_state.workflow_waiting_for_review = True

    # Handle completion.
    elif job_status == "completed":

        st.session_state.generation_started = False
        st.session_state.current_stage = "Completed"
        st.session_state.workflow_waiting_for_review = False

    # Handle failure.
    elif job_status == "failed":

        st.session_state.generation_started = False

        backend_error = status_data.get("error")
        if isinstance(backend_error, str) and backend_error.strip():
            st.session_state.error = backend_error.strip()
        elif not st.session_state.get("error"):
            st.session_state.error = (
                "We couldn't complete your blog generation. "
                "Please try again. If the problem continues, contact support."
            )

        status_placeholder.error(st.session_state.error)
        st.rerun()
        return

    elif job_status == "cancelled":

        st.session_state.generation_started = False
        st.session_state.current_stage = None
        st.session_state.workflow_waiting_for_review = False
        st.session_state.generation_notice = "Blog generation was cancelled."

        st.session_state.review_plan = None
        st.session_state.review_submitted = False
        st.session_state.edit_mode = False

        st.session_state.draft_preparing = False
        st.session_state.critique_started = False

        status_placeholder.info(st.session_state.generation_notice)
        st.rerun()
        return

    elif job_status == "cancellation_requested":
        st.session_state.generation_notice = (
            "Stop requested. Waiting for the backend to stop "
            "the current workflow step."
        )


    # Refresh the full app when new events arrive.
    if events:
        st.rerun()




# ==================================================
# INDIVIDUAL SECTION PROGRESS
# ==================================================

def initialize_section_progress():
    """Create one progress entry for every task in the approved plan."""
    plan = st.session_state.review_plan or {}
    tasks = plan.get("tasks", []) or st.session_state.section_tasks or []

    st.session_state.section_tasks = tasks
    existing_progress = st.session_state.section_progress or {}
    st.session_state.section_progress = {
        str(task.get("id", index + 1)): existing_progress.get(
            str(task.get("id", index + 1)),
            "writing",
        )
        for index, task in enumerate(tasks)
    }

    show_section_progress()


def handle_section_completed(event):
    """Mark one worker's section as ready from a backend SSE event."""
    data = event.get("data", {})
    if not isinstance(data, dict):
        data = {}

    section_id = (
        event.get("task_id")
        or event.get("section_id")
        or event.get("id")
        or data.get("task_id")
        or data.get("section_id")
        or data.get("id")
    )

    if section_id is None:
        return

    section_id = str(section_id)

    # Ensure the section is present even if the plan was not retained.
    if section_id not in st.session_state.section_progress:
        st.session_state.section_progress[section_id] = "ready"

    st.session_state.section_progress[section_id] = "ready"

    # Preserve a title received from the backend if the plan has no match.
    title = (
        event.get("title")
        or event.get("section_title")
        or data.get("title")
        or data.get("section_title")
    )
    if title:
        for index, task in enumerate(st.session_state.section_tasks):
            task_id = str(task.get("id", index + 1))
            if task_id == section_id:
                task["title"] = title
                break

    show_section_progress()


def show_section_progress():
    """Render the live status of each section in the Streamlit UI."""
    if st.session_state.get("processing_job_events", False):
        return

    tasks = st.session_state.section_tasks or []
    progress = st.session_state.section_progress or {}

    if not tasks and not progress:
        return

    with sections_placeholder.container():
        st.divider()
        st.subheader("✍️ Section Writing Progress")

        if tasks:
            for index, task in enumerate(tasks):
                section_id = str(task.get("id", index + 1))
                title = task.get("title", f"Section {section_id}")
                status = progress.get(section_id, "waiting")

                if status == "ready":
                    st.success(f"✓ Section {section_id}: {title} — Ready")
                elif status == "writing":
                    st.info(f"⏳ Section {section_id}: {title} — Writing...")
                else:
                    st.write(f"○ Section {section_id}: {title} — Waiting")

        else:
            for section_id, status in progress.items():
                label = "Ready" if status == "ready" else "Writing..."
                if status == "ready":
                    st.success(f"✓ Section {section_id} — {label}")
                else:
                    st.info(f"⏳ Section {section_id} — {label}")

        total = len(tasks) if tasks else len(progress)
        ready = sum(1 for status in progress.values() if status == "ready")
        st.caption(f"{ready} of 5 sections ready")


# ==================================================
# BLOG SECTIONS PREPARED
# ==================================================

def handle_sections_prepared():

    st.session_state.sections_prepared = True

    st.session_state.draft_preparing = True

    st.session_state.current_stage = "Preparing draft"

    if "Writing blog sections" not in st.session_state.completed_stages:

        st.session_state.completed_stages.append(
            "Writing blog sections"
        )

    show_stages()


# ==================================================
# DRAFT READY
# ==================================================

def handle_draft_ready(draft):

    st.session_state.draft_blog = draft

    st.session_state.draft_preparing = False

    st.session_state.current_stage = None

    if "Preparing draft" not in st.session_state.completed_stages:

        st.session_state.completed_stages.append(
            "Preparing draft"
        )

    show_stages()


# ==================================================
# CRITIQUE STARTED
# ==================================================

def handle_critique_started():

    st.session_state.critique_started = True

    st.session_state.current_stage = "Reviewing blog quality"

    show_stages()


# ==================================================
# CRITIQUE COMPLETED
# ==================================================

def handle_critique_completed(score):

    st.session_state.critique_score = score

    st.session_state.critique_completed = True

    st.session_state.critique_started = False

    if "Reviewing blog quality" not in st.session_state.completed_stages:

        st.session_state.completed_stages.append(
            "Reviewing blog quality"
        )

    st.session_state.current_stage = None

    show_stages()


# ==================================================
# PLAN NORMALIZATION
# ==================================================

def normalize_plan(plan):

    if isinstance(plan, str):

        plan = json.loads(plan)

    if isinstance(plan, dict):

        return plan

    raise ValueError(
        "Invalid blog plan received from backend."
    )


# ==================================================
# DISPLAY PLAN
# ==================================================

def display_plan(plan):

    st.markdown(
        f"### {plan.get('blog_title', 'Untitled Blog')}"
    )

    st.markdown(
        f"**Audience:** {plan.get('audience', 'Not specified')}"
    )

    st.markdown(
        f"**Tone:** {plan.get('tone', 'Not specified')}"
    )

    st.markdown(
        f"**Blog type:** {plan.get('blog_kind', 'Not specified')}"
    )

    constraints = plan.get("constraints", [])

    st.markdown("**Constraints:**")

    if isinstance(constraints, list) and constraints:

        for constraint in constraints:

            st.markdown(f"- {constraint}")

    elif constraints:

        st.write(constraints)

    else:

        st.write("No constraints specified.")

    st.divider()

    st.markdown("### Blog Sections")

    for index, task in enumerate(plan.get("tasks", [])):

        section_id = task.get("id", index + 1)

        section_title = task.get(
            "title",
            "Untitled Section"
        )

        with st.expander(
            f"Section {section_id}: {section_title}",
            expanded=True,
        ):

            st.markdown("**Goal**")

            st.write(
                task.get("goal", "No goal specified.")
            )

            st.markdown("**Points to cover**")

            bullets = task.get("bullets", [])

            if bullets:

                for bullet in bullets:

                    st.markdown(f"- {bullet}")

            else:

                st.write("No points specified.")

            st.markdown(
                f"**Target words:** "
                f"{task.get('target_words', 'Not specified')}"
            )

            tags = task.get("tags", [])

            if isinstance(tags, list):

                tags = ", ".join(tags)

            st.markdown(
                f"**Tags:** {tags if tags else 'None'}"
            )

            st.markdown(
                f"**Requires research:** "
                f"{'Yes' if task.get('requires_research') else 'No'}"
            )

            st.markdown(
                f"**Requires citations:** "
                f"{'Yes' if task.get('requires_citations') else 'No'}"
            )

            st.markdown(
                f"**Requires code:** "
                f"{'Yes' if task.get('requires_code') else 'No'}"
            )


# ==================================================
# EDIT PLAN FORM
# ==================================================

def edit_plan_form(plan):

    edited_plan = dict(plan)

    st.markdown("### Edit Blog Details")

    with st.form("edit_blog_plan_form"):

        edited_plan["blog_title"] = st.text_input(
            "Blog title",
            value=plan.get("blog_title", ""),
        )

        edited_plan["audience"] = st.text_input(
            "Audience",
            value=plan.get("audience", ""),
        )

        edited_plan["tone"] = st.text_input(
            "Tone",
            value=plan.get("tone", ""),
        )

        edited_plan["blog_kind"] = st.text_input(
            "Blog kind",
            value=plan.get("blog_kind", ""),
        )

        constraints = plan.get("constraints", [])

        if isinstance(constraints, list):

            constraints_text = "\n".join(constraints)

        else:

            constraints_text = str(constraints or "")

        edited_constraints = st.text_area(
            "Constraints (one per line)",
            value=constraints_text,
        )

        edited_plan["constraints"] = [
            item.strip()
            for item in edited_constraints.splitlines()
            if item.strip()
        ]

        st.divider()

        st.markdown("### Edit Blog Sections")

        edited_tasks = []

        for index, task in enumerate(plan.get("tasks", [])):

            st.markdown(
                f"#### Section {task.get('id', index + 1)}"
            )

            edited_task = dict(task)

            edited_task["title"] = st.text_input(
                "Section title",
                value=task.get("title", ""),
                key=f"edit_title_{index}",
            )

            edited_task["goal"] = st.text_area(
                "Section goal",
                value=task.get("goal", ""),
                key=f"edit_goal_{index}",
            )

            bullets = task.get("bullets", [])

            if not isinstance(bullets, list):

                bullets = []

            edited_bullets = st.text_area(
                "Points to cover (one per line)",
                value="\n".join(bullets),
                key=f"edit_bullets_{index}",
            )

            edited_task["bullets"] = [
                bullet.strip()
                for bullet in edited_bullets.splitlines()
                if bullet.strip()
            ]

            edited_task["target_words"] = st.number_input(
                "Target words",
                min_value=1,
                value=max(
                    1,
                    int(task.get("target_words", 100))
                ),
                step=10,
                key=f"edit_words_{index}",
            )

            tags = task.get("tags", [])

            if not isinstance(tags, list):

                tags = []

            edited_tags = st.text_input(
                "Tags (comma separated)",
                value=", ".join(tags),
                key=f"edit_tags_{index}",
            )

            edited_task["tags"] = [
                tag.strip()
                for tag in edited_tags.split(",")
                if tag.strip()
            ]

            edited_tasks.append(edited_task)

            st.divider()

        edited_plan["tasks"] = edited_tasks

        submitted = st.form_submit_button(
            "Submit Edited Plan",
            type="primary",
            use_container_width=True,
        )

    return submitted, edited_plan

# ==================================================
# ROUTER AND RESEARCH RESPONSE DISPLAY
# ==================================================

def show_router_research_results():

    # Router response
    if st.session_state.router_needs_research is not None:

        needs_research = st.session_state.router_needs_research

        if needs_research:
            st.info(
                f"🔍 Does the AI model need to do research? "
                f"**True**"
            )
        else:
            st.info(
                f"🔍 Does the AI model need to do research? "
                f"**False**"
            )

    # Research response
    if st.session_state.researched_urls:

        st.markdown("**🌐 Pages researched:**")

        for index, url in enumerate(
            st.session_state.researched_urls,
            start=1
        ):

            st.markdown(f"{index}. [{url}]({url})")


# ==================================================
# HUMAN REVIEW INTERRUPT
# ==================================================


def handle_interrupt(event):

    # Support both SSE and database polling event formats.
    interrupt_data = (
        event.get("data")
        or event.get("event_data")
        or {}
    )

    if not isinstance(interrupt_data, dict):
        raise ValueError(
            "Invalid human-review interrupt data."
        )

    # Database events wrap the actual LangGraph interrupt.
    if "review_data" in interrupt_data:
        interrupt_data = interrupt_data["review_data"]

    if not isinstance(interrupt_data, dict):
        raise ValueError(
            "Invalid LangGraph review data."
        )

    plan = interrupt_data.get("plan")

    if plan is None:
        raise ValueError(
            "Human-review interrupt did not contain a plan."
        )

    thread_id = (
        event.get("thread_id")
        or st.session_state.get("thread_id")
    )

    if not thread_id:
        raise ValueError(
            "Thread ID is missing from the interrupt."
        )

    st.session_state.thread_id = thread_id

    st.session_state.review_plan = normalize_plan(plan)

    st.session_state.review_submitted = False
    st.session_state.edit_mode = False

    st.session_state.workflow_waiting_for_review = True

    st.session_state.current_stage = None

    # Reset draft and critique information.
    st.session_state.draft_blog = None
    st.session_state.generated_blog = None
    st.session_state.sections_prepared = False
    st.session_state.draft_preparing = False

    st.session_state.critique_started = False
    st.session_state.critique_score = None
    st.session_state.critique_completed = False

    if not st.session_state.get("processing_job_events", False):
        starting_placeholder.empty()
        status_placeholder.warning(
            "Workflow paused. Please review the generated blog plan."
        )

    show_stages()



# ==================================================
# HANDLE STREAM EVENTS
# ==================================================

def consume_stream(response):

    """
    Consume backend Server-Sent Events.

    The review screen is only cleared after the backend confirms that
    section generation has started (sections_prepared), a new interrupt
    arrives, or the workflow completes.
    """

    received_event = False
    data_lines = []

    def process_event(raw_data):
        nonlocal received_event

        if not raw_data:
            return False

        try:
            event = json.loads(raw_data)

            event_type = event.get("event_type")
            event_data = event.get("event_data") or {}
        except json.JSONDecodeError:
            st.session_state.error = (
                "We received an unexpected response while generating your blog. "
                "Please try again."
            )
            status_placeholder.error(st.session_state.error)
            return True

        if not isinstance(event, dict):
            st.warning("The backend event must be a JSON object.")
            return False

        received_event = True
        event_type = event.get("type")
        message = event.get("message", "")

        # --------------------------------------
        # STAGE EVENTS
        # --------------------------------------

        if event_type == "stage":

            normalized_message = str(message).lower().strip()

            if (
                normalized_message.endswith("completed")
                or normalized_message.endswith("generated")
            ):

                handle_stage_completed(message, event)

            elif (
                normalized_message.endswith("started")
                or normalized_message.endswith("in progress")
            ):

                handle_stage_started(message)


        elif event_type == "stage_started":

            handle_stage_started(message)


        elif event_type == "stage_completed":

            handle_stage_completed(message, event)

        # --------------------------------------
        # SECTIONS PREPARED
        # --------------------------------------

        elif event_type == "sections_prepared":
            # The backend has confirmed that writing can proceed.
            # Retain the approved plan's tasks to display individual progress.
            initialize_section_progress()
            st.session_state.review_plan = None
            st.session_state.review_submitted = False
            st.session_state.edit_mode = False
            st.session_state.workflow_waiting_for_review = False

            handle_sections_prepared()

        # --------------------------------------
        # INDIVIDUAL SECTION COMPLETED
        # --------------------------------------

        elif event_type in ("section_completed", "section_ready"):
            handle_section_completed({
                "data": event_data
            })
        # --------------------------------------
        # DRAFT PREPARATION
        # --------------------------------------

        elif event_type == "draft_preparing":
            st.session_state.draft_preparing = True
            st.session_state.current_stage = "Preparing draft"
            show_stages()

        # --------------------------------------
        # DRAFT READY
        # --------------------------------------

        elif event_type == "draft":
            draft = event.get("draft", "")

            if not draft:
                st.warning("The backend sent an empty draft.")
            else:
                handle_draft_ready(draft)

        # --------------------------------------
        # CRITIQUE
        # --------------------------------------

        elif event_type == "critique_started":
            handle_critique_started()

        elif event_type == "critique_completed":
            score = event.get("score")

            if score is not None:
                handle_critique_completed(score)

        # --------------------------------------
        # HUMAN REVIEW INTERRUPT
        # --------------------------------------

        elif event_type == "interrupt":
            handle_interrupt(event)
            return True

        # --------------------------------------
        # WORKFLOW COMPLETED
        # --------------------------------------

        elif event_type == "complete":
            st.session_state.generated_blog = event.get("blog", "")

            # Final completion is authoritative: mark any remaining sections ready.
            for section_id in list(st.session_state.section_progress):
                st.session_state.section_progress[section_id] = "ready"
            show_section_progress()

            st.session_state.review_plan = None
            st.session_state.review_submitted = False
            st.session_state.edit_mode = False
            st.session_state.workflow_waiting_for_review = False

            st.session_state.draft_preparing = False
            st.session_state.critique_started = False
            st.session_state.current_stage = None
            st.session_state.generation_notice = None

            if (
                "Blog generation completed"
                not in st.session_state.completed_stages
            ):
                st.session_state.completed_stages.append(
                    "Blog generation completed"
                )

            starting_placeholder.empty()
            show_stages()

        # --------------------------------------
        # ERROR
        # --------------------------------------

        elif event_type == "error":
            st.session_state.error = (
                "Something went wrong while generating your blog. "
                "Please try again. If the problem continues, contact support."
            )

            st.session_state.generation_started = False
            starting_placeholder.empty()
            status_placeholder.error(st.session_state.error)

            if st.session_state.review_plan is not None:
                st.session_state.review_submitted = False
                st.session_state.workflow_waiting_for_review = True

            return True

        return False

    try:
        for line in response.iter_lines(decode_unicode=True):
            if line is None:
                continue

            if isinstance(line, bytes):
                line = line.decode("utf-8", errors="replace")

            line = line.strip()

            # Blank line terminates an SSE event. Support multi-line data.
            if not line:
                if data_lines:
                    should_stop = process_event("\\n".join(data_lines))
                    data_lines = []

                    if should_stop:
                        return

                continue

            # Ignore SSE comments and metadata fields.
            if line.startswith(":") or line.startswith("event:") or line.startswith("id:") or line.startswith("retry:"):
                continue

            if line.startswith("data:"):
                data_lines.append(line[len("data:"):].lstrip())
                continue

            # Also accept a raw JSON line, useful for simple streaming APIs.
            if line.startswith("{"):
                should_stop = process_event(line)
                if should_stop:
                    return

        # Process a final event that did not end with a blank line.
        if data_lines:
            process_event("\\n".join(data_lines))

        if not received_event:
            st.session_state.error = (
                "We couldn't receive a response from the server. "
                "Please try again in a few moments."
            )

            if st.session_state.review_plan is not None:
                st.session_state.review_submitted = False
                st.session_state.workflow_waiting_for_review = True

    finally:
        response.close()


# ==================================================
# API: GENERATE BLOG
# ==================================================
def generate_blog(topic):

    try:
        response = api_request(
            "POST",
            f"{API_URL}/generate",
            json={"topic": topic},
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("Invalid response from blog generation API.")

        thread_id = data.get("thread_id")

        if not thread_id:
            raise ValueError("Missing thread ID")

        st.session_state.thread_id = thread_id
        st.session_state.job_status = data.get("status", "queued")
        st.session_state.last_event_id = 0
        st.session_state.error = None
        st.session_state.generation_notice = None

    except requests.exceptions.HTTPError as exc:
        st.session_state.job_status = "failed"
        st.session_state.error = get_backend_error_message(
            exc.response,
            "We couldn't start generating your blog. Please try again.",
        )
    except requests.exceptions.RequestException as exc:
        st.session_state.job_status = "failed"
        st.session_state.error = show_user_friendly_error(
            exc,
            action="start generating your blog",
        )

    except (ValueError, KeyError, TypeError):
        st.session_state.job_status = "failed"
        st.session_state.error = (
            "We couldn't start generating your blog. "
            "Please try again."
        )


# ==================================================
# API: SUBMIT HUMAN REVIEW
# ==================================================


def submit_review(decision, edited_plan=None):

    if not st.session_state.thread_id:
        st.session_state.error = (
            "We couldn't submit your review. "
            "Please refresh the page and try again."
        )
        st.session_state.review_submitted = False
        return

    try:
        payload = {
            "thread_id": st.session_state.thread_id,
            "review": decision,
            "edited_plan": edited_plan,
        }

        if decision == "edit" and edited_plan is not None:
            st.session_state.review_plan = edited_plan

        response = requests.post(
            f"{API_URL}/review",
            json=payload,
            headers=api_headers(),
            timeout=30,
        )

        response.raise_for_status()

        data = response.json()

        if (
            not isinstance(data, dict)
            or data.get("thread_id") != st.session_state.thread_id
        ):
            raise ValueError("Invalid review response")

        st.session_state.job_status = data.get("status", "running")
        st.session_state.error = None
        st.session_state.review_submitted = True
        st.session_state.workflow_waiting_for_review = False

        st.session_state.draft_blog = None
        st.session_state.generated_blog = None
        st.session_state.sections_prepared = False
        st.session_state.draft_preparing = False

        st.session_state.critique_started = False
        st.session_state.critique_score = None
        st.session_state.critique_completed = False

        st.rerun()
        show_stages()


    # REPLACE YOUR EXISTING EXCEPT BLOCKS WITH THESE

    except requests.exceptions.HTTPError as exc:

        response = exc.response

        logging.error(
            "Review submission failed | Status: %s | Response: %s",
            response.status_code if response else "Unknown",
            response.text if response else str(exc),
        )

        try:
            error_data = response.json()
            detail = error_data.get("detail", "")
        except (ValueError, AttributeError):
            detail = ""

        st.session_state.error = (
            detail
            if detail
            else "We couldn't submit your review. Please try again."
        )

        st.session_state.review_submitted = False

    except requests.exceptions.RequestException as exc:

        logging.exception("Review request failed: %s", exc)

        st.session_state.error = show_user_friendly_error(
            exc,
            action="submit your review",
        )

        st.session_state.review_submitted = False

    except (ValueError, KeyError, TypeError):

        logging.exception("Invalid review response")

        st.session_state.error = (
            "We couldn't process your review. Please try again."
        )

        st.session_state.review_submitted = False


def cancel_active_generation():
    """Cancel the current blog generation if it is still active."""

    thread_id = st.session_state.get("thread_id")
    job_status = st.session_state.get("job_status")

    terminal_statuses = {"completed", "failed", "cancelled"}
    active_statuses = {
        "queued",
        "running",
        "waiting_for_review",
        "cancellation_requested",
    }

    if job_status in terminal_statuses:
        return job_status

    if not thread_id:
        st.session_state.error = (
            "There is no active generation job to stop. "
            "Refresh the page and try again."
        )
        return None

    if job_status in active_statuses:
        return cancel_blog_generation(thread_id)

    st.session_state.error = (
        "The generation status is unknown, so it could not be stopped. "
        "Refresh the page and try again."
    )
    return None


# ==================================================
# RESET WORKFLOW
# ==================================================

def reset_generation(started=True):

    st.session_state.thread_id = None

    st.session_state.job_status = None
    st.session_state.last_event_id = 0

    st.session_state.review_plan = None
    st.session_state.review_submitted = False
    st.session_state.edit_mode = False

    st.session_state.completed_stages = []

    st.session_state.current_stage = STAGE_ALIASES["router"]

    st.session_state.draft_blog = None
    st.session_state.generated_blog = None

    st.session_state.sections_prepared = False
    st.session_state.draft_preparing = False

    st.session_state.critique_started = False
    st.session_state.critique_score = None
    st.session_state.critique_completed = False

    st.session_state.error = None

    st.session_state.generation_notice = None
    st.session_state.new_blog_pending = False
    st.session_state.generation_started = started

    st.session_state.workflow_waiting_for_review = False
    st.session_state.router_needs_research = None
    st.session_state.researched_urls = []

    st.session_state.section_tasks = []
    st.session_state.section_progress = {}


def start_new_blog():
    reset_generation(started=False)
    st.session_state.scroll_to_progress = False
    st.session_state.clear_topic_on_next_run = True


# ==================================================
# GENERATE BUTTON ACTION
# ==================================================

if generate_button:

    reset_generation()

    show_stages()

    starting_placeholder.info(
        "Starting blog generation..."
    )

    with st.spinner("Connecting to the workflow..."):
        generate_blog(topic)

    st.rerun()


# Keep the progress dashboard visible after full-app reruns while the
# background job is being polled.
if (
    st.session_state.generation_started
    or st.session_state.completed_stages
):
    show_stages()


# ==================================================
# GENERATION CONTROLS
# ==================================================

# Render persisted progress after full-app reruns triggered by the monitor fragment.
# Generation controls
current_status = st.session_state.get("job_status")
terminal_statuses = {"completed", "failed", "cancelled"}
active_statuses = {
    "queued",
    "running",
    "waiting_for_review",
    "cancellation_requested",
}

if (
    st.session_state.get("generation_started", False)
    or current_status in terminal_statuses
):

    if current_status in active_statuses and st.session_state.new_blog_pending:
        st.info(
            "Stopping the current generation before starting a new blog..."
        )

    elif current_status in active_statuses:

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "⏹ Stop Generation",
                key="stop_generation",
                use_container_width=True,
                disabled=current_status == "cancellation_requested",
            ):
                cancellation_status = cancel_active_generation()
                if cancellation_status == "cancellation_requested":
                    st.session_state.job_status = cancellation_status
                    st.session_state.generation_notice = (
                        "Stop requested. Waiting for the backend to stop "
                        "the current workflow step."
                    )
                    st.session_state.error = None
                    st.rerun()
                elif cancellation_status == "cancelled":
                    st.session_state.job_status = "cancelled"
                    st.session_state.generation_started = False
                    st.session_state.generation_notice = (
                        "Blog generation was cancelled."
                    )
                    st.session_state.error = None
                    st.rerun()
                elif cancellation_status in {"completed", "failed"}:
                    st.session_state.generation_notice = (
                        "The job finished before the stop request took "
                        "effect. Checking its final result..."
                    )
                    st.session_state.job_status = "running"
                    st.rerun()
                else:
                    st.warning(
                        st.session_state.get("error")
                        or "Unable to stop generation. Please try again."
                    )

        with col2:
            if st.button(
                "＋ New Blog",
                key="new_blog",
                use_container_width=True,
            ):

                cancellation_status = cancel_active_generation()
                if cancellation_status in {"completed", "failed", "cancelled"}:
                    start_new_blog()
                    st.rerun()
                elif cancellation_status == "cancellation_requested":
                    st.session_state.job_status = cancellation_status
                    st.session_state.new_blog_pending = True
                    st.session_state.generation_notice = (
                        "A new blog will be ready when the current job "
                        "has stopped."
                    )
                    st.session_state.error = None
                    st.rerun()
                else:
                    st.warning(
                        st.session_state.get("error")
                        or "We couldn't stop the previous generation. "
                        "Please try again."
                    )

    elif current_status in terminal_statuses:
        if st.button(
            "＋ New Blog",
            key="new_blog",
            type="primary",
        ):
            start_new_blog()
            st.rerun()

# AUTOMATIC BACKGROUND JOB MONITORING
if (
    st.session_state.get("thread_id")
    and st.session_state.get("job_status")
    not in ("completed", "failed", "cancelled")
):
    monitor_generation()

# ==================================================
# HUMAN REVIEW UI
# ==================================================

if st.session_state.review_plan:

    with review_placeholder.container():

        st.divider()

        st.subheader("👤 Human Review")

        if not st.session_state.review_submitted:
            st.info(
                "Your blog plan is ready. "
                "Review it before the writing process begins."
            )

        plan = st.session_state.review_plan

        # ------------------------------------------
        # EDIT MODE
        # ------------------------------------------

        if st.session_state.edit_mode:

            st.write(
                "Update the fields below. "
                "Leave unchanged values as they are."
            )

            submitted, edited_plan = edit_plan_form(plan)

            if submitted:

                st.session_state.review_submitted = True

                with st.spinner("Submitting edited plan..."):

                    submit_review(
                        "edit",
                        edited_plan,
                    )

                st.session_state.scroll_to_progress = True

                st.rerun()

            if st.button("Cancel Editing"):

                st.session_state.edit_mode = False

                st.rerun()

        # ------------------------------------------
        # NORMAL REVIEW MODE
        # ------------------------------------------

        elif not st.session_state.review_submitted:

            display_plan(plan)

            st.divider()

            col1, col2, col3 = st.columns(3)

            with col1:

                if st.button(
                    "Approve Plan",
                    type="primary",
                    use_container_width=True,
                ):

                    st.session_state.review_submitted = True

                    with st.spinner("Submitting approval..."):

                        submit_review("approve")

                    st.session_state.scroll_to_progress = True

                    st.rerun()

            with col2:

                if st.button(
                    "Reject Plan",
                    use_container_width=True,
                ):

                    st.session_state.review_submitted = True

                    with st.spinner("Generating a new plan..."):

                        submit_review("reject")

                    st.session_state.scroll_to_progress = True

                    st.rerun()
            with col3:

                if st.button(
                    "Edit Plan",
                    use_container_width=True,
                ):

                    st.session_state.edit_mode = True

                    st.rerun()

        # ------------------------------------------
        # WAITING FOR WORKFLOW
        # ------------------------------------------

        else:

            st.success(
                "Your review decision has been submitted."
            )

            st.info(
                "Waiting for the workflow to continue..."
            )


# ==================================================
# DRAFT PREVIEW
# ==================================================

if (
    st.session_state.draft_preparing
    and not st.session_state.draft_blog
):

    with draft_placeholder.container():

        st.divider()

        st.subheader("📄 Preparing Blog Draft")

        st.info(
            "Your blog sections have been prepared. "
            "The initial draft is now being generated..."
        )

# ==================================================
# CRITIQUE EVALUATION
# ==================================================

if (
    st.session_state.critique_started
    and not st.session_state.critique_completed
):

    with critique_placeholder.container():

        st.divider()

        st.subheader("🔍 Critique Evaluation")

        st.info(
            "The critique agent is evaluating the generated draft. "
            "Checking content quality, accuracy, structure "
            "and readability..."
        )


if st.session_state.critique_completed:

    with critique_placeholder.container():

        st.divider()

        st.subheader("🔍 Critique Evaluation")

        st.success(
            f"✓ Critique evaluation completed! "
            f"Your blog received a score of "
            f"{st.session_state.critique_score}/10."
        )


# ==================================================
# CURRENT STATUS
# ==================================================

if (
    st.session_state.generation_started
    or st.session_state.get("job_status")
    in {"completed", "failed", "cancelled"}
):

    with status_placeholder.container():

        if st.session_state.error:

            st.error(st.session_state.error)

        elif st.session_state.get("job_status") == "cancelled":

            st.warning(
                st.session_state.generation_notice
                or "Blog generation was cancelled."
            )

        elif st.session_state.generated_blog:

            st.success("Blog generated successfully!")

        elif st.session_state.generation_notice:

            st.info(st.session_state.generation_notice)

        elif (
            st.session_state.review_plan
            and not st.session_state.review_submitted
        ):

            st.warning("Waiting for human review.")

        elif st.session_state.workflow_waiting_for_review:

            st.warning("Waiting for human review.")

        elif st.session_state.critique_started:

            st.info("Critique agent is evaluating the draft...")

        elif st.session_state.draft_preparing:

            st.info("Preparing the initial blog draft...")

        elif st.session_state.current_stage:

            st.info(
                f"Currently running: "
                f"{st.session_state.current_stage}"
            )

        elif st.session_state.completed_stages:

            st.info("Workflow is continuing...")

        else:

            st.info("Waiting for workflow events...")


# ==================================================
# ERROR DISPLAY
# ==================================================

if (
    st.session_state.error
    and st.session_state.get("job_status") != "failed"
):
    show_temporary_error(st.session_state.error, duration=3)
    st.session_state.error = None


# ==================================================
# FINAL GENERATED BLOG
# ==================================================

if st.session_state.generated_blog:

    with blog_placeholder.container():

        st.divider()

        st.subheader("📝 Final Generated Blog")

        st.success(
            "Your blog has been successfully generated "
            "and reviewed by the critique agent!"
        )

        if st.session_state.critique_score is not None:

            st.markdown(
                f"**Final critique score: "
                f"{st.session_state.critique_score}/10**"
            )

        with st.container(border=True):

            st.markdown(
                st.session_state.generated_blog
            )

        st.download_button(
            label="⬇️ Download Blog",
            data=st.session_state.generated_blog,
            file_name="generated_blog.md",
            mime="text/markdown",
            use_container_width=True,
        )



# ==================================================
# MARKDOWN ASSISTANT - API CONFIGURATION
# ==================================================

# Expected backend endpoints:
# GET  /api/blog/chat/documents
# POST /api/blog/chat/
#
# Document-list response:
# {"documents": [{"id": "...", "title": "...", "version": 1}]}
#
# Chat request:
# {"file_id": "...", "question": "...", "top_k": 4}
#
# Chat response:
# {"answer": "...", "sources": [...]}


CHAT_API_URL = f"{API_URL}/chat"
CHAT_DOCUMENTS_URL = f"{CHAT_API_URL}/documents"
CHAT_CONVERSATIONS_URL = f"{CHAT_API_URL}/conversations"



def get_or_create_chat_conversation(file_id: str):
    """Get or create a conversation for a Markdown file."""

    response = api_request(
        "POST",
        CHAT_CONVERSATIONS_URL,
        json={"file_id": file_id},
        timeout=20,
    )

    response.raise_for_status()

    return response.json()


def load_chat_history(file_id: str):
    """Load the persistent conversation history for a Markdown file."""

    try:
        conversation = get_or_create_chat_conversation(file_id)

        conversation_id = conversation["conversation_id"]

        st.session_state.chat_conversations[file_id] = conversation_id

        response = api_request(
            "GET",
            f"{CHAT_CONVERSATIONS_URL}/{conversation_id}/history",
            timeout=20,
        )

        response.raise_for_status()

        payload = response.json()
        messages = []

        for job in payload.get("messages", []):

            messages.append({
                "role": "user",
                "content": job["question"],
            })

            if job.get("answer"):
                messages.append({
                    "role": "assistant",
                    "content": job["answer"],
                    "sources": job.get("sources", []),
                })

            elif job.get("status") in {"queued", "processing"}:

                job_id = job["id"]

                messages.append({
                    "role": "assistant",
                    "content": "Your answer is being generated...",
                    "job_id": job_id,
                    "status": job["status"],
                })

                st.session_state.pending_chat_jobs.setdefault(
                    job_id,
                    {
                        "file_id": file_id,
                        "question": job["question"],
                    },
                )

            elif job.get("status") == "failed":
                messages.append({
                    "role": "assistant",
                    "content": (
                        "Sorry, we couldn't generate an answer "
                        "for this question. Please try asking again."
                    ),
                })

        st.session_state.chat_messages_by_file[file_id] = messages
        st.session_state.chat_error = None

        return messages

    except requests.exceptions.RequestException as exc:
        st.session_state.chat_error = show_user_friendly_error(
            exc,
            action="load your chat history",
        )
        return None

    except (ValueError, KeyError, TypeError):
        st.session_state.chat_error = (
            "We couldn't load this conversation. "
            "Please refresh and try again."
        )
        return None



def load_chat_documents(force_refresh=False):
    """Load saved Markdown files for the chatbot's document selector."""

    if (
        st.session_state.chat_documents_loaded
        and not force_refresh
    ):
        return

    try:
        response = api_request(
            "GET",
            CHAT_DOCUMENTS_URL,
            timeout=20,
        )

        response.raise_for_status()
        payload = response.json()

        if isinstance(payload, list):
            documents = payload
        elif isinstance(payload, dict):
            documents = payload.get("documents", [])
        else:
            raise ValueError("Invalid document response")

        if not isinstance(documents, list):
            raise ValueError("Invalid document list")

        st.session_state.chat_documents = [
            document
            for document in documents
            if isinstance(document, dict)
            and document.get("id") is not None
        ]

        st.session_state.chat_documents_loaded = True
        st.session_state.chat_error = None

        available_ids = {
            str(document["id"])
            for document in st.session_state.chat_documents
        }

        selected_id = st.session_state.selected_chat_file_id

        if (
            selected_id is not None
            and str(selected_id) not in available_ids
        ):
            st.session_state.selected_chat_file_id = None
            st.session_state.chat_messages = []

    except requests.exceptions.RequestException as exc:
        st.session_state.chat_error = show_user_friendly_error(
            exc,
            action="load your saved blogs",
        )

    except (ValueError, KeyError, TypeError):
        st.session_state.chat_error = (
            "We couldn't load your saved blogs. "
            "Please refresh and try again."
        )


@st.fragment(run_every="2s")
def poll_pending_chat_jobs():
    """Poll all pending chat jobs and update their messages."""

    completed_any = False

    pending_jobs = list(
        st.session_state.pending_chat_jobs.items()
    )

    for job_id, job_data in pending_jobs:

        try:
            response = api_request(
                "GET",
                f"{CHAT_API_URL}/jobs/{job_id}",
                timeout=30,
            )

            response.raise_for_status()
            payload = response.json()

            status = payload.get("status")

            if status in {"queued", "processing"}:
                continue

            file_id = job_data["file_id"]

            messages = st.session_state.chat_messages_by_file.get(
                file_id, []
            )

            for message in messages:

                if message.get("job_id") == job_id:

                    if status == "completed":
                        message["content"] = (
                            payload.get("answer")
                            or "No answer was generated."
                        )
                        message["sources"] = payload.get("sources", [])

                    elif status == "failed":
                        message["content"] = (
                            "Sorry, we couldn't generate an answer. "
                            "Please try asking your question again."
                        )

                    message["status"] = status
                    break

            st.session_state.pending_chat_jobs.pop(job_id, None)

            if st.session_state.selected_chat_file_id == file_id:
                st.session_state.chat_messages = messages

            completed_any = True

        except requests.exceptions.RequestException:
            # Retry automatically during the next polling cycle.
            continue

        except (ValueError, KeyError, TypeError):
            # Keep the job pending so the next poll can retry.
            continue

    if completed_any:
        st.rerun(scope="app")


def send_chat_message(question):

    selected_file_id = st.session_state.selected_chat_file_id

    if not selected_file_id:
        st.session_state.chat_error = (
            "Please select a saved blog before asking a question."
        )
        return

    question = question.strip()

    if not question:
        st.session_state.chat_error = (
            "Please enter a question before sending."
        )
        return

    if st.session_state.get("chat_submission_in_progress", False):
        return

    st.session_state.chat_submission_in_progress = True

    try:
        response = api_request(
            "POST",
            CHAT_API_URL,
            json={
                "file_id": selected_file_id,
                "question": question,
                "top_k": 4,
            },
            timeout=(10, 30),
        )

        response.raise_for_status()
        payload = response.json()

        job_id = payload["job_id"]

        messages = st.session_state.chat_messages_by_file.setdefault(
            selected_file_id,
            [],
        )

        messages.append({
            "role": "user",
            "content": question,
        })

        messages.append({
            "role": "assistant",
            "content": "Your answer is being generated...",
            "job_id": job_id,
            "status": payload.get("status", "queued"),
        })

        st.session_state.pending_chat_jobs[job_id] = {
            "file_id": selected_file_id,
            "question": question,
        }

        st.session_state.chat_messages = messages
        st.session_state.chat_error = None

    except requests.exceptions.RequestException as exc:
        st.session_state.chat_error = show_user_friendly_error(
            exc,
            action="send your question",
        )

    except (ValueError, KeyError, TypeError):
        st.session_state.chat_error = (
            "We couldn't send your question. "
            "Please try again."
        )

    finally:
        st.session_state.chat_submission_in_progress = False


poll_pending_chat_jobs()

# ==================================================
# FLOATING MARKDOWN ASSISTANT
# ==================================================

with st.container(key="markdown_assistant"):
    with st.popover("🤖"):
        st.markdown(
            '<div class="markdown-assistant-heading">'
            'Markdown Assistant</div>'
            '<div class="markdown-assistant-subtitle">'
            'Ask questions about your previously generated blogs'
            '</div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "↻ Refresh files",
            key="refresh_chat_documents",
            use_container_width=True,
        ):
            load_chat_documents(force_refresh=True)

        load_chat_documents()

        if st.session_state.chat_error:
            show_temporary_error(
                st.session_state.chat_error,
                duration=3,
            )
            st.session_state.chat_error = None

        documents = st.session_state.chat_documents

        if not documents and not st.session_state.chat_error:
            st.info(
                "No saved Markdown files are available yet. "
                "Generate a blog first, then refresh this list."
            )
        else:
            document_by_id = {
                str(document["id"]): document
                for document in documents
            }

            document_ids = list(document_by_id.keys())

            current_selected = st.session_state.selected_chat_file_id
            if current_selected is not None:
                current_selected = str(current_selected)

            selected_index = (
                document_ids.index(current_selected)
                if current_selected in document_ids
                else None
            )

            selected_id = st.selectbox(
                "Which Markdown file would you like to discuss?",
                options=document_ids,
                index=selected_index,
                placeholder="Select a generated Markdown file",
                format_func=lambda document_id: (
                    f"{document_by_id[document_id].get('title', 'Untitled')}"
                    f" (v{document_by_id[document_id].get('version', 1)})"
                ),
                key="chat_document_selector",
            )

            
            if selected_id != st.session_state.selected_chat_file_id:

                st.session_state.selected_chat_file_id = selected_id

                if selected_id is not None:

                    # Always refresh history from the backend when switching documents
                    messages = load_chat_history(selected_id)

                    if messages is not None:
                        st.session_state.chat_messages = messages

                    else:
                        # Fall back to cached history if the backend request fails
                        st.session_state.chat_messages = (
                            st.session_state.chat_messages_by_file.get(selected_id, [])
                        )

                    # Add greeting only when there is no previous history
                    if not st.session_state.chat_messages:
                        st.session_state.chat_messages = [{
                            "role": "assistant",
                            "content": (
                                "Hello! Ask me anything about this Markdown file. "
                                "I will use only its content to answer."
                            ),
                        }]

                    st.session_state.chat_messages_by_file[selected_id] = (
                        st.session_state.chat_messages
                    )

                else:
                    st.session_state.chat_messages = []


            if selected_id is None:
                st.info("Select a Markdown file to start chatting.")
            else:
                if not st.session_state.chat_messages:
                    st.session_state.chat_messages.append({
                        "role": "assistant",
                        "content": (
                            "Hello! Ask me anything about this Markdown file. "
                            "I will use only its content to answer."
                        ),
                    })

                
                st.divider()

                # 1. Display existing conversation
                for message in st.session_state.chat_messages:

                    with st.chat_message(message["role"]):
                        st.markdown(message["content"])

                        sources = message.get("sources", [])
                        if sources:
                            with st.expander("Sources"):
                                for source_index, source in enumerate(
                                    sources,
                                    start=1,
                                ):
                                    title = source.get(
                                        "title",
                                        "Selected Markdown file",
                                    )
                                    chunk_index = source.get("chunk_index")

                                    st.caption(
                                        f"{source_index}. {title}"
                                        + (
                                            f" — chunk {chunk_index}"
                                            if chunk_index is not None
                                            else ""
                                        )
                                    )


                # 2. Reserve space for temporary messages
                response_placeholder = st.empty()


                # 3. Create only ONE chat form
                with st.form(
                    "markdown_assistant_chat_form",
                    clear_on_submit=True,
                ):
                    chat_question = st.text_input(
                        "Your question",
                        placeholder="Ask something about this Markdown...",
                        label_visibility="collapsed",
                    )

                    send_button = st.form_submit_button(
                        "Send",
                        type="primary",
                        use_container_width=True,
                    )


                # 4. Handle message submission
                if send_button and chat_question.strip():

                    with response_placeholder.container():

                        with st.chat_message("user"):
                            st.markdown(chat_question)

                        st.info("Searching in the selected Markdown...")

                    send_chat_message(chat_question)

                    st.rerun()