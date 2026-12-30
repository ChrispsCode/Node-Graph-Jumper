"""
Node Graph Jumper: a panel of buttons that jump to places in the node graph.

This module only imports. Never build Qt objects here: terminal Nuke and the
farm have no QApplication.

JumperPanel is public API. Workspaces open the panel through it (see menu.py),
so it can't be renamed.
"""

from __future__ import annotations

from node_graph_jumper.panel import JumperPanel


__all__ = ['JumperPanel']

__version__ = "0.1.0"
