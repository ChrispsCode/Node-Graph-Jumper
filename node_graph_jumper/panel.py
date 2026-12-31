"""
The Node Graph Jumper panel, registered in menu.py: a button per jump point, and a plus.

Every change goes straight to the knob on the root node, and the buttons are then remade
from it, so several open panels always match, and match the script.
"""

from __future__ import annotations

import json
import os
import weakref
from collections.abc import Callable
from functools import partial

import nuke

from node_graph_jumper import config, jump_points, logger, node_graph
from node_graph_jumper.flow_layout import FlowLayout
from node_graph_jumper.icons import IconBrowser, find_icon
from node_graph_jumper.jump_points import JumpPoint
from node_graph_jumper.node_graph import View
from node_graph_jumper.qt import QtCore, QtGui, QtWidgets, Qt, is_valid

_TOOLTIP_NAMES = 6  # node names listed in a tooltip before "and 12 more"
_TOOLTIP_STYLE = "QToolTip { color: black; background-color: #ffffdc; }"


def _count(nodes: list) -> str:
    return "1 node" if len(nodes) == 1 else f"{len(nodes)} nodes"


# #----------------------------------------------------------------------------
# # Buttons

class _Button(QtWidgets.QPushButton):
    """Square, or wider if it has text."""

    def __init__(self) -> None:
        super().__init__()
        self.setFocusPolicy(Qt.NoFocus)  # leaves the keyboard with the node graph
        # # Lets a narrow panel make it smaller than its text, which buttons don't normally allow.
        self.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)

    def sizeHint(self) -> QtCore.QSize:
        size = config.BUTTON_SIZE
        if not self.text():
            return QtCore.QSize(size, size)
        width = self.fontMetrics().horizontalAdvance(self.text()) + 18
        if not self.icon().isNull():
            width += self.iconSize().width() + 4
        return QtCore.QSize(max(width, size), size)

    def minimumSizeHint(self) -> QtCore.QSize:
        return QtCore.QSize(config.BUTTON_SIZE, config.BUTTON_SIZE)


class _JumpButton(_Button):

    def __init__(self, point_id: str, point: JumpPoint) -> None:
        super().__init__()
        self.point_id = point_id
        self._point = point

        color = QtGui.QColor(point.color or config.COLORS["Grey"])
        text_color = '#111' if QtGui.qGray(color.rgb()) > 120 else '#eee'
        self.setStyleSheet(f"QPushButton {{ background-color: {color.name()}; color: {text_color};"
                           " border: 1px solid #222; border-radius: 3px; padding: 0; }"
                           "QPushButton:hover { border-color: #bbb; }"
                           "QPushButton:pressed { border: 2px solid #eee; }" + _TOOLTIP_STYLE)
        icon = find_icon(point.icon)
        if icon:
            self.setIcon(QtGui.QIcon(icon))
            self.setIconSize(QtCore.QSize(config.BUTTON_SIZE - 10, config.BUTTON_SIZE - 10))
        # # A single & would underline the next letter instead of showing.
        self.setText(point.text.replace('&', '&&'))

    def event(self, event: QtCore.QEvent) -> bool:
        # # Written when it's about to show, because nodes come and go.
        if event.type() == QtCore.QEvent.ToolTip:
            self.setToolTip(self._describe())
        return super().event(event)

    def _describe(self) -> str:
        names = self._point.nodes
        if names:
            text = "Jumps to " + ", ".join(names[:_TOOLTIP_NAMES])
            if len(names) > _TOOLTIP_NAMES:
                text += f" and {len(names) - _TOOLTIP_NAMES} more"
            missing = len(names) - len(node_graph.find_nodes(names))
            if missing == len(names):
                text += "<br><i>None of them exist any more, so it goes to where they were.</i>"
            elif missing:
                text += f"<br><i>{missing} of the {_count(names)} no longer exist.</i>"
        else:
            text = f"Jumps to a saved view, at {self._point.zoom:.0%} zoom"
        return (f"{text}<br><br><b>Ctrl+click:</b> set it to the selected nodes, or to the current view"
                " if nothing is selected<br><b>Right-click:</b> text, icon, color, delete")


# #----------------------------------------------------------------------------
# # The panel

