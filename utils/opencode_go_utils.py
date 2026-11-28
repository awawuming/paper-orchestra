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

"""OpenCode Go backend.

OpenCode Go exposes an OpenAI-compatible Chat Completions endpoint at
``https://opencode.ai/inference/go/openai/v1``.  Models are referenced with the
same ``opencode-go/<model-id>`` prefix that OpenCode itself uses, e.g.
``opencode-go/kimi-k3.1-pro``.

Two things are required by the Go gateway and handled here:

* a Bearer API key (``OPENCODE_API_KEY`` / ``OPENCODE_GO_API_KEY``), and
* a stable ``x-opencode-session`` header for every request.

The module is intentionally dependency-light and only imports the OpenAI SDK.
"""

import base64
import os
import threading
import uuid
from typing import Any, Dict, List

from openai import OpenAI  # type: ignore
from dotenv import load_dotenv  # type: ignore

dot_file = os.path.join(os.path.dirname(__file__), "../.env")
load_dotenv(dot_file)

MODEL_PREFIXES = ("opencode-go/", "ocgo/")
DEFAULT_BASE_URL = "https://opencode.ai/inference/go/openai/v1"
DEFAULT_USER_AGENT = "PaperOrchestra/1.0"

_go_client = None
_go_client_lock = threading.Lock()
_session_id = None


def is_opencode_go_model(model_name: str) -> bool:
    """True when ``model_name`` selects the OpenCode Go backend."""
    return isinstance(model_name, str) and model_name.startswith(MODEL_PREFIXES)


def get_model_id(model_name: str) -> str:
    """Strip the ``opencode-go/`` prefix expected by the gateway."""
    for prefix in MODEL_PREFIXES:
        if model_name.startswith(prefix):
            return model_name[len(prefix) :]
    return model_name


def get_session_id() -> str:
    """Return a stable session id for this process (or env override)."""
    global _session_id
    if _session_id is None:
        _session_id = os.getenv("OPENCODE_GO_SESSION_ID") or (
            "ses_" + uuid.uuid4().hex
        )
    return _session_id


def get_api_key() -> str:
    key = os.getenv("OPENCODE_API_KEY") or os.getenv("OPENCODE_GO_API_KEY")
    if not key:
        raise ValueError(
            "OPENCODE_API_KEY (or OPENCODE_GO_API_KEY) must be set to use "
            "opencode-go/* models. Create a personal API key in the OpenCode "
            "Console and add it to .env."
        )
    return key


def get_opencode_go_client() -> OpenAI:
    """Lazily create a shared OpenAI-compatible client for OpenCode Go."""
    global _go_client
    if _go_client is None:
        with _go_client_lock:
            if _go_client is None:
                base_url = os.getenv("OPENCODE_GO_BASE_URL", DEFAULT_BASE_URL)
                _go_client = OpenAI(
                    api_key=get_api_key(),
                    base_url=base_url.rstrip("/"),
                    # PaperOrchestra already retries with backoff; avoid
                    # multiplying that with the SDK's own retries.
                    max_retries=0,
                    timeout=float(os.getenv("OPENCODE_GO_TIMEOUT", "1800")),
                    default_headers={
                        "x-opencode-session": get_session_id(),
                        "User-Agent": os.getenv(
                            "OPENCODE_GO_USER_AGENT", DEFAULT_USER_AGENT
                        ),
                    },
                )
    return _go_client


# ---------------------------------------------------------------------------
# Gemini -> OpenAI content conversion
# ---------------------------------------------------------------------------


def _pdf_bytes_to_text(pdf_bytes: bytes) -> str:
    """Extract text from a PDF part (Go models are text/image, not PDF-native)."""
    import tempfile

    from utils.pdf_utils import load_paper

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name
        return load_paper(tmp_path, min_size=0)
    except Exception as exc:  # pragma: no cover - best effort fallback
        return f"[PDF content could not be parsed: {exc}]"
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def _bytes_to_data_url(data: bytes, mime_type: str) -> str:
    encoded = base64.b64encode(data).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def _part_to_openai_parts(part: Any) -> List[Dict[str, Any]]:
    """Convert one google.genai Part (or plain string) to OpenAI content parts."""
    if isinstance(part, str):
        return [{"type": "text", "text": part}]

    text = getattr(part, "text", None)
    if text:
        return [{"type": "text", "text": text}]

    inline_data = getattr(part, "inline_data", None)
    if inline_data is not None:
        data = getattr(inline_data, "data", None)
        mime_type = getattr(inline_data, "mime_type", None) or "application/octet-stream"
        if isinstance(data, str):
            data = base64.b64decode(data)
        if data:
            if mime_type == "application/pdf":
                return [
                    {
                        "type": "text",
                        "text": "PDF content:\n" + _pdf_bytes_to_text(data),
                    }
                ]
            if mime_type.startswith("image/"):
                return [
                    {
                        "type": "image_url",
                        "image_url": {"url": _bytes_to_data_url(data, mime_type)},
                    }
                ]
            return [
                {
                    "type": "text",
                    "text": f"[Unsupported inline attachment: {mime_type}]",
                }
            ]

    # google.genai can also wrap a list of parts in a Content object.
    nested_parts = getattr(part, "parts", None)
    if nested_parts:
        converted: List[Dict[str, Any]] = []
        for nested in nested_parts:
            converted.extend(_part_to_openai_parts(nested))
        return converted

    return []


def gemini_contents_to_openai_content(contents: Any) -> List[Dict[str, Any]]:
    """Flatten Gemini-style contents into OpenAI Chat Completions content."""
    if isinstance(contents, str):
        return [{"type": "text", "text": contents}]

    if not isinstance(contents, (list, tuple)):
        contents = [contents]

    converted: List[Dict[str, Any]] = []
    for item in contents:
        converted.extend(_part_to_openai_parts(item))

    if not converted:
        converted = [{"type": "text", "text": " "}]
    return converted


def convert_generation_configs(generation_configs: Dict[str, Any]) -> Dict[str, Any]:
    """Map Gemini generation config keys to Chat Completions parameters."""
    if not generation_configs:
        return {}

    mapping = {
        "temperature": "temperature",
        "top_p": "top_p",
        "max_output_tokens": "max_tokens",
        "stop_sequences": "stop",
    }
    converted: Dict[str, Any] = {}
    for src, dst in mapping.items():
        if src in generation_configs and generation_configs[src] is not None:
            converted[dst] = generation_configs[src]
    return converted


def extract_system_instruction(generation_configs: Dict[str, Any]) -> str:
    system_instruction = (generation_configs or {}).get("system_instruction")
    if isinstance(system_instruction, str):
        return system_instruction
    return ""
