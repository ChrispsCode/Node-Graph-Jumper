"""
Constants for the whole tool. Edit values here rather than in the modules.
"""

from __future__ import annotations

import logging
import nuke

# # The tool's name, for anything that needs one, like CUSTOM_PANEL_BORDER_SIZE or QSettings.
# # It ends up in people's own settings, so it can't change once the tool ships.
TOOL_NAME = "Node Graph Jumper"

# #----------------------------------------------------------------------------
# # Jumping

# # A button set from this many nodes or fewer always fits every one of them. With more, it
# # fits where most of them are, so a node that ends up far away doesn't zoom the view out.
MAX_EXACT_NODES = 10

# # Nodes closer than this (in node graph units) belong to the same cluster. In real comps,
# # everything was within about 750 of something else.
CLUSTER_GAP = 1000

# # A smaller cluster still counts if it has at least this share of the nodes, so a selection
# # that's in two halves keeps both.
MIN_CLUSTER_SHARE = 0.2

# # Screen pixels left around the nodes, and the closest a jump to nodes zooms in.
FIT_PADDING = 30
MAX_FIT_ZOOM = 1.0

# #----------------------------------------------------------------------------
# # Buttons

BUTTON_SIZE = 34

# # New buttons take the first colour that isn't used yet. All of them are in the Color menu.
COLORS = {
    "Red": "#b5483f",
    "Orange": "#c97b35",
    "Yellow": "#cdb04a",
    "Green": "#5f9c4e",
    "Teal": "#3f9c95",
    "Blue": "#4a7dbb",
    "Purple": "#8465ad",
    "Pink": "#bd6793",
    "Grey": "#707070",
}

# # Extra folders for the icon browser, on top of Nuke's own icons. Scripts only store the
# # file name, so it's looked for in these first, in order, and then in Nuke's.
ICON_FOLDERS: list[str] = []

# #----------------------------------------------------------------------------
# # Knobs added to the Project Settings (the root node). Saved scripts depend on these
# # names, so they can't change once the tool ships.

KNOB_TAB = "node_graph_jumper_tab"
KNOB_DATA = "node_graph_jumper"

# #----------------------------------------------------------------------------
# # Logging


def nuke_verbosity() -> int:
    """Return the -V level Nuke was launched with (0 if absent).

    Nuke has no API for it, so parse nuke.rawArgs. A bare -V acts as level 2
    (it sets nuke.env['PluginsVerbose'], same as -V 2).
    """
    if nuke.env.get('PluginsVerbose'):
        return 2

    args = nuke.rawArgs
    for i, arg in enumerate(args):
        if arg == "-V":
            nxt = args[i + 1] if i + 1 < len(args) else ""
            return int(nxt) if nxt.isdigit() else 2
    return 0


_VERBOSITY = nuke_verbosity()

if _VERBOSITY >= 2:
    LOG_LEVEL = logging.DEBUG
elif _VERBOSITY == 1:
    LOG_LEVEL = logging.INFO
else:
    LOG_LEVEL = logging.WARNING

# # The tag at the start of every log line: [jumper] INFO: ...
LOG_TAG = "jumper"

# # "full"  -> [jumper.module.function:line] INFO: message   (development)
# # "short" -> [jumper] INFO: message                         (release)
LOG_PREFIX_STYLE = "full" if _VERBOSITY >= 2 else "short"

# # How much of a coloured line gets the colour (terminal only):
# # "label" -> just the start, [jumper] ERROR:
# # "line"  -> the whole line
LOG_COLOR_STYLE = "label"
