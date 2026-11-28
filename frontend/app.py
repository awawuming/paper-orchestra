# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import streamlit as st
import os
import json
import sys
import time
import threading
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from dotenv import load_dotenv
import subprocess
import shutil
import tempfile
import datetime
import io
import zipfile
from streamlit.runtime.scriptrunner import add_script_run_ctx
import signal
import ctypes
from frontend_utils import send_notification_email

load_dotenv()

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from methods.paper_writer import write_single_paper
from utils.pdf_utils import pdf_to_grid_images

st.set_page_config(
    page_title="Paper Orchestra - AI Paper Writer",
    page_icon="🎻",
    layout="wide",
    initial_sidebar_state="expanded",
)


def apply_custom_css():
    st.markdown(
        """
    <style>
        :root {
            --bg: #0b1220;
            --bg-soft: #0f1729;
            --panel: #121c2f;
            --panel-hover: #1b2a44;
            --border: #26344d;
            --border-strong: #3b4f6d;
            --text: #e6edf7;
            --muted: #9fb0c7;
            --accent: #60a5fa;
            --accent-strong: #3b82f6;
            --success: #34d399;
        }

        .stApp {
            background:
                radial-gradient(1100px 700px at 12% -10%, #172554 0%, transparent 55%),
                radial-gradient(900px 600px at 100% 0%, #0d2b3f 0%, transparent 50%),
                var(--bg);
            color: var(--text);
        }
        html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            background: transparent;
            color: var(--text);
        }
        [data-testid="stHeader"] {
            background: rgba(11, 18, 32, 0.72);
            backdrop-filter: blur(8px);
            border-bottom: 1px solid rgba(38, 52, 77, 0.6);
        }
        [data-testid="stToolbar"] { color: var(--text); }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f1729 0%, #0a111f 100%);
            border-right: 1px solid var(--border);
        }
        [data-testid="stSidebar"] * { color: var(--text); }

        h1, h2, h3, h4, h5, h6 { color: #f8fafc !important; letter-spacing: -0.01em; }
        p, li, label, .stMarkdown { color: var(--text); }
        a { color: #7dd3fc !important; }
        hr { border-color: var(--border) !important; }

        .card, .gallery-item {
            background: linear-gradient(180deg, rgba(24, 35, 57, 0.96), rgba(18, 28, 47, 0.96));
            border: 1px solid var(--border);
            border-radius: 12px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
        }
        .card { padding: 2rem; margin-bottom: 1.5rem; }
        .gallery-item { padding: 1rem; text-align: center; }

        .timeline-container { padding: 1rem; }
        .timeline-item {
            border-left: 2px solid var(--border);
            padding-left: 1.5rem;
            position: relative;
            margin-bottom: 1.5rem;
        }
        .timeline-item.active { border-left-color: var(--accent); }
        .timeline-item.finished { border-left-color: var(--success); }
        .timeline-icon {
            position: absolute; left: -11px; top: 0;
            width: 20px; height: 20px; border-radius: 50%;
            background: var(--bg-soft); border: 2px solid var(--border-strong);
            display: flex; align-items: center; justify-content: center;
            font-size: 0.75rem; color: var(--muted);
        }
        .timeline-item.active .timeline-icon {
            border-color: var(--accent);
            background: rgba(96, 165, 250, 0.16);
            color: #bfdbfe;
        }
        .timeline-item.finished .timeline-icon {
            border-color: var(--success);
            background: var(--success);
            color: #052e16;
        }

        .stButton > button, .stDownloadButton > button,
        [data-testid="stFormSubmitButton"] > button {
            background: #17233a !important;
            color: #dbeafe !important;
            border: 1px solid var(--border-strong) !important;
            border-radius: 8px !important;
            font-weight: 600;
            transition: all 0.2s ease;
        }
        .stButton > button:hover, .stDownloadButton > button:hover,
        [data-testid="stFormSubmitButton"] > button:hover {
            background: var(--panel-hover) !important;
            border-color: #4b6a94 !important;
            color: #ffffff !important;
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(0, 0, 0, 0.28);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563eb, #1d4ed8) !important;
            color: #ffffff !important;
            border: none !important;
            box-shadow: 0 6px 18px rgba(37, 99, 235, 0.35) !important;
        }
        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #3b82f6, #2563eb) !important;
        }
        .stButton > button:disabled, .stDownloadButton > button:disabled {
            background: #111a2b !important;
            color: #5b6b82 !important;
            border-color: #223049 !important;
        }

        .stTextInput input, .stTextArea textarea, .stNumberInput input,
        div[data-baseweb="input"], div[data-baseweb="base-input"],
        div[data-baseweb="textarea"], div[data-baseweb="select"] > div {
            background-color: var(--bg-soft) !important;
            color: var(--text) !important;
            border-color: var(--border-strong) !important;
            border-radius: 8px !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 1px rgba(96, 165, 250, 0.35) !important;
        }
        ::placeholder { color: #6b7f99 !important; opacity: 1; }
        div[data-baseweb="popover"], ul[role="listbox"] { background: #111c30 !important; }
        li[role="option"] { color: var(--text) !important; }
        li[role="option"]:hover, li[aria-selected="true"] { background: var(--panel-hover) !important; }

        [data-testid="stFileUploaderDropzone"] {
            background: var(--bg-soft) !important;
            border: 1px dashed var(--border-strong) !important;
            border-radius: 10px !important;
        }
        [data-testid="stFileUploaderDropzone"] button {
            background: #17233a !important;
            color: #dbeafe !important;
            border-color: var(--border-strong) !important;
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 6px;
            border-bottom: 1px solid var(--border);
        }
        .stTabs [data-baseweb="tab"] {
            color: var(--muted);
            background: transparent;
            border-radius: 8px 8px 0 0;
        }
        .stTabs [aria-selected="true"] {
            color: #ffffff !important;
            background: #17233a !important;
        }
        .stTabs [data-baseweb="tab-highlight"] { background: var(--accent) !important; }

        pre, code, [data-testid="stCodeBlock"] {
            background: #0b1322 !important;
            color: #cbd5e1 !important;
            border: 1px solid var(--border) !important;
            border-radius: 8px;
        }
        [data-testid="stExpander"] {
            background: var(--bg-soft);
            border: 1px solid var(--border);
            border-radius: 10px;
        }
        [data-testid="stMetric"] {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px;
        }
        [data-testid="stAlert"] p { color: inherit !important; }

        /* On narrow desktop windows Streamlit overlays the sidebar on top of
           the page. Push the main column to the right so content stays visible. */
        @media (min-width: 700px) and (max-width: 1024px) {
            [data-testid="stSidebar"][data-collapsed="false"] ~ div [data-testid="stMain"] {
                left: 300px !important;
                width: calc(100% - 300px) !important;
                transition: left 0.2s ease, width 0.2s ease;
            }
        }

        ::-webkit-scrollbar { width: 10px; height: 10px; }
        ::-webkit-scrollbar-track { background: var(--bg); }
        ::-webkit-scrollbar-thumb {
            background: #2a3a55;
            border-radius: 8px;
            border: 2px solid var(--bg);
        }
        ::-webkit-scrollbar-thumb:hover { background: #3b4f6d; }
    </style>
    """,
        unsafe_allow_html=True,
    )


