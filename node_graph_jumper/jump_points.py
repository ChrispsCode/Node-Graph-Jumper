"""
Jump points: what each button remembers, and saving them in the script.

They're stored as JSON in a hidden knob on the root node (the Project Settings),
so they're saved and opened with the script.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import nuke

from node_graph_jumper import config, logger
from node_graph_jumper.nuke_utils.nuke_node import NukeNode


@dataclass
class JumpPoint:
    """The view is used when there are no node names, or when none of those nodes exist any more."""
    x: float = 0.0
    y: float = 0.0
    zoom: float = 1.0
    nodes: list[str] = field(default_factory=list)
    text: str = ""
    color: str = ""
    icon: str = ""  # just the file name, see icons.py

    def to_dict(self) -> dict:
        # # One string, because square brackets would make NukeNode store the lot as base64.
        # # Node names can't have spaces.
        return {**asdict(self), 'nodes': " ".join(self.nodes)}

    @classmethod
    def from_dict(cls, data: dict) -> JumpPoint:
        known = {key: value for key, value in data.items() if key in cls.__dataclass_fields__}
        return cls(**{**known, 'nodes': known.get('nodes', "").split()})


class _Root(NukeNode):
    store_knob_name = config.KNOB_DATA
    store_knob_tab = config.KNOB_TAB


def load() -> dict[str, JumpPoint]:
    """The open script's jump points by id, in button order."""
    try:
        points = _Root(nuke.root()).data.get('points', {})
        return {point_id: JumpPoint.from_dict(point) for point_id, point in points.items()}
    except Exception as e:
        logger.error("Couldn't read this script's jump points: %s", e)
        return {}


def save(points: dict[str, JumpPoint]) -> None:
    """Store the jump points, without that counting as a change to the script.

    So changing a button never causes a "save changes?" prompt by itself. It's kept the
    next time the script is saved.
    """
    root = _Root(nuke.root())
    was_modified = root.modified()
    # # Not undoable, or Ctrl+Z in the node graph would quietly change the buttons.
    nuke.Undo.disable()
    try:
        root.data = {'points': {point_id: point.to_dict() for point_id, point in points.items()}}
    finally:
        nuke.Undo.enable()
        root.setModified(was_modified)


def new_id(points: dict[str, JumpPoint]) -> str:
    return str(max((int(point_id) for point_id in points), default=0) + 1)
