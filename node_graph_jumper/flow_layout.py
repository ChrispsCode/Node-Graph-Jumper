"""
A layout that fills rows from left to right and wraps, which Qt doesn't come with.
"""

from __future__ import annotations

from node_graph_jumper.qt import QtCore, QtWidgets, Qt


class FlowLayout(QtWidgets.QLayout):

    def __init__(self, parent: QtWidgets.QWidget) -> None:
        super().__init__(parent)
        self._items: list[QtWidgets.QLayoutItem] = []

    # #------------------------------------------------------------------------
    # # What Qt needs every layout to have

    def addItem(self, item: QtWidgets.QLayoutItem) -> None:
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QtWidgets.QLayoutItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QtWidgets.QLayoutItem | None:
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations()

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._arrange(QtCore.QRect(0, 0, width, 0), move=False)

    def setGeometry(self, rect: QtCore.QRect) -> None:
        super().setGeometry(rect)
        self._arrange(rect, move=True)

    def sizeHint(self) -> QtCore.QSize:
        return self.minimumSize()

    def minimumSize(self) -> QtCore.QSize:
        """The largest of the items' own minimums, so the panel can be made as narrow as one button."""
        size = QtCore.QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        return size + QtCore.QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

    # #------------------------------------------------------------------------

    def _arrange(self, rect: QtCore.QRect, move: bool) -> int:
        """Place the items, if `move`, and return the height they need."""
        margins = self.contentsMargins()
        left, right = rect.x() + margins.left(), rect.right() + 1 - margins.right()
        x, y, row_height = left, rect.y() + margins.top(), 0
        for item in self._items:
            size = item.sizeHint()
            size.setWidth(min(size.width(), right - left))  # in a narrow panel, long text is cut off instead
            if x > left and x + size.width() > right:
                x, y, row_height = left, y + row_height + self.spacing(), 0
            if move:
                item.setGeometry(QtCore.QRect(QtCore.QPoint(x, y), size))
            x += size.width() + self.spacing()
            row_height = max(row_height, size.height())
        return y + row_height + margins.bottom() - rect.y()