apply_custom_css()


# Session State Initialization
def initialize_session_state():
    default_states = {
        "locked": False,
        "running": False,
        "progress": 0,
        "hide_inputs": False,
        "logs": {
            "Outline Generation": "",
            "Literature Review": "",
            "Figure Plotting": "",
            "Section Writing": "",
            "Content Refinement": "",
        },
        "current_step": 0,
        "figures": [],
        "figure_counter": 0,
        "generated_figures": [],
        "run_directory": None,
        "email_confirmed": False,
        "error_message": "",
    }
    for state_key, default_value in default_states.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = default_value


initialize_session_state()


def render_sidebar():
    st.sidebar.title("🎻 Configuration")

    if st.sidebar.button("Load CVPR Example", disabled=st.session_state.locked):
        examples_directory = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "examples"
        )
        javascript_object_notation_path = os.path.join(
            examples_directory, "cvpr_example.json"
        )
        try:
            with open(javascript_object_notation_path, "r") as file_object:
                example_data = json.load(file_object)
            st.session_state.idea_text_main = example_data.get("idea", "")
            st.session_state.log_text_main = example_data.get("log", "")

            figure_path = example_data.get("figure_path")
            figure_caption = example_data.get("figure_caption", "")
            if figure_path:
                full_figure_path = os.path.join(examples_directory, figure_path)
                if os.path.exists(full_figure_path):
                    st.session_state.figures = [
                        {
                            "file": full_figure_path,
                            "name": figure_path,
                            "caption": figure_caption,
                        }
                    ]

            st.sidebar.success("🎉 Example loaded successfully!")
            time.sleep(1)
            st.rerun()
        except Exception as exception_object:
            st.sidebar.error(f"Error loading example: {exception_object}")

    models = [
        "gemini-3.1-pro-preview",
        "gemini-3-flash-preview",
        "opencode-go/kimi-k3.1-pro",
        "opencode-go/kimi-k3",
        "opencode-go/glm-5.3",
        "opencode-go/deepseek-v4.1-flash",
        "opencode-go/deepseek-v4-pro",
        "opencode-go/gemini-4-argon",
    ]
    # If the user only configured OpenCode Go, default to a Go model instead of
    # a Gemini model that would fail immediately.
    has_gemini = bool(os.getenv("GEMINI_API_KEY") or os.getenv("VERTEX_AI_PROJECT"))
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    has_go = bool(
        os.getenv("OPENCODE_API_KEY") or os.getenv("OPENCODE_GO_API_KEY")
    )
    default_model_index = 0
    if not has_gemini and not has_openai and has_go:
        for candidate in (
            "opencode-go/deepseek-v4.1-flash",
            "opencode-go/kimi-k3.1-pro",
        ):
            if candidate in models:
                default_model_index = models.index(candidate)
                break

    selected_model = st.sidebar.selectbox(
        "Select Model",
        models,
        index=default_model_index,
        disabled=st.session_state.locked,
    )

    templates = ["cvpr2025", "iclr2025"]
    selected_template = st.sidebar.selectbox(
        "Select Template", templates, disabled=st.session_state.locked
    )

    plotting_options = ["Yes", "No"]
    enable_plotting = st.sidebar.selectbox(
        "Enable Figure Generation",
        plotting_options,
        index=0,
        disabled=st.session_state.locked,
    )

    st.sidebar.markdown(
        "Your Email (for notification) <span style='color:red'>*</span>",
        unsafe_allow_html=True,
    )
    email_input = st.sidebar.text_input(
        "Email",
        key="email_input",
        label_visibility="collapsed",
        disabled=st.session_state.locked,
    )

    if st.sidebar.button("Confirm Email", disabled=st.session_state.locked):
        if st.session_state.get("email_input"):
            st.session_state.email_confirmed = True
        else:
            st.session_state.email_confirmed = False
            st.sidebar.warning("⚠️ Please enter an email address first.")

    if st.session_state.get("email_confirmed"):
        st.sidebar.success("📧 Email confirmed successfully!")

    return selected_model, selected_template, enable_plotting, email_input


