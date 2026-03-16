#!/usr/bin/env python3

import sys
import os
from PySide6 import QtWidgets, QtCore, QtGui
from colorpycker import historywindow
from colorpycker.capture import get_screen_capture


class MainWidget(QtWidgets.QMainWindow):

    def openHistoryWindow(self):
        self.window = QtWidgets.QMainWindow()
        self.ui = historywindow.HistoryWindow()
        self.ui.setWindowTitle("Colorpycker")
        self.ui.move(self.point)

        eyedropper_svg = os.path.join(
            os.path.abspath(os.path.dirname(__file__)), "colorpycker.svg"
        )

        self.ui.setWindowIcon(QtGui.QIcon(eyedropper_svg))
        self.ui.show()

    def __init__(self):
        super().__init__()
        self.root_dir = os.path.abspath(os.path.dirname(__file__))
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint)
        self.setAttribute(QtCore.Qt.WA_NoSystemBackground)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)

        self.point = QtCore.QPoint(0, 0)
        self.color = QtGui.QColor(0, 0, 0)
        self.colorCode = "#000000"

        self.outerBox = QtCore.QRect(
            QtCore.QPoint(100, 100), QtCore.QSize(150, 50)
        )
        self.colorBox = QtCore.QRect(
            QtCore.QPoint(100, 100), QtCore.QSize(40, 40)
        )
        self.label = QtWidgets.QLabel(self)
        self.label.setText(self.colorCode)

        font = QtGui.QFont()
        font.setPointSize(13)
        font.setBold(1)
        self.label.setFont(font)

        # Update outerBox size based on text size
        text_width = self.label.fontMetrics().boundingRect(self.label.text()).width()
        self.outerBox.setSize(QtCore.QSize(text_width + 70, 50))

        # Initialize screen capture
        self._capture = get_screen_capture()
        self._capture.frame_ready.connect(self._on_frame_ready)
        self._capture.capture_error.connect(self._on_capture_error)

        self.resize(640, 480)

    def showEvent(self, event):
        """Start capture when window is shown."""
        super().showEvent(event)
        if not self._capture.start():
            QtWidgets.QMessageBox.warning(
                self,
                "Capture Error",
                "Failed to start screen capture. The application may not work correctly.",
            )

    def closeEvent(self, event):
        """Stop capture when window is closed."""
        self._capture.stop()
        super().closeEvent(event)

    def _on_frame_ready(self):
        """Handle new frame from capture backend."""
        self._update_color()
        self.update()

    def _on_capture_error(self, error: str):
        """Handle capture errors."""
        print(f"Capture error: {error}")

    def _update_color(self):
        """Update the current color based on cursor position."""
        if self.point is None:
            return

        self.color = self._capture.get_color_at(self.point)
        self.colorCode = self.color.name()
        self.label.setText(self.colorCode)

    def paintEvent(self, event):
        super().paintEvent(event)

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setPen(QtGui.QPen(QtCore.Qt.GlobalColor.black, 1, QtCore.Qt.SolidLine))
        painter.setBrush(
            QtGui.QBrush(QtGui.QColor(250, 250, 250), QtCore.Qt.SolidPattern)
        )
        painter.drawRoundedRect(self.outerBox, 5, 5)

        colorBoxPainter = QtGui.QPainter(self)
        colorBoxPainter.setRenderHint(QtGui.QPainter.Antialiasing)
        colorBoxPainter.setPen(
            QtGui.QPen(QtGui.Qt.GlobalColor.black, 1, QtCore.Qt.SolidLine)
        )
        colorBoxPainter.setBrush(QtGui.QBrush(self.color))
        colorBoxPainter.drawRoundedRect(self.colorBox, 5, 5)

    def mouseMoveEvent(self, event):
        # Use window-local position since fullscreen window starts at (0,0)
        self.point = event.pos()

        self.outerBox.moveTopLeft(event.pos() + QtCore.QPoint(7, 7))
        coords = self.outerBox.getCoords()

        self.colorBox.moveTopLeft(QtCore.QPoint(coords[0] + 5, coords[1] + 5))
        colorBoxCoords = self.colorBox.getCoords()
        self.label.move(QtCore.QPoint(colorBoxCoords[0] + 50, colorBoxCoords[1] + 5))

        self._update_color()
        self.update()
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key.Key_Escape:
            self.close()

    def mousePressEvent(self, event):
        clipboard = QtWidgets.QApplication.clipboard()
        clipboard.setText(self.colorCode)
        rgb_values = []
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            if os.path.isfile(os.path.join(self.root_dir, ".colorpycker_history")):
                with open(
                    os.path.join(self.root_dir, ".colorpycker_history"), "r"
                ) as history:
                    for line in history:
                        rgb = line.strip()[1:-1].split(",")
                        r = int(rgb[0].strip())
                        g = int(rgb[1].strip())
                        b = int(rgb[2].strip())
                        rgb_values.append((r, g, b, 1.0))

            if len(rgb_values) >= 6:
                rgb_values = rgb_values[:5]

            color = (self.color.red(), self.color.green(), self.color.blue(), 1.0)
            rgb_values = [color] + rgb_values

            with open(
                os.path.join(self.root_dir, ".colorpycker_history"), "w"
            ) as history:
                for color in rgb_values:
                    history.write("%s\n" % str(color))
            self.close()
            self.openHistoryWindow()


def run():
    app = QtWidgets.QApplication([])
    eyedropper_svg = os.path.join(
        os.path.abspath(os.path.dirname(__file__)), "colorpycker.svg"
    )
    appwindow = MainWidget()
    appwindow.setWindowIcon(QtGui.QIcon(eyedropper_svg))
    appwindow.showFullScreen()
    appwindow.show()
    sys.exit(app.exec())
