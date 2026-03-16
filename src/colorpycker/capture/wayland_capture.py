"""Wayland screen capture backend using ScreenCast Portal + PipeWire + GStreamer."""

import random
import string

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtGui import QColor

from .base import ScreenCapture

# Check for required dependencies
_WAYLAND_AVAILABLE = False
_IMPORT_ERROR = None

try:
    import gi

    gi.require_version("Gst", "1.0")
    gi.require_version("GstApp", "1.0")
    from gi.repository import Gst, GstApp, GLib
    import dbus
    from dbus.mainloop.glib import DBusGMainLoop

    Gst.init(None)
    _WAYLAND_AVAILABLE = True
except (ImportError, ValueError) as e:
    _IMPORT_ERROR = str(e)


class WaylandScreenCapture(ScreenCapture):
    """Screen capture for Wayland using ScreenCast Portal + PipeWire + GStreamer."""

    PORTAL_BUS_NAME = "org.freedesktop.portal.Desktop"
    PORTAL_OBJECT_PATH = "/org/freedesktop/portal/desktop"
    PORTAL_SCREENCAST_INTERFACE = "org.freedesktop.portal.ScreenCast"
    PORTAL_REQUEST_INTERFACE = "org.freedesktop.portal.Request"

    # Polling interval for GLib main context (ms)
    GLIB_POLL_INTERVAL_MS = 10

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_frame: bytes | None = None
        self._frame_width = 0
        self._frame_height = 0
        self._scale_factor = 1.0
        self._pipeline = None
        self._session_handle = None
        self._bus = None
        self._glib_timer = None
        self._request_token_counter = 0

        # Import token manager here to avoid circular imports
        from colorpycker.config import WaylandTokenManager

        self._token_manager = WaylandTokenManager()

    def is_available(self) -> bool:
        """Check if Wayland capture dependencies are available."""
        if not _WAYLAND_AVAILABLE:
            return False

        # Check if we can connect to the portal
        try:
            DBusGMainLoop(set_as_default=True)
            bus = dbus.SessionBus()
            bus.get_object(self.PORTAL_BUS_NAME, self.PORTAL_OBJECT_PATH)
            return True
        except dbus.exceptions.DBusException:
            return False

    def start(self) -> bool:
        """Start Wayland screen capture via portal."""
        if not _WAYLAND_AVAILABLE:
            self.capture_error.emit(f"Wayland dependencies not available: {_IMPORT_ERROR}")
            return False

        try:
            DBusGMainLoop(set_as_default=True)
            self._bus = dbus.SessionBus()

            # Start GLib polling timer
            self._glib_timer = QTimer(self)
            self._glib_timer.timeout.connect(self._poll_glib)
            self._glib_timer.start(self.GLIB_POLL_INTERVAL_MS)

            # Begin the portal flow
            self._create_session()
            return True
        except Exception as e:
            self.capture_error.emit(f"Failed to start capture: {e}")
            return False

    def stop(self) -> None:
        """Stop screen capture and cleanup."""
        if self._glib_timer:
            self._glib_timer.stop()
            self._glib_timer = None

        if self._pipeline:
            self._pipeline.set_state(Gst.State.NULL)
            self._pipeline = None

        self._current_frame = None
        self._session_handle = None

    def get_color_at(self, point: QPoint) -> QColor:
        """Get color at screen coordinates from captured frame."""
        if self._current_frame is None:
            return QColor(0, 0, 0)

        # Scale logical coordinates to physical frame coordinates
        x = int(point.x() * self._scale_factor)
        y = int(point.y() * self._scale_factor)

        if x < 0 or y < 0 or x >= self._frame_width or y >= self._frame_height:
            return QColor(0, 0, 0)

        # Frame is RGB format, 3 bytes per pixel
        offset = (y * self._frame_width + x) * 3
        if offset + 2 >= len(self._current_frame):
            return QColor(0, 0, 0)

        r = self._current_frame[offset]
        g = self._current_frame[offset + 1]
        b = self._current_frame[offset + 2]
        return QColor(r, g, b)

    def _poll_glib(self) -> None:
        """Poll GLib main context for D-Bus responses."""
        context = GLib.MainContext.default()
        while context.pending():
            context.iteration(False)

    def _generate_token(self) -> str:
        """Generate a unique request token."""
        self._request_token_counter += 1
        suffix = "".join(random.choices(string.ascii_lowercase, k=8))
        return f"colorpycker_{self._request_token_counter}_{suffix}"

    def _get_request_path(self, token: str) -> str:
        """Get the D-Bus request path for a token."""
        sender = self._bus.get_unique_name().replace(".", "_").replace(":", "")
        return f"/org/freedesktop/portal/desktop/request/{sender}/{token}"

    def _create_session(self) -> None:
        """Step 1: Create a ScreenCast session."""
        portal = self._bus.get_object(self.PORTAL_BUS_NAME, self.PORTAL_OBJECT_PATH)
        screencast = dbus.Interface(portal, self.PORTAL_SCREENCAST_INTERFACE)

        token = self._generate_token()
        session_token = self._generate_token()

        request_path = self._get_request_path(token)
        self._bus.add_signal_receiver(
            self._on_create_session_response,
            signal_name="Response",
            dbus_interface=self.PORTAL_REQUEST_INTERFACE,
            path=request_path,
        )

        options = {
            "handle_token": token,
            "session_handle_token": session_token,
        }

        screencast.CreateSession(options)

    def _on_create_session_response(self, response: int, results: dict) -> None:
        """Handle CreateSession response."""
        if response != 0:
            self.capture_error.emit(f"CreateSession failed with response {response}")
            return

        self._session_handle = results.get("session_handle")
        if not self._session_handle:
            self.capture_error.emit("No session handle in response")
            return

        self._select_sources()

    def _select_sources(self) -> None:
        """Step 2: Select sources (request screen access)."""
        portal = self._bus.get_object(self.PORTAL_BUS_NAME, self.PORTAL_OBJECT_PATH)
        screencast = dbus.Interface(portal, self.PORTAL_SCREENCAST_INTERFACE)

        token = self._generate_token()
        request_path = self._get_request_path(token)

        self._bus.add_signal_receiver(
            self._on_select_sources_response,
            signal_name="Response",
            dbus_interface=self.PORTAL_REQUEST_INTERFACE,
            path=request_path,
        )

        options = {
            "handle_token": token,
            "types": dbus.UInt32(1),  # MONITOR = 1
            "multiple": False,
            "persist_mode": dbus.UInt32(2),  # Persist until explicitly revoked
        }

        # Try to use saved restore token
        saved_token = self._token_manager.load_token()
        if saved_token:
            options["restore_token"] = saved_token

        screencast.SelectSources(self._session_handle, options)

    def _on_select_sources_response(self, response: int, results: dict) -> None:
        """Handle SelectSources response."""
        if response != 0:
            # Token might be invalid, clear it and user will need to re-grant
            self._token_manager.clear_token()
            self.capture_error.emit(f"SelectSources failed with response {response}")
            return

        self._start_capture()

    def _start_capture(self) -> None:
        """Step 3: Start the capture session."""
        portal = self._bus.get_object(self.PORTAL_BUS_NAME, self.PORTAL_OBJECT_PATH)
        screencast = dbus.Interface(portal, self.PORTAL_SCREENCAST_INTERFACE)

        token = self._generate_token()
        request_path = self._get_request_path(token)

        self._bus.add_signal_receiver(
            self._on_start_response,
            signal_name="Response",
            dbus_interface=self.PORTAL_REQUEST_INTERFACE,
            path=request_path,
        )

        options = {"handle_token": token}
        screencast.Start(self._session_handle, "", options)

    def _on_start_response(self, response: int, results: dict) -> None:
        """Handle Start response and set up GStreamer pipeline."""
        if response != 0:
            self.capture_error.emit(f"Start failed with response {response}")
            return

        # Save the new restore token if provided
        restore_token = results.get("restore_token")
        if restore_token:
            self._token_manager.save_token(restore_token)

        streams = results.get("streams", [])
        if not streams:
            self.capture_error.emit("No streams available")
            return

        # Get the PipeWire node ID from the first stream
        node_id = streams[0][0]

        # Open PipeWire remote to get fd
        portal = self._bus.get_object(self.PORTAL_BUS_NAME, self.PORTAL_OBJECT_PATH)
        screencast = dbus.Interface(portal, self.PORTAL_SCREENCAST_INTERFACE)

        fd = screencast.OpenPipeWireRemote(self._session_handle, {})
        pw_fd = fd.take()

        self._setup_gstreamer_pipeline(pw_fd, node_id)

    def _setup_gstreamer_pipeline(self, fd: int, node_id: int) -> None:
        """Set up GStreamer pipeline for frame capture."""
        pipeline_str = (
            f"pipewiresrc fd={fd} path={node_id} ! "
            "videoconvert ! "
            "video/x-raw,format=RGB ! "
            "appsink name=sink emit-signals=true max-buffers=1 drop=true"
        )

        try:
            self._pipeline = Gst.parse_launch(pipeline_str)
        except GLib.Error as e:
            self.capture_error.emit(f"Failed to create pipeline: {e}")
            return

        appsink = self._pipeline.get_by_name("sink")
        appsink.connect("new-sample", self._on_new_sample)

        ret = self._pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            self.capture_error.emit("Failed to start GStreamer pipeline")
            return

    def _on_new_sample(self, appsink):
        """Handle new frame from GStreamer appsink."""
        sample = appsink.emit("pull-sample")
        if sample is None:
            return Gst.FlowReturn.OK

        caps = sample.get_caps()
        structure = caps.get_structure(0)

        new_width = structure.get_int("width")[1]
        new_height = structure.get_int("height")[1]
        if new_width != self._frame_width or new_height != self._frame_height:
            self._frame_width = new_width
            self._frame_height = new_height
            # Calculate scale factor from screen logical size vs capture physical size
            from PySide6.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
            if screen:
                logical_width = screen.size().width()
                if logical_width > 0:
                    self._scale_factor = self._frame_width / logical_width

        buffer = sample.get_buffer()
        success, map_info = buffer.map(Gst.MapFlags.READ)
        if success:
            self._current_frame = bytes(map_info.data)
            buffer.unmap(map_info)
            self.frame_ready.emit()

        return Gst.FlowReturn.OK