selected_model, selected_template, enable_plotting, email_input = render_sidebar()

# ------------------------------------------------------------------------
# UI COMPONENT FUNCTIONS
# ------------------------------------------------------------------------


def render_gallery_tab():
    st.subheader("Uploaded Figures")
    if not st.session_state.figures:
        if not st.session_state.running:
            st.markdown(
                "<p style='color: #9fb0c7; font-style: italic;'>No figures uploaded yet. Add figures from the input materials section.</p>",
                unsafe_allow_html=True,
            )
        else:
            st.info("ℹ️ No user figures provided for this run.")
    else:
        for index, figure in enumerate(st.session_state.figures):
            st.markdown(
                f'<div class="gallery-item" style="margin-bottom: 1rem;"><p style="font-weight: bold;">{figure["name"]}</p></div>',
                unsafe_allow_html=True,
            )
            st.image(figure["file"], width="stretch")
            new_caption = st.text_input(
                "Edit Caption",
                value=figure["caption"],
                key=f"edit_caption_{index}",
                disabled=st.session_state.locked,
            )
            if new_caption != figure["caption"]:
                st.session_state.figures[index]["caption"] = new_caption
            if st.button(
                "🗑️ Delete Image",
                key=f"delete_figure_{index}",
                disabled=st.session_state.locked,
            ):
                st.session_state.figures.pop(index)
                st.rerun()
            st.markdown("<hr>", unsafe_allow_html=True)

    st.subheader("Generated Figures")
    if st.session_state.get("run_directory"):
        results_path = os.path.join(
            st.session_state.run_directory, "plotting_results.json"
        )
        if os.path.exists(results_path):
            try:
                with open(results_path, "r") as file_object:
                    st.session_state.generated_figures = json.load(file_object)
            except Exception:
                pass

    if st.session_state.get("generated_figures"):
        for figure in st.session_state.generated_figures:
            image_path = os.path.join(
                st.session_state.run_directory, figure.get("image_path", "")
            )
            if os.path.exists(image_path):
                st.markdown(f"**{figure.get('title', 'Figure')}**")
                st.image(image_path, caption=figure.get("caption", ""))
                st.markdown("<hr>", unsafe_allow_html=True)


def render_json_file(file_name, title, failure_message):
    st.subheader(title)
    if st.session_state.get("run_directory"):
        file_path = os.path.join(st.session_state.run_directory, file_name)
        if os.path.exists(file_path):
            try:
                with open(file_path, "r") as file_object:
                    st.json(json.load(file_object))
            except Exception as exception_object:
                st.error(f"Error loading {title.lower()}: {exception_object}")
        elif not st.session_state.running:
            st.info(failure_message)
    else:
        st.info(failure_message)


def render_pdf_and_snapshots(pdf_path, snapshots_directory, download_key):
    if os.path.exists(pdf_path):
        with open(pdf_path, "rb") as file_object:
            st.download_button(
                label="📥 Download PDF",
                data=file_object.read(),
                file_name=os.path.basename(pdf_path),
                mime="application/pdf",
                key=download_key,
            )

        if os.path.exists(snapshots_directory):
            st.markdown("**Snapshots:**")
            image_files = sorted(
                [
                    file
                    for file in os.listdir(snapshots_directory)
                    if file.endswith(".jpg") or file.endswith(".png")
                ]
            )
            if image_files:
                grid_columns = st.columns(3)
                for index, image_file in enumerate(image_files[:3]):
                    with grid_columns[index]:
                        st.image(
                            os.path.join(snapshots_directory, image_file),
                            width="stretch",
                        )


