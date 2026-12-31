
"""Fail-closed access controls for local, public-demo and restricted-beta modes."""
import os
import re
import ipaddress
import math
import time
import threading
from collections import deque

from beta_security import (
    SecurityError,
    beta_enabled,
    https_url,
    bind_session,
    clear_identity,
    session_watchdog,
    validate_beta_runtime,
    verify_ollama_listener,
    _budget,
)


_PUBLIC_WINDOW_SECONDS = 60
_PUBLIC_SESSION_LIMIT = 3
_PUBLIC_GLOBAL_LIMIT = 30
_PUBLIC_REQUESTS = deque()
_PUBLIC_LOCK = threading.Lock()


def public_demo_enabled():
    if os.getenv("ROBOVAANI_PUBLIC_DEMO") == "1":
        return True
    try:
        import streamlit as st
        return str(st.secrets.get("ROBOVAANI_PUBLIC_DEMO", "")).strip() == "1"
    except Exception:
        return False


def local_host(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False


def access_policy(host, app):
    mode = os.getenv("ROBOVAANI_AUTH_MODE", "local")

    if beta_enabled() and not local_host(host):
        raise SecurityError(
            "Cloudflare beta requires Streamlit to bind only to loopback."
        )

    if beta_enabled() and mode != "oidc":
        raise SecurityError(
            "Restricted beta requires OIDC authentication, including behind a loopback proxy."
        )

    # Public access is deliberately limited to the student application.
    if public_demo_enabled():
        if beta_enabled():
            raise SecurityError("Public demo mode cannot be combined with restricted beta.")
        if app != "student" or mode != "local":
            raise SecurityError("Public demo access is allowed only for the student app.")

        return False

    if local_host(host) and mode == "local":
        return False

    if mode != "oidc" or (
        not local_host(host)
        and os.getenv("ROBOVAANI_ALLOW_NONLOCAL") != "1"
    ):
        raise ValueError(
            "Non-local access requires explicit opt-in, OIDC authentication and a per-application subject allowlist."
        )

    if not allowed_subjects(app):
        raise ValueError(
            "An application access allowlist is required for authenticated access."
        )

    return True


def consume_public_request(session_state):
    """Best-effort per-session and process-wide public request limits."""
    if not public_demo_enabled():
        return

    now = time.monotonic()
    cutoff = now - _PUBLIC_WINDOW_SECONDS

    requests = session_state.get("_public_request_times", [])
    requests = [
        timestamp
        for timestamp in requests
        if timestamp > cutoff
    ]

    if len(requests) >= _PUBLIC_SESSION_LIMIT:
        raise SecurityError(
            "You've reached the demo request limit. Please wait a minute before asking another question."
        )

    with _PUBLIC_LOCK:
        while _PUBLIC_REQUESTS and _PUBLIC_REQUESTS[0] <= cutoff:
            _PUBLIC_REQUESTS.popleft()

        if len(_PUBLIC_REQUESTS) >= _PUBLIC_GLOBAL_LIMIT:
            raise SecurityError(
                "The public demo is temporarily busy. Please try again in a minute."
            )

        _PUBLIC_REQUESTS.append(now)

    requests.append(now)
    session_state["_public_request_times"] = requests


def allowed_subjects(app):
    return {
        value.strip()
        for value in os.getenv(
            "ROBOVAANI_" + app.upper() + "_SUBJECTS", ""
        ).split(",")
        if value.strip()
    }


def auth_ready(host):
    import streamlit as st
    import importlib.util

    if importlib.util.find_spec("authlib") is None:
        return False

    try:
        config = st.secrets["auth"]
        ready = all(
            isinstance(config.get(key), str) and config[key]
            for key in (
                "cookie_secret",
                "redirect_uri",
                "client_id",
                "client_secret",
                "server_metadata_url",
            )
        )

        if beta_enabled():
            from local_config import get_settings

            keys = (
                "server.enableCORS",
                "server.enableXsrfProtection",
                "server.enableStaticServing",
                "server.maxUploadSize",
                "server.disconnectedSessionTTL",
            )
            validate_beta_runtime(
                get_settings(),
                {key: st.get_option(key) for key in keys},
            )
            verify_ollama_listener(get_settings())

            origin = os.environ["ROBOVAANI_BETA_PUBLIC_URL"].rstrip("/")
            if (
                config.get("redirect_uri") != origin + "/oauth2callback"
                or not https_url(config.get("server_metadata_url", ""))
                or len(set(config.get("cookie_secret", ""))) < 12
                or any(
                    config.get(key, "").startswith(
                        ("REPLACE_", "CHANGE_", "YOUR_")
                    )
                    for key in ("cookie_secret", "client_id", "client_secret")
                )
            ):
                return False

        return ready and len(config["cookie_secret"]) >= 32 and (
            local_host(host)
            or (
                config["redirect_uri"].startswith("https://")
                and config["server_metadata_url"].startswith("https://")
            )
        )

    except (KeyError, ValueError, FileNotFoundError, SecurityError):
        return False


def require_access(app):
    import streamlit as st

    clear_identity()

    try:
        required = access_policy(st.get_option("server.address"), app)
    except (ValueError, SecurityError) as exc:
        st.session_state.clear()
        st.error(safe_error(exc))
        st.stop()

    if not required:
        if "_security_binding" in st.session_state:
            st.session_state.clear()
        return None

    if not auth_ready(st.get_option("server.address")):
        st.session_state.clear()
        st.error("Authentication is required but has not been configured.")
        st.stop()

    if not st.user.is_logged_in:
        st.session_state.clear()
        st.info("Sign in to access this application.")
        if st.button("Sign in", key="oidc_login"):
            st.login()
        st.stop()

    if st.sidebar.button("Sign out", key="security_logout"):
        st.session_state.clear()
        clear_identity()
        st.logout()
        st.stop()

    try:
        subject = authorized_subject(st.user, app)
        owner = bind_session(
            st.session_state,
            subject,
            str(st.user.get("iss", "")),
            st.user.get("exp"),
        )
        if beta_enabled():
            _budget.consume(owner, "interactions", 60)

    except SecurityError as exc:
        if "limit" not in str(exc) and "capacity" not in str(exc):
            st.session_state.clear()
        clear_identity()
        st.error(str(exc))
        st.stop()

    session_watchdog(st)
    return subject


def authorized_subject(user, app, now=None):
    subject = user.get("sub")

    if (
        not isinstance(subject, str)
        or not subject
        or len(subject) > 512
        or subject not in allowed_subjects(app)
    ):
        raise SecurityError(
            "This account is not permitted to access this application."
        )

    if beta_enabled():
        expiry = user.get("exp")
        if (
            user.get("iss") != os.getenv("ROBOVAANI_OIDC_ISSUER")
            or type(expiry) not in (int, float)
            or not math.isfinite(expiry)
            or expiry <= (time.time() if now is None else now)
        ):
            raise SecurityError(
                "Your authenticated session expired or has an invalid issuer. Sign out and sign in again."
            )

    return subject


def safe_error(error):
    if beta_enabled():
        return (
            str(error)[:300]
            if isinstance(error, SecurityError)
            else "The request could not be completed safely. Retry or contact the beta administrator."
        )

    text = str(error)
    text = re.sub(r"https?://\S+", "[service endpoint]", text)
    text = re.sub(
        r"[A-Za-z]:[\\/][^\r\n,;]+|(?<![\w:])/[^\s,;]+",
        "[local path]",
        text,
    )
    return text[:800]
