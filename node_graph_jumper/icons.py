"""
Icons for the buttons, and the window for choosing one.

Scripts only store an icon's file name, so they work on machines where Nuke or the icon
folders are somewhere else.
"""

from __future__ import annotations

import os

import nuke

from node_graph_jumper import config
from node_graph_jumper.qt import QtCore, QtGui, QtWidgets, Qt

_CELL = QtCore.QSize(104, 72)
_EXTENSIONS = ('.png', '.svg', '.jpg', '.jpeg', '.bmp', '.ico')


def _folders() -> list[str]:
    nuke_icons = os.path.join(os.path.dirname(nuke.EXE_PATH), 'plugins', 'icons')
    return [folder for folder in (*config.ICON_FOLDERS, nuke_icons) if os.path.isdir(folder)]


def find_icon(name: str) -> str | None:
    """The full path of an icon, or None if it isn't in any of the folders."""
    paths = (os.path.join(folder, name) for folder in _folders())
    return next(filter(os.path.isfile, paths), None) if name else None


def _all_icons() -> dict[str, str]:
    """Every icon's path by file name. The first folder wins, the same as in find_icon()."""
    icons = {}
    for folder in _folders():
        for name in os.listdir(folder):
            # # The @2x ones are high resolution copies, which Qt picks by itself.
            if name.lower().endswith(_EXTENSIONS) and '@2x' not in name:
                icons.setdefault(name, os.path.join(folder, name))
    return dict(sorted(icons.items(), key=lambda item: item[0].lower()))


class IconBrowser(QtWidgets.QWidget):
    """A simpler version of Template Module Manager's icon browser."""

    icon_selected = QtCore.Signal(str)  # the file name

    def __init__(self, parent: QtWidgets.QWidget) -> None:
        super().__init__(parent, Qt.Tool)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle("Select Icon")
        self.resize(600, 480)

        self._search = QtWidgets.QLineEdit()
        self._search.setPlaceholderText("Filter icons...")
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._filter)

        self._list = QtWidgets.QListWidget()
        self._list.setViewMode(QtWidgets.QListView.IconMode)
        self._list.setIconSize(QtCore.QSize(40, 40))
        self._list.setGridSize(_CELL)
        self._list.setMovement(QtWidgets.QListView.Static)
        self._list.setResizeMode(QtWidgets.QListView.Adjust)
        for name, path in _all_icons().items():
            item = QtWidgets.QListWidgetItem(QtGui.QIcon(path), os.path.splitext(name)[0], self._list)
            item.setSizeHint(_CELL)  # room for the name, which is otherwise cut short
            item.setData(Qt.UserRole, name)
            item.setToolTip(path)
        self._list.itemDoubleClicked.connect(self._confirm)

        cancel = QtWidgets.QPushButton("Cancel")
        cancel.clicked.connect(self.close)
        select = QtWidgets.QPushButton("Select")
        select.clicked.connect(self._confirm)
        buttons = QtWidgets.QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(select)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(self._search)
        layout.addWidget(self._list)
        layout.addLayout(buttons)
        self._search.setFocus()

    def _filter(self, text: str) -> None:
        for row in range(self._list.count()):
            item = self._list.item(row)
            item.setHidden(text.strip().lower() not in item.data(Qt.UserRole).lower())

    def _confirm(self, *_) -> None:
        items = [item for item in self._list.selectedItems() if not item.isHidden()]
        if items:
            self.icon_selected.emit(items[0].data(Qt.UserRole))
            self.close()
