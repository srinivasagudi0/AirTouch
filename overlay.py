from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen


class AirOverlay(QWidget):

    def __init__(self):
        super().__init__()

        self.pointer = None

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.WindowTransparentForInput |
            Qt.WindowType.WindowDoesNotAcceptFocus |
            Qt.WindowType.Tool
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_ShowWithoutActivating
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow
        )

    def activate(self):
        self.setGeometry(self.screen().geometry())
        self.show()
        self.raise_()

    def deactivate(self):
        self.pointer = None
        self.hide()

    def update_pointer(self, x, y):
        pointer = None
        if x is not None and y is not None:
            pointer = QPointF(
                x * self.width(),
                y * self.height()
            )

        if pointer != self.pointer:
            self.pointer = pointer
            self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        w = self.width()
        h = self.height()

        # Dotted surface
        painter.setPen(
            QPen(QColor(0, 220, 255, 65), 2)
        )

        for x in range(20, w, 35):
            for y in range(20, h, 35):
                painter.drawPoint(x, y)

        # Glowing border
        for thickness in range(18, 0, -3):

            painter.setPen(
                QPen(
                    QColor(0, 220, 255, 18),
                    thickness
                )
            )

            painter.drawRoundedRect(
                QRectF(10, 10, w - 20, h - 20),
                20, 20
            )

        painter.setPen(
            QPen(QColor(0, 230, 255, 230), 2)
        )

        painter.drawRoundedRect(
            QRectF(10, 10, w - 20, h - 20),
            20, 20
        )

        # Glowing hover pointer
        if self.pointer is not None:

            painter.setPen(Qt.PenStyle.NoPen)

            for radius in range(42, 8, -6):

                painter.setBrush(
                    QColor(0, 220, 255, 22)
                )

                painter.drawEllipse(
                    self.pointer,
                    radius,
                    radius
                )

            painter.setBrush(
                QColor(0, 230, 255, 220)
            )

            painter.drawEllipse(
                self.pointer, 8, 8
            )

            painter.setBrush(
                QColor(220, 255, 255)
            )

            painter.drawEllipse(
                self.pointer, 3, 3
            )

        painter.end()