def _set_border(widget: QtWidgets.QWidget, name: str) -> None:
    """Change the border Nuke puts around every registered panel. Call it from showEvent.

    The size comes from CUSTOM_PANEL_BORDER_SIZE, a JSON dictionary of pixels per tool that other
    tools read too: {"Node Graph Jumper": 0, "default": 5}. Nuke's border is left alone if
    neither is there.

    Nuke wraps the widget in several of its own, and two of their layouts have a 9 px margin.
    The outer ones aren't there yet when the widget is made, only by the time it's shown.
    """
    try:
        borders = json.loads(os.environ.get('CUSTOM_PANEL_BORDER_SIZE') or '{}')
        border = borders.get(name, borders.get('default'))
        if border is None:
            return
        border = int(border)
    except (ValueError, TypeError, AttributeError) as error:
        logger.warning(f"Ignoring CUSTOM_PANEL_BORDER_SIZE, it isn't a JSON dictionary of numbers: {error}")
        return

    wrappers = []
    parent = widget.parentWidget()
    while parent is not None and parent.metaObject().className() != 'PyDialog':  # the outermost one
        wrappers.append(parent)
        parent = parent.parentWidget()
    if parent is None:  # not in a registered panel, so these aren't Nuke's
        return
    for wrapper in reversed(wrappers):
        # # Not collected above, because PySide6 loses a layout once its widget is out of scope.
        layout = wrapper.layout()
        if layout is not None:
            layout.setContentsMargins(border, border, border, border)
            border = 0  # the outermost layout has all of it