# ------------------------------------------------------------------------
# BACKGROUND EXECUTION POLLING
# ------------------------------------------------------------------------


def handle_live_execution(
    steps, email_input, selected_template, selected_model, enable_plotting
):
    if st.session_state.running:

        if not st.session_state.get("thread_started"):
            if (
                not st.session_state.get("saved_idea")
                or not st.session_state.get("saved_log")
                or not st.session_state.get("email_input")
            ):
                st.session_state.error_message = (
                    "❌ Please fill in all required fields (Idea, Log, and Email)."
                )
                st.session_state.running = False
                st.session_state.locked = False
                st.session_state.hide_inputs = (
                    False  # Fixed: ensures inputs pop back up if validation fails
                )
                st.rerun()
            st.session_state.thread_started = True

            base_directory = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            parent_directory = os.path.dirname(base_directory)
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            run_directory = os.path.join(
                parent_directory, "demo_logs", f"paper_orchestra_run_{timestamp}"
            )
            st.session_state.run_directory = run_directory
            raw_materials_directory = os.path.join(run_directory, "raw_materials")
            figures_directory = os.path.join(raw_materials_directory, "figures")

            os.makedirs(run_directory, exist_ok=True)
            os.makedirs(raw_materials_directory, exist_ok=True)
            os.makedirs(figures_directory, exist_ok=True)

            command = [
                sys.executable,
                "-u",
                os.path.join(base_directory, "paper_writing_cli.py"),
                "--raw_materials_dir",
                raw_materials_directory,
                "--output_dir",
                run_directory,
                "--latex_template_dir",
                os.path.join(base_directory, "templates", selected_template),
                "--writer_model_name",
                selected_model,
                "--reflection_model_name",
                selected_model,
                "--idea_filename",
                "idea_sparse.md",
                "--experimental_log_filename",
                "experimental_log.md",
            ]
            if enable_plotting == "Yes":
                command.extend(
                    [
                        "--use_plotting",
                        "True",
                        "--plotting_model_name",
                        selected_model,
                        "--image_model_name",
                        "gemini-3-pro-image-preview",
                    ]
                )

            def run_pipeline(
                execution_command,
                working_directory,
                steps_list,
                recipient_email,
                idea_content,
                log_content,
                figures_list,
            ):
                try:
                    libc = ctypes.CDLL(None)
                    process_set_parent_death_signal = 1

                    def set_death_signal():
                        libc.prctl(process_set_parent_death_signal, signal.SIGKILL)

                    os.makedirs(run_directory, exist_ok=True)
                    raw_materials_directory = os.path.join(
                        run_directory, "raw_materials"
                    )
                    figures_directory = os.path.join(raw_materials_directory, "figures")

                    os.makedirs(raw_materials_directory, exist_ok=True)
                    os.makedirs(figures_directory, exist_ok=True)

                    with open(
                        os.path.join(raw_materials_directory, "idea_sparse.md"), "w"
                    ) as file_object:
                        file_object.write(idea_content)

                    with open(
                        os.path.join(raw_materials_directory, "experimental_log.md"),
                        "w",
                    ) as file_object:
                        file_object.write(log_content)

                    for figure in figures_list:
                        figure_path = os.path.join(figures_directory, figure["name"])
                        if isinstance(figure["file"], str):
                            shutil.copy(figure["file"], figure_path)
                        else:
                            with open(figure_path, "wb") as file_object:
                                file_object.write(figure["file"].getvalue())

                    process = subprocess.Popen(
                        execution_command,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT,
                        text=True,
                        cwd=working_directory,
                        preexec_fn=set_death_signal,
                    )

                    current_step_name = steps_list[0]
                    st.session_state.current_step = 0

                    while True:
                        line = process.stdout.readline()
                        if not line and process.poll() is not None:
                            break
                        if line:
                            if (
                                "Processing figure:" in line
                                or (
                                    line.strip().startswith("[")
                                    and not line.strip().startswith("[DEBUG]")
                                )
                                or "Figure processing complete" in line
                                or "Saved figures/" in line
                                or "[DEBUG] Starting run_plotting_agent" in line
                            ):
                                st.session_state.logs["Figure Plotting"] += line
                            else:
                                if "Starting Fast Hybrid Literature Agent" in line:
                                    st.session_state.current_step = 1
                                    current_step_name = steps_list[1]
                                elif "Agent SectionWritingAgent starting" in line:
                                    st.session_state.current_step = 2
                                    current_step_name = steps_list[2]
                                elif (
                                    "=== Initial Baseline Review ===" in line
                                    or "Starting dedicated formatting loop" in line
                                ):
                                    st.session_state.current_step = 3
                                    current_step_name = steps_list[3]

                                st.session_state.logs[current_step_name] += line

                    if process.poll() == 0:
                        st.session_state.current_step = len(steps_list)
                        if recipient_email:
                            attachments = []
                            run_dir = st.session_state.run_directory

                            # 1. Final PDF
                            final_pdf = os.path.join(run_dir, "final_paper.pdf")
                            if os.path.exists(final_pdf):
                                attachments.append(final_pdf)

                            # 2. LaTeX Zip
                            latex_writeup = os.path.join(run_dir, "latex_writeup")
                            final_tex = os.path.join(
                                run_dir,
                                "content_refinement_workdir",
                                "final_refined_paper.tex",
                            )

                            if os.path.exists(latex_writeup) and os.path.exists(
                                final_tex
                            ):
                                try:
                                    with tempfile.TemporaryDirectory() as tmp_dir:
                                        zip_source_dir = os.path.join(
                                            tmp_dir, "latex_source"
                                        )
                                        shutil.copytree(latex_writeup, zip_source_dir)

                                        for f_name in [
                                            "template.tex",
                                            "raw_draft_paper.tex",
                                        ]:
                                            f_path = os.path.join(
                                                zip_source_dir, f_name
                                            )
                                            if os.path.exists(f_path):
                                                os.remove(f_path)

                                        shutil.copy(
                                            final_tex,
                                            os.path.join(zip_source_dir, "main.tex"),
                                        )

                                        zip_output_base = os.path.join(
                                            run_dir, "latex_source"
                                        )
                                        shutil.make_archive(
                                            zip_output_base, "zip", zip_source_dir
                                        )

                                        if os.path.exists(zip_output_base + ".zip"):
                                            attachments.append(zip_output_base + ".zip")
                                except Exception as e:
                                    print(f" >> Error preparing latex zip: {e}")
                                    st.session_state.logs[
                                        "Content Refinement"
                                    ] += f"\n❌ Error preparing latex zip: {e}"

                            send_notification_email(
                                recipient_email,
                                "Generated Paper",
                                attachments=attachments,
                            )
                except Exception as exception_object:
                    st.session_state.logs[
                        "Content Refinement"
                    ] += f"\n❌ Error in thread: {exception_object}"
                finally:
                    st.session_state.running = False
                    st.session_state.thread_started = False

            worker_thread = threading.Thread(
                target=run_pipeline,
                args=(
                    command,
                    base_directory,
                    steps,
                    email_input,
                    st.session_state.saved_idea,
                    st.session_state.saved_log,
                    list(st.session_state.figures),
                ),
            )
            add_script_run_ctx(worker_thread)
            worker_thread.start()
            st.rerun()

        time.sleep(2)
        st.rerun()


