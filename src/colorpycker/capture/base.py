"""Abstract base class for screen capture backends."""

from abc import ABCMeta, abstractmethod
from PySide6.QtCore import QObject, QPoint, Signal
from PySide6.QtGui import QColor


class QObjectABCMeta(type(QObject), ABCMeta):
    """Combined metaclass for QObject and ABC."""
    pass


class ScreenCapture(QObject, metaclass=QObjectABCMeta):
    """Abstract base class for screen capture implementations.

    Signals:
        frame_ready: Emitted when a new frame is available for sampling.
        capture_error: Emitted when a capture error occurs, with error message.
    """

    frame_ready = Signal()
    capture_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

    @abstractmethod
    def start(self) -> bool:
        """Start screen capture.

        Returns:
            True if capture started successfully, False otherwise.
        """
        pass

    @abstractmethod
    def stop(self) -> None:
        """Stop screen capture and release resources."""
        pass

    @abstractmethod
    def get_color_at(self, point: QPoint) -> QColor:
        """Get the color at a specific screen coordinate.

        Args:
            point: Screen coordinates to sample.

        Returns:
            QColor at the specified point, or black if unavailable.
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if this capture backend is available on the system.

        Returns:
            True if the backend can be used, False otherwise.
        """
        pass
