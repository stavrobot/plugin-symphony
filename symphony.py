"""Shared internals for the Symphony plugin tools.

Symphony's agent API is a small JSON HTTP API under /api/v1, so every tool
needs the same handful of things: the instance base URL and bearer token from
config.json, one request helper that fails loudly instead of returning a
half-broken response, and the helpers that hide deprecated alias keys from
tool output.

Tools import this module by inserting the plugin root on sys.path, the same
way they locate ../config.json:

    import pathlib
    import sys

    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

    import symphony
"""

import json
import pathlib

import requests

ROOT = pathlib.Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"

# These strings come from the API guide; keeping them here means every tool
# rejects the same invalid values with the same message.
TICKET_STATES = ("Draft", "In Progress", "Needs Input", "QA", "Done")
TICKET_ACTIONS = ("stop", "needs_input", "qa", "done", "reopen")
EDITABLE_FIELDS = ("title", "description", "repo_url", "model")

# The runner kills a tool at 30 seconds. requests applies its timeout to each
# connect and read separately rather than to the whole call, so this is kept
# comfortably below the limit; a slow-but-not-stalled server is out of scope.
TIMEOUT_SECONDS = 20


class ToolError(Exception):
    """Fatal, user-facing error whose message is safe to print."""


def load_config() -> dict:
    """Read config.json and return it with the base URL normalised.

    A trailing slash on base_url is stripped so request paths can always start
    with '/'. The token is returned as-is apart from surrounding whitespace,
    which would otherwise make requests reject the Authorization header.
    """
    try:
        with CONFIG_PATH.open() as config_file:
            config = json.load(config_file)
    except (OSError, json.JSONDecodeError) as err:
        raise ToolError(f"Could not read config.json: {err}") from err
    if not isinstance(config, dict):
        raise ToolError("config.json must contain a JSON object.")

    base_url = config.get("base_url")
    if not isinstance(base_url, str) or not base_url.strip():
        raise ToolError(
            "No Symphony base_url is configured. Set base_url to the address "
            "of your Symphony instance, such as https://symphony.example.com."
        )
    api_token = config.get("api_token")
    if not isinstance(api_token, str) or not api_token.strip():
        raise ToolError(
            "No Symphony api_token is configured. Set it to the instance's "
            "webui.api_token value."
        )

    config["base_url"] = base_url.strip().rstrip("/")
    config["api_token"] = api_token.strip()
    return config


def request(
    method: str,
    path: str,
    *,
    params: dict | None = None,
    json_body: object | None = None,
    raw_body: bytes | None = None,
) -> requests.Response:
    """Send one authenticated request to the Symphony API and return it.

    POST and PATCH always carry a Content-Length-framed body because Symphony
    rejects chunked requests, including bodyless ones; a JSON call with nothing
    to send therefore sends '{}'. raw_body is used for file uploads, whose
    bytes are not JSON. Every failure mode raises ToolError: transport
    failures, non-2xx statuses, and the API's {error, hint} object.
    """
    config = load_config()
    secret = config["api_token"]
    method = method.upper()

    headers = {
        "Authorization": f"Bearer {secret}",
        "Accept": "application/json, text/markdown, */*",
    }

    data = None
    if raw_body is not None:
        data = raw_body
        headers["Content-Type"] = "application/octet-stream"
    elif method in {"POST", "PATCH"}:
        payload = {} if json_body is None else json_body
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if data is not None:
        # requests would set this itself, but being explicit makes the
        # non-chunked framing requirement impossible to lose in a refactor.
        headers["Content-Length"] = str(len(data))

    try:
        response = requests.request(
            method,
            f"{config['base_url']}{path}",
            headers=headers,
            params=params,
            data=data,
            timeout=TIMEOUT_SECONDS,
            # Follow no redirects: an auth proxy's login page must surface as
            # the HTTP status it is, not be followed and parsed as API output.
            allow_redirects=False,
        )
    except requests.exceptions.RequestException as err:
        # from None drops the chain on purpose: requests exceptions can embed
        # the request headers, and a chained traceback would print the token.
        raise ToolError(_transport_error_message(err)) from None

    if not 200 <= response.status_code < 300:
        raise ToolError(_error_message(response, secret))
    return response