# ------------------------------------------------------------------------
# MAIN PAGE ROUTING
# ------------------------------------------------------------------------

st.title("🎻 Paper Orchestra Demo")
st.markdown(
    "Demonstrating the automated paper writing process as detailed in [PaperOrchestra](https://arxiv.org/abs/2604.05018)."
)

steps = [
    "Outline Generation",
    "Literature Review",
    "Section Writing",
    "Content Refinement",
]

# ========================================================================
# PHASE 1: INPUT MATERIALS (Only visible when NOT running)
# ========================================================================
if not st.session_state.get("hide_inputs"):
    input_container = st.container()
    with input_container:

        if st.session_state.get("error_message"):
            st.error(st.session_state.error_message)
            st.session_state.error_message = ""

        st.header("📝 Input Materials")
        column_1, column_2 = st.columns(2)

        with column_1:
            st.subheader("💡 Research Idea")
            idea_input_type = st.radio(
                "Idea Input Type",
                ["Text", "Upload"],
                disabled=st.session_state.locked,
                key="idea_input_type_main",
            )
            if idea_input_type == "Text":
                st.markdown(
                    "Enter your idea here <span style='color:red'>*</span>",
                    unsafe_allow_html=True,
                )
                st.text_area(
                    "Idea",
                    key="idea_text_main",
                    label_visibility="collapsed",
                    disabled=st.session_state.locked,
                    height=300,
                )
            else:
                st.markdown(
                    "Upload Idea file (.md/.txt) <span style='color:red'>*</span>",
                    unsafe_allow_html=True,
                )
                uploaded_idea = st.file_uploader(
                    "Upload Idea",
                    type=["md", "txt"],
                    label_visibility="collapsed",
                    disabled=st.session_state.locked,
                    key="idea_uploader_main",
                )
                if uploaded_idea:
                    st.session_state.idea_text_main = uploaded_idea.read().decode(
                        "utf-8"
                    )

        with column_2:
            st.subheader("📊 Experimental Log")
            log_input_type = st.radio(
                "Exp Log Input Type",
                ["Text", "Upload"],
                disabled=st.session_state.locked,
                key="log_input_type_main",
            )
            if log_input_type == "Text":
                st.markdown(
                    "Enter experimental log here <span style='color:red'>*</span>",
                    unsafe_allow_html=True,
                )
                st.text_area(
                    "Exp Log",
                    key="log_text_main",
                    label_visibility="collapsed",
                    disabled=st.session_state.locked,
                    height=300,
                )
            else:
                st.markdown(
                    "Upload Exp Log file (.md/.txt) <span style='color:red'>*</span>",
                    unsafe_allow_html=True,
                )
                uploaded_log = st.file_uploader(
                    "Upload Exp Log",
                    type=["md", "txt"],
                    label_visibility="collapsed",
                    disabled=st.session_state.locked,
                    key="log_uploader_main",
                )
                if uploaded_log:
                    st.session_state.log_text_main = uploaded_log.read().decode("utf-8")

        st.subheader("🖼️ Upload Figures")
        figure_column_1, figure_column_2 = st.columns([1, 2])
        with figure_column_1:
            figure_file = st.file_uploader(
                "Upload figure",
                type=["png", "jpg", "jpeg", "pdf"],
                disabled=st.session_state.locked,
                key=f"figure_uploader_main",
            )
        with figure_column_2:
            figure_caption = st.text_input(
                "Figure Caption",
                disabled=st.session_state.locked,
                key=f"figure_caption_main",
            )

            button_column, _ = st.columns([1, 2])
            with button_column:
                if st.button(
                    "Add Figure",
                    disabled=st.session_state.locked
                    or not figure_file
                    or not figure_caption,
                ):
                    st.session_state.figures.append(
                        {
                            "file": figure_file,
                            "name": figure_file.name,
                            "caption": figure_caption,
                        }
                    )
                    st.session_state.figure_counter += 1
                    st.success("🎉 Figure added successfully! Check the Gallery tab.")
                    time.sleep(3)
                    st.rerun()

        if st.button(
            "🚀 Begin Writing", type="primary", disabled=st.session_state.locked
        ):
            st.session_state.saved_idea = st.session_state.get("idea_text_main")
            st.session_state.saved_log = st.session_state.get("log_text_main")
            st.session_state.locked = True
            st.session_state.running = True
            st.session_state.hide_inputs = True
            st.rerun()

