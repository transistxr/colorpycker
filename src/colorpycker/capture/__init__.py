"""Screen capture module with X11 and Wayland backends."""

from .base import ScreenCapture
from .detection import is_wayland, is_x11, detect_display_server


def get_screen_capture() -> ScreenCapture:
    """Factory function to get the appropriate screen capture backend.

    Returns:
        ScreenCapture instance for the current display server.
    """
    if is_wayland():
        from .wayland_capture import WaylandScreenCapture

        capture = WaylandScreenCapture()
        if capture.is_available():
            return capture
        # Fall back to X11 if Wayland capture isn't available
        # (e.g., XWayland compatibility)

    from .x11_capture import X11ScreenCapture

    return X11ScreenCapture()


__all__ = [
    "ScreenCapture",
    "get_screen_capture",
    "is_wayland",
    "is_x11",
    "detect_display_server",
]
