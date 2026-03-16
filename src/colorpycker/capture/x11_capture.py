"""X11 screen capture backend using Qt's grabWindow."""

from PySide6.QtCore import QPoint, QTimer
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication

from .base import ScreenCapture


class X11ScreenCapture(ScreenCapture):
    """Screen capture implementation for X11 using QScreen.grabWindow."""

    # Target ~60fps capture rate
    CAPTURE_INTERVAL_MS = 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap: QPixmap | None = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._capture_frame)

    def start(self) -> bool:
        """Start periodic screen capture."""
        if not self.is_available():
            self.capture_error.emit("X11 capture not available")
            return False

        self._capture_frame()
        self._timer.start(self.CAPTURE_INTERVAL_MS)
        return True

    def stop(self) -> None:
        """Stop screen capture."""
        self._timer.stop()
        self._pixmap = None

    def get_color_at(self, point: QPoint) -> QColor:
        """Get color at screen coordinates."""
        if self._pixmap is None:
            return QColor(0, 0, 0)

        image = self._pixmap.toImage()
        if point.x() < 0 or point.y() < 0:
            return QColor(0, 0, 0)
        if point.x() >= image.width() or point.y() >= image.height():
            return QColor(0, 0, 0)

        return image.pixelColor(point)

    def is_available(self) -> bool:
        """Check if X11 capture is available."""
        screen = QApplication.primaryScreen()
        return screen is not None

    def _capture_frame(self) -> None:
        """Capture a frame from the screen."""
        screen = QApplication.primaryScreen()
        if screen is None:
            self.capture_error.emit("No screen available")
            return

        self._pixmap = screen.grabWindow(0)
        self.frame_ready.emit()