# ========================================================================
# PHASE 2: PROCESSING & TABS (Only visible after clicking start)
# ========================================================================
else:
    if st.session_state.get("running") or st.session_state.get("thread_started"):
        st.info(
            "🚀 Paper generation in progress! This may take 35-45 minutes. Please do not close this tab."
        )
    elif (
        not st.session_state.get("running")
        and st.session_state.get("thread_started", False) is False
    ):
        if st.session_state.get("current_step") == len(steps):
            st.success("🎉 Paper writing complete!")
        elif st.session_state.get("current_step", 0) < len(steps) and any(
            st.session_state.logs.values()
        ):
            st.error("❌ Paper writing failed or stopped unexpectedly. Check logs.")

    tabs_list = [
        "📊 Progress Timeline",
        "📥 Inputs",
        "🖼️ Figures Gallery",
        "📝 Outline",
        "🔗 Citation Map",
        "📈 Refinement Progress",
    ]
    tab_timeline, tab_inputs, tab_gallery, tab_outline, tab_citation, tab_refinement = (
        st.tabs(tabs_list)
    )

    # 1. Timeline Tab
    with tab_timeline:
        st.subheader("Writing Progress")
        for index, step in enumerate(steps):
            state_class, icon = (
                ("finished", "✓")
                if index < st.session_state.current_step
                else (
                    ("active", "⏳")
                    if index == st.session_state.current_step
                    and st.session_state.running
                    else ("", "○")
                )
            )

            if step == "Literature Review" and enable_plotting == "Yes":
                st.markdown(
                    f'<div class="timeline-item {state_class}"><div class="timeline-icon">{icon}</div><p style="font-weight: bold; margin-bottom: 0.25rem;">Literature Review</p></div>',
                    unsafe_allow_html=True,
                )
                with st.expander(
                    "View Literature Logs",
                    expanded=(index == st.session_state.current_step),
                ):
                    if st.session_state.logs["Literature Review"]:
                        st.code(st.session_state.logs["Literature Review"])
                    else:
                        st.text("No logs yet.")

                st.markdown(
                    f'<div class="timeline-item {state_class}"><div class="timeline-icon">{icon}</div><p style="font-weight: bold; margin-bottom: 0.25rem;">Figure Generation</p></div>',
                    unsafe_allow_html=True,
                )
                with st.expander(
                    "View Figure Logs",
                    expanded=(index == st.session_state.current_step),
                ):
                    if st.session_state.logs["Figure Plotting"]:
                        st.code(st.session_state.logs["Figure Plotting"])
                    else:
                        st.text("No logs yet.")
            else:
                st.markdown(
                    f'<div class="timeline-item {state_class}"><div class="timeline-icon">{icon}</div><p style="font-weight: bold; margin-bottom: 0.25rem;">{step}</p></div>',
                    unsafe_allow_html=True,
                )
                with st.expander(
                    f"View Logs for {step}",
                    expanded=(index == st.session_state.current_step),
                ):
                    if st.session_state.logs[step]:
                        st.code(st.session_state.logs[step])
                    else:
                        st.text("No logs yet.")

        if not st.session_state.running and st.session_state.get("run_directory"):
            pdf_path = os.path.join(st.session_state.run_directory, "final_paper.pdf")
            latex_directory = os.path.join(
                st.session_state.run_directory, "latex_writeup"
            )

            if os.path.exists(pdf_path) or os.path.exists(latex_directory):
                st.markdown("### 📥 Download Results")
                column_download_1, column_download_2 = st.columns(2)

                if os.path.exists(pdf_path):
                    with open(pdf_path, "rb") as file_object:
                        with column_download_1:
                            st.download_button(
                                label="📄 Download Final PDF",
                                data=file_object.read(),
                                file_name="final_paper.pdf",
                                mime="application/pdf",
                                key="download_final_pdf_tab",
                            )

                if os.path.exists(latex_directory):
                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(
                        zip_buffer, "a", zipfile.ZIP_DEFLATED, False
                    ) as zip_file:
                        for root, directories, files in os.walk(latex_directory):
                            for file in files:
                                file_path = os.path.join(root, file)
                                archive_name = os.path.relpath(
                                    file_path, latex_directory
                                )
                                zip_file.write(file_path, archive_name)

                    with column_download_2:
                        st.download_button(
                            label="📦 Download LaTeX Source",
                            data=zip_buffer.getvalue(),
                            file_name="latex_source.zip",
                            mime="application/zip",
                            key="download_final_latex_tab",
                        )

    # 2. Inputs Tab
    with tab_inputs:
        st.header("📥 User Inputs")
        st.markdown(
            "<h3 style='background-color: rgba(239,68,68,0.12); color: #fca5a5; padding: 8px 12px; border-left: 4px solid #ef4444; border-radius: 6px;'>Idea</h3>",
            unsafe_allow_html=True,
        )
        st.markdown(
            st.session_state.get(
                "saved_idea", "*(No input provided or process not started)*"
            )
        )
        st.markdown(
            "<h3 style='background-color: rgba(245,158,11,0.12); color: #fcd34d; padding: 8px 12px; border-left: 4px solid #f59e0b; border-radius: 6px;'>Experimental Log</h3>",
            unsafe_allow_html=True,
        )
        st.markdown(
            st.session_state.get(
                "saved_log", "*(No input provided or process not started)*"
            )
        )

    # 3. Gallery Tab
    with tab_gallery:
        render_gallery_tab()

    # 4. Outline Tab
    with tab_outline:
        render_json_file("outline.json", "Paper Outline", "No outline generated yet.")

    # 5. Citation Map Tab
    with tab_citation:
        render_json_file(
            os.path.join("literature_agent_output", "citation_map.json"),
            "Citation Map",
            "No citation map generated yet.",
        )

    # 6. Refinement Tab
    with tab_refinement:
        st.header("Content & Format Refinement Progress")
        if not st.session_state.get("run_directory"):
            st.info("No refinement progress available yet.")
        else:
            worklog_path = os.path.join(
                st.session_state.run_directory,
                "content_refinement_workdir",
                "content_refinement_worklog.json",
            )

            st.markdown("### Content Refinement")
            columns = st.columns(2)

            initial_pdf_path = os.path.join(
                st.session_state.run_directory,
                "content_refinement_workdir",
                "initial_draft.pdf",
            )
            if os.path.exists(initial_pdf_path):
                with columns[0]:
                    with st.expander("Content Refinement V0 (Initial)"):
                        st.write("Initial draft compiled.")
                        render_pdf_and_snapshots(
                            initial_pdf_path,
                            os.path.join(
                                st.session_state.run_directory,
                                "content_refinement_workdir",
                                "pdf_screenshots",
                                "content_refinement",
                                "v0",
                            ),
                            "download_content_0",
                        )

            if os.path.exists(worklog_path):
                try:
                    with open(worklog_path, "r") as file_object:
                        worklog_data = json.load(file_object)

                    content_versions = list(worklog_data.keys())

                    for index, version_key in enumerate(content_versions):
                        entry = worklog_data[version_key]
                        with columns[(index + 1) % 2]:
                            with st.expander(
                                f"Content Refinement {version_key.upper()}"
                            ):
                                st.write(f"**Outcome:** {entry.get('outcome')}")
                                st.write(f"**Total Gain:** {entry.get('total_gain')}")
                                st.write(f"**Total Drop:** {entry.get('total_drop')}")

                                if "scores_before" in entry and "scores_after" in entry:
                                    st.markdown("**Scores:**")
                                    for axis in [
                                        "Overall",
                                        "Originality",
                                        "Quality",
                                        "Clarity",
                                    ]:
                                        st.write(
                                            f"- {axis}: {entry['scores_before'].get(axis, 0)} -> {entry['scores_after'].get(axis, 0)}"
                                        )

                                render_pdf_and_snapshots(
                                    os.path.join(
                                        st.session_state.run_directory,
                                        "content_refinement_workdir",
                                        f"refined_paper_{version_key}.pdf",
                                    ),
                                    os.path.join(
                                        st.session_state.run_directory,
                                        "content_refinement_workdir",
                                        "pdf_screenshots",
                                        "content_refinement",
                                        version_key,
                                    ),
                                    f"download_content_{version_key}",
                                )

                    final_selected_version = next(
                        (
                            f"V{entry['round']}"
                            for entry in worklog_data.values()
                            if entry.get("outcome")
                            in [
                                "ACCEPTED_SCORE_INCREASE",
                                "ACCEPTED_NEUTRAL_IMPROVEMENT",
                            ]
                        ),
                        "V0 (Initial)",
                    )

                    format_worklog_path = os.path.join(
                        st.session_state.run_directory,
                        "content_refinement_workdir",
                        "format_refinement_worklog.json",
                    )
                    if os.path.exists(format_worklog_path):
                        st.info(
                            f"💡 `Content Refinement {final_selected_version}` is selected at the output of the content refinement phase, now move on to formatting refinement..."
                        )

                        st.markdown("### Format Refinement")

                        format_iterations = []
                        with open(format_worklog_path, "r") as file_object:
                            for version_key, entry in json.load(file_object).items():
                                format_iterations.append(
                                    {
                                        "iteration": int(version_key[1:]),
                                        "feedback": entry.get(
                                            "formatting_feedback", {}
                                        ),
                                        "pdf_path": os.path.join(
                                            st.session_state.run_directory,
                                            "content_refinement_workdir",
                                            f"formatted_candidate_{version_key}.pdf",
                                        ),
                                        "screenshots_directory": os.path.join(
                                            st.session_state.run_directory,
                                            "content_refinement_workdir",
                                            "pdf_screenshots",
                                            "format_refinement",
                                            version_key,
                                        ),
                                    }
                                )

                        format_columns = st.columns(2)

                        with format_columns[0]:
                            with st.expander("Format Refinement V0 (Initial)"):
                                st.write("Input from content refinement phase.")
                                source_pdf_name = (
                                    "initial_draft.pdf"
                                    if final_selected_version == "V0 (Initial)"
                                    else f"refined_paper_v{final_selected_version[1:]}.pdf"
                                )
                                pdf_path = os.path.join(
                                    st.session_state.run_directory,
                                    "content_refinement_workdir",
                                    source_pdf_name,
                                )

                                if os.path.exists(pdf_path):
                                    with open(pdf_path, "rb") as file_object:
                                        st.download_button(
                                            label="📥 Download PDF",
                                            data=file_object.read(),
                                            file_name=source_pdf_name,
                                            mime="application/pdf",
                                            key="download_format_0",
                                        )

                        for index, entry in enumerate(format_iterations):
                            with format_columns[(index + 1) % 2]:
                                with st.expander(
                                    f"Format Refinement V{entry['iteration']}"
                                ):
                                    if "figure_and_tables" in entry["feedback"]:
                                        st.markdown("**Figure & Table Issues:**")
                                        st.json(entry["feedback"]["figure_and_tables"])
                                    render_pdf_and_snapshots(
                                        entry["pdf_path"],
                                        entry["screenshots_directory"],
                                        f"download_format_{entry['iteration']}",
                                    )

                        if os.path.exists(
                            os.path.join(
                                st.session_state.run_directory,
                                "content_refinement_workdir",
                                "final_refined_paper.pdf",
                            )
                        ):
                            if format_iterations:
                                max_iter = max(
                                    entry["iteration"] for entry in format_iterations
                                )
                                st.info(
                                    f"💡 `Format Refinement V{max_iter}` is selected as the final output of this pipeline."
                                )
                            else:
                                st.info(
                                    "💡 `final_refined_paper.pdf` is selected as the final output of this pipeline."
                                )
                        else:
                            st.info(
                                "💡 Refinement pipeline ended without producing a final separated PDF."
                            )

                except Exception as exception_object:
                    st.error(f"Error processing refinement data: {exception_object}")
            elif not st.session_state.running and not os.path.exists(initial_pdf_path):
                st.info("No refinement progress available yet.")

    handle_live_execution(
        steps, email_input, selected_template, selected_model, enable_plotting
    )