class JumperPanel(QtWidgets.QWidget):

    def __init__(self) -> None:
        super().__init__()
        self._points: dict[str, JumpPoint] = {}
        self._icon_browser: IconBrowser | None = None
        self._icon_point_id = ""  # the button that the icon browser is open for

        self._add_button = _Button()
        self._add_button.setText("+")
        self._add_button.setStyleSheet(
            "QPushButton { background-color: transparent; color: #999; font-size: 18px;"
            " border: 1px dashed #777; border-radius: 3px; padding: 0; }"
            "QPushButton:hover { color: #eee; border-color: #bbb; }" + _TOOLTIP_STYLE)
        self._add_button.setToolTip("Add a button that jumps to the selected nodes, "
                                    "or to the current view if nothing is selected")
        self._add_button.clicked.connect(self._add_point)

        contents = QtWidgets.QWidget()
        self._layout = FlowLayout(contents)
        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.setSpacing(4)
        self._layout.addWidget(self._add_button)

        scroll = QtWidgets.QScrollArea()
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidgetResizable(True)
        scroll.setWidget(contents)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)
        # # Without this, the pane can't be made shorter than Qt's default for a scroll area.
        scroll.setMinimumSize(config.BUTTON_SIZE + 8, config.BUTTON_SIZE + 8)

        _open_panels.add(self)
        self.refresh()

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        _set_border(self, config.TOOL_NAME)
        self.refresh()
        super().showEvent(event)

    def refresh(self) -> None:
        """Remake the buttons from what's in the script, if that has changed."""
        points = jump_points.load()
        if list(points.items()) == list(self._points.items()):  # dicts ignore the order
            return
        self._points = points

        while self._layout.count():
            button = self._layout.takeAt(0).widget()
            if button is not self._add_button:
                button.hide()
                button.deleteLater()  # not right away, this may be running from its own click
        for point_id, point in points.items():
            button = _JumpButton(point_id, point)
            # # Not lambdas: PySide6 never frees those, and they'd keep the panel after it's closed.
            button.clicked.connect(self._clicked)
            button.setContextMenuPolicy(Qt.CustomContextMenu)
            # # Queued, because the button may get remade while its menu is still running.
            button.customContextMenuRequested.connect(self._show_menu, Qt.QueuedConnection)
            self._layout.addWidget(button)
        self._layout.addWidget(self._add_button)

    def script_changed(self) -> None:
        # # The icon would go to whichever button has the same id in the new script.
        if is_valid(self._icon_browser):
            self._icon_browser.close()
        self.refresh()

    # #------------------------------------------------------------------------
    # # Jumping and setting

    def _clicked(self) -> None:
        point_id = self.sender().point_id
        if QtWidgets.QApplication.keyboardModifiers() & Qt.ControlModifier:
            self._set_point(point_id, node_graph.selected_names())
        elif self._can_run():
            point = self._points[point_id]
            view = node_graph.view_of_nodes(point.nodes)
            if point.nodes and view is None:
                logger.info("None of this button's nodes exist any more, so going to where they were")
            node_graph.show(view or View(point.x, point.y, point.zoom))

    def _add_point(self) -> None:
        points = jump_points.load()
        used = {point.color for point in points.values()}
        colors = list(config.COLORS.values())
        color = next((color for color in colors if color not in used), colors[len(points) % len(colors)])
        point_id = jump_points.new_id(points)
        self._set_point(point_id, node_graph.selected_names(), JumpPoint(color=color))

    def _set_point(self, point_id: str, nodes: list[str], new_point: JumpPoint | None = None) -> None:
        """Point a button at some nodes, or at the current view if there aren't any."""
        if not self._can_run():
            return
        points = jump_points.load()
        point = points.get(point_id) or new_point
        if point is None:  # deleted in the meantime
            return
        view = node_graph.view_of_nodes(nodes) or node_graph.current_view()
        point.nodes = nodes
        point.x, point.y, point.zoom = view
        points[point_id] = point
        self._save(points)
        QtWidgets.QToolTip.showText(QtGui.QCursor.pos(), f"Set to {_count(nodes)}" if nodes else "Set to this view")

    @staticmethod
    def _can_run() -> bool:
        if node_graph.is_at_root():
            return True
        logger.warning("Jump buttons only work in the main node graph, not inside a Group")
        return False

    # #------------------------------------------------------------------------
    # # Right-click menu

    def _show_menu(self) -> None:
        action = self._make_menu(self.sender().point_id).exec_(QtGui.QCursor.pos())
        if action is not None:
            action.data()()

    def _make_menu(self, point_id: str) -> QtWidgets.QMenu:
        point = self._points[point_id]
        ids = list(self._points)
        menu = QtWidgets.QMenu(self)
        menu.setAttribute(Qt.WA_DeleteOnClose)

        selected = node_graph.selected_names()
        label = f"Set to Selection ({_count(selected)})" if selected else "Set to Selection"
        self._add_action(menu, label, self._set_point, point_id, selected).setEnabled(bool(selected))
        self._add_action(menu, "Set to Current View", self._set_point, point_id, [])
        menu.addSeparator()

        self._add_action(menu, "Text...", self._ask_text, point_id)
        self._add_action(menu, "Icon...", self._ask_icon, point_id)
        if point.icon:
            self._add_action(menu, "Remove Icon", self._edit, point_id, 'icon', "")
        colors = menu.addMenu("Color")
        for name, color in config.COLORS.items():
            swatch = QtGui.QPixmap(12, 12)
            swatch.fill(QtGui.QColor(color))
            self._add_action(colors, name, self._edit, point_id, 'color', color).setIcon(QtGui.QIcon(swatch))
        colors.addSeparator()
        self._add_action(colors, "Custom...", self._ask_color, point_id)
        menu.addSeparator()

        self._add_action(menu, "Move Left", self._move, point_id, -1).setEnabled(point_id != ids[0])
        self._add_action(menu, "Move Right", self._move, point_id, 1).setEnabled(point_id != ids[-1])
        menu.addSeparator()
        self._add_action(menu, "Delete Button", self._delete, point_id)
        return menu

    @staticmethod
    def _add_action(menu: QtWidgets.QMenu, label: str, function: Callable, *args):
        action = menu.addAction(label)
        # # For _show_menu to run. Connecting to action.triggered leaks the action, in PySide2 too.
        action.setData(partial(function, *args))
        return action

    def _ask_text(self, point_id: str) -> None:
        text, ok = QtWidgets.QInputDialog.getText(self, "Button Text", "Text (empty for none):",
                                                  QtWidgets.QLineEdit.Normal, self._points[point_id].text)
        if ok:
            self._edit(point_id, 'text', text.strip())

    def _ask_color(self, point_id: str) -> None:
        color = QtWidgets.QColorDialog.getColor(QtGui.QColor(self._points[point_id].color), self, "Button Color")
        if color.isValid():
            self._edit(point_id, 'color', color.name())

    def _ask_icon(self, point_id: str) -> None:
        if is_valid(self._icon_browser):
            self._icon_browser.close()
        self._icon_point_id = point_id
        self._icon_browser = IconBrowser(self)
        self._icon_browser.icon_selected.connect(self._set_icon)
        self._icon_browser.show()

    def _set_icon(self, icon: str) -> None:
        self._edit(self._icon_point_id, 'icon', icon)

    # #------------------------------------------------------------------------
    # # Changes. They start from what's in the script, in case another panel changed it.

    def _edit(self, point_id: str, attribute: str, value: str) -> None:
        points = jump_points.load()
        if point_id in points:
            setattr(points[point_id], attribute, value)
            self._save(points)

    def _move(self, point_id: str, step: int) -> None:
        points = jump_points.load()
        if point_id in points:
            ids = list(points)
            index = ids.index(point_id)
            ids.insert(index + step, ids.pop(index))
            self._save({point_id: points[point_id] for point_id in ids})

    def _delete(self, point_id: str) -> None:
        points = jump_points.load()
        points.pop(point_id, None)
        self._save(points)

    @staticmethod
    def _save(points: dict[str, JumpPoint]) -> None:
        jump_points.save(points)
        for panel in _panels():
            panel.refresh()


# #----------------------------------------------------------------------------
# # Following the script

_open_panels: weakref.WeakSet[JumperPanel] = weakref.WeakSet()


def _panels() -> list[JumperPanel]:
    """Every panel that Nuke hasn't deleted."""
    return [panel for panel in _open_panels if is_valid(panel)]


def _script_changed() -> None:
    # # Closing calls this while the old script is still there, so wait until it's gone.
    QtCore.QTimer.singleShot(0, lambda: [panel.script_changed() for panel in _panels()])


if nuke.GUI:
    nuke.addOnScriptLoad(_script_changed)
    nuke.addOnScriptClose(_script_changed)
