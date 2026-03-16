"""Display server detection utilities."""

import os


def is_wayland() -> bool:
    """Check if running under Wayland.

    Returns:
        True if the session is Wayland, False otherwise.
    """
    return os.environ.get("XDG_SESSION_TYPE") == "wayland"


def is_x11() -> bool:
    """Check if running under X11.

    Returns:
        True if the session is X11, False otherwise.
    """
    session_type = os.environ.get("XDG_SESSION_TYPE")
    if session_type == "x11":
        return True
    # Fallback: check for DISPLAY variable (common in X11)
    if session_type is None and "DISPLAY" in os.environ:
        return True
    return False


def detect_display_server() -> str:
    """Detect the current display server.

    Returns:
        'wayland', 'x11', or 'unknown'
    """
    if is_wayland():
        return "wayland"
    if is_x11():
        return "x11"
    return "unknown"
