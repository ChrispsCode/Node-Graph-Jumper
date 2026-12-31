# Node Graph Jumper

### Designed by Harry Chrisp, coded with Claude

A Nuke panel of buttons that jump to places in the node graph. Tested in Nuke 15 and 17. Other versions print a warning at launch, but still load it.

## Install

Clone with `--recurse-submodules` (it uses [nuke_utils](https://github.com/ChrispsCode/nuke_utils)), then in `~/.nuke/init.py`:

```python
nuke.pluginAddPath("/path/to/Node-Graph-Jumper")
```

Open it from *Windows > Custom > Node Graph Jumper*, and save it in your workspace.

## Using it

| | |
|---|---|
| **+** | Add a button for the selected nodes, or for the current view if nothing is selected |
| **Click** | Jump there |
| **Ctrl+click** | Set the button again, from the selection or the current view |
| **Right-click** | Text, icon, color, move, delete, and setting it to the view while nodes are selected |

- **Buttons set from nodes** zoom to fit those nodes wherever they are now, so the view grows as a section does. Nodes are found by name, so a renamed one is no longer found. If they're all gone, the button goes to where they were.
- **More than 10 nodes:** it fits where most of them are, and ignores the odd one that has ended up far away.
- **Buttons are saved in the script**, but changing them doesn't mark it as modified, so Nuke won't ask to save if that's all you did.
- Buttons only work in the main node graph. In a Group's own tab they do nothing but log a line.

The limits, colors and extra icon folders are in `node_graph_jumper/config.py`.

Nuke puts a border of about 20 pixels around every custom panel. To change it for this one, set an environment variable in your `menu.py`:

```python
import json, os
os.environ['CUSTOM_PANEL_BORDER_SIZE'] = json.dumps({'Node Graph Jumper': 0})
```

## License

[MIT with the Commons Clause](LICENSE). Free to use, including on paid work, and to change and share, as long as you keep the license and copyright notice. You can't sell it, or a product that's mostly this tool.
