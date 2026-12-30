"""
Reads and moves the node graph's view. Only for the root level, not inside Groups.

The view that fits some nodes is worked out here rather than with nuke.zoomToFitSelected(),
because changing the selection runs every selected node's knobChanged, twice with putting
it back. This gives the same result (apart from the padding) and leaves the selection alone.
"""

from __future__ import annotations

from typing import NamedTuple

import nuke

from node_graph_jumper import config
from node_graph_jumper.nuke_utils.nuke_node import NukeNode, NukePrefs, Rect
from node_graph_jumper.qt import QtWidgets

_WIDGET_CLASS = 'DAGNukeWindow'
_ROOT_TITLE = 'Node Graph'  # a Group's own tab is called 'Group1 Node Graph'
_DEFAULT_SIZE = (1000, 600)  # only if Nuke ever renames the widget


class View(NamedTuple):
    x: float
    y: float
    zoom: float


def is_at_root() -> bool:
    """False when the node graph being used is a Group's own tab."""
    group = nuke.activeGroup()
    return group is None or group == nuke.root()


def current_view() -> View:
    x, y = nuke.center()
    return View(x, y, nuke.zoom())


def show(view: View) -> None:
    nuke.zoom(view.zoom, [view.x, view.y])


def selected_names() -> list[str]:
    with nuke.root():
        return [node.name() for node in reversed(nuke.selectedNodes())]  # in the order they were selected


def find_nodes(names: list[str]) -> list[nuke.Node]:
    """The nodes that still exist."""
    with nuke.root():
        return [node for node in map(nuke.toNode, names) if node is not None]


def view_of_nodes(names: list[str]) -> View | None:
    """The view that fits these nodes, wherever they are now. None if they're all gone."""
    prefs = NukePrefs()
    rects = [NukeNode(node, prefs).rect for node in find_nodes(names)]
    if not rects:
        return None
    if len(names) > config.MAX_EXACT_NODES:
        rects = without_outliers(rects)

    lefts, tops, rights, bottoms = zip(*rects)
    left, top, right, bottom = min(lefts), min(tops), max(rights), max(bottoms)
    width, height = _size()
    zoom = min((width - 2 * config.FIT_PADDING) / (right - left),
               (height - 2 * config.FIT_PADDING) / (bottom - top),
               config.MAX_FIT_ZOOM)
    return View((left + right) / 2, (top + bottom) / 2, max(zoom, 0.001))


def without_outliers(rects: list[Rect]) -> list[Rect]:
    """Group the nodes into clusters, and drop the clusters with only a few of the nodes."""
    clusters = []
    remaining = set(range(len(rects)))
    while remaining:
        cluster = [remaining.pop()]
        for index in cluster:  # grows as neighbours are found
            left, top, right, bottom = rects[index]
            left, top = left - config.CLUSTER_GAP, top - config.CLUSTER_GAP
            right, bottom = right + config.CLUSTER_GAP, bottom + config.CLUSTER_GAP
            near = [i for i in remaining if rects[i][0] <= right and rects[i][2] >= left
                    and rects[i][1] <= bottom and rects[i][3] >= top]
            remaining.difference_update(near)
            cluster += near
        clusters.append(cluster)

    smallest = min(max(map(len, clusters)), config.MIN_CLUSTER_SHARE * len(rects))
    return [rects[index] for cluster in clusters if len(cluster) >= smallest for index in cluster]


def _size() -> tuple[int, int]:
    """The node graph's size on screen. With several open, the smallest, so the nodes fit in any of them."""
    widgets = [widget for widget in QtWidgets.QApplication.allWidgets()
               if widget.metaObject().className() == _WIDGET_CLASS and widget.windowTitle() == _ROOT_TITLE]
    widgets = [widget for widget in widgets if widget.isVisible()] or widgets
    if not widgets:
        return _DEFAULT_SIZE
    # # A node graph that's squashed almost shut would otherwise give a zoom of 0 or less.
    return max(min(w.width() for w in widgets), 100), max(min(w.height() for w in widgets), 100)