def _transport_error_message(err: requests.exceptions.RequestException) -> str:
    if isinstance(err, requests.exceptions.Timeout):
        detail = "the request timed out"
    elif isinstance(err, requests.exceptions.ConnectionError):
        detail = "the connection failed"
    else:
        detail = "the request could not be completed"
    return f"Could not reach the Symphony API: {detail}."


_REDACTED = "[redacted]"


def _redact(text: str, secret: str) -> str:
    """Replace the bearer token anywhere it appears in remote text."""
    if not secret:
        return text
    return text.replace(secret, _REDACTED)


def _error_message(response: requests.Response, secret: str) -> str:
    """Turn a non-2xx response into a user-facing message.

    The API's documented failure shape is {error, hint}; the hint says what to
    do next, so it is kept on its own line. Anything else is remote text of
    unknown shape and is reduced to a short single-line snippet.
    """
    try:
        body = response.json()
    except ValueError:
        body = None

    prefix = f"HTTP {response.status_code}: "
    if isinstance(body, dict) and isinstance(body.get("error"), str):
        message = prefix + _redact(body["error"].strip(), secret)
        hint = body.get("hint")
        if isinstance(hint, str) and hint.strip():
            message += "\nHint: " + _redact(hint.strip(), secret)
        return message

    redacted = _redact(response.text or "", secret)
    snippet = " ".join(redacted.split())
    return prefix + (snippet[:300] if snippet else "(empty response body)")


def strip_ticket_aliases(ticket: dict) -> dict:
    """Return a ticket object without its deprecated repository aliases.

    The current field is 'repo_url'. Older API versions called it 'project',
    and 'repo' remains a deprecated alias until the end of January 2027, so
    tool output drops both and exposes only 'repo_url'.
    """
    return {
        key: value for key, value in ticket.items() if key not in {"project", "repo"}
    }


def strip_project_aliases(project: dict) -> dict:
    """Return a project entry without the deprecated 'url' alias.

    Project entries carry both 'repo_url' and 'url' with the same value until
    the alias is removed at the end of January 2027. Tool output exposes only
    'repo_url', so the duplicate is dropped here rather than at every caller.
    """
    return {key: value for key, value in project.items() if key != "url"}


def require_string(params: dict, name: str) -> str:
    """Return a required parameter that must be a non-empty string."""
    value = params.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ToolError(f"'{name}' is required and must be a non-empty string.")
    return value


def validate_choice(name: str, value: str, choices: tuple[str, ...]) -> str:
    """Return value if it is one of choices, otherwise raise ToolError."""
    if value not in choices:
        raise ToolError(f"'{name}' must be one of: {', '.join(choices)}.")
    return value


def comments_after(comments: list[dict], after_comment_id: str | None) -> list[dict]:
    """Return the comments strictly after a ticket's comment cursor.

    A missing cursor means "return every comment", which is how a caller starts
    polling. A cursor that is not on the ticket is rejected rather than treated
    as missing: silently returning everything would replay old comments and
    could make a caller answer a turn it has already handled.
    """
    if after_comment_id is None:
        return list(comments)
    for index, comment in enumerate(comments):
        if comment["id"] == after_comment_id:
            return comments[index + 1 :]
    raise ToolError(
        f"No comment with id '{after_comment_id}' is on this ticket. "
        "Pass last_comment_id from the newest get_ticket response."
    )


def is_turn_ending(comment: dict) -> bool:
    """Whether one agent comment ends a turn and waits for a human reply."""
    if comment.get("author") != "agent":
        return False
    kind = comment.get("kind")
    if not isinstance(kind, str):
        return False

    # The re-run variant of restart is posted only to say the agent restarted,
    # so the guide treats it as a notice even though its kind looks actionable.
    if kind == "restart" and "no reply needed" in str(comment.get("body", "")).lower():
        return False

    if kind == "final" or kind.startswith("final ·"):
        return True
    if kind in {"error", "cleanup", "qa", "restart"}:
        return True
    return kind.startswith("context:") and " tokens" in kind


def turn_ready(state: str, comments: list[dict]) -> bool:
    """Whether a ticket has an unread agent reply that ends its turn.

    The state alone is not enough: the daemon moves a failed ticket to Needs
    Input before it posts the error comment, so an old reply must not be
    mistaken for a new one. Only the comments after the caller's cursor count.
    """
    if state not in {"Needs Input", "QA"}:
        return False
    return any(is_turn_ending(comment) for comment in comments)
