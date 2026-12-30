"""
PySide2 / PySide6 shim. Every other module imports Qt from here, never from
PySide directly, so the tool runs in Nuke 15 (PySide2) and Nuke 16+ (PySide6).

Importing this module never builds a Qt object, so it's safe in terminal
Nuke and on the farm.
"""

from __future__ import annotations

# # PySide2 first: Nuke 15 ships only PySide2, Nuke 16+ only PySide6.
try:
    from PySide2 import QtCore, QtGui, QtWidgets
    import shiboken2 as shiboken

    PYSIDE_VERSION = 2

    # # QAction and QShortcut moved from QtWidgets to QtGui in PySide6.
    QAction = QtWidgets.QAction
    QShortcut = QtWidgets.QShortcut

except ImportError:
    from PySide6 import QtCore, QtGui, QtWidgets
    import shiboken6 as shiboken

    PYSIDE_VERSION = 6

    QAction = QtGui.QAction
    QShortcut = QtGui.QShortcut

Qt = QtCore.Qt


def is_valid(obj) -> bool:
    """True if a Qt object still exists on the C++ side.

    Nuke deletes panel widgets behind Python's back, so deferred callbacks
    check this before touching a widget.
    """
    return obj is not None and shiboken.isValid(obj)


def exec_dialog(dialog) -> int:
    """Run a modal dialog. PySide6 prefers exec(), PySide2 only has exec_()."""
    return dialog.exec() if hasattr(dialog, "exec") else dialog.exec_()
