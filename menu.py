"""
Node Graph Jumper menu. Nuke must always launch, even when the tool is broken or
unsupported: a green line on success, a red line plus traceback on failure.

The panel is registered as a string that imports node_graph_jumper when it's opened, so
nothing from the tool is imported at launch.
"""


class SkipImport(Exception):
    """Quietly skip loading the tool (the reason has already been printed)."""


SUPPORTED_NUKE_MAJORS = {15, 17}

try:
    import nuke
    import nukescripts

    if nuke.NUKE_VERSION_MAJOR not in SUPPORTED_NUKE_MAJORS:
        print(f"\033[31m[jumper] Warning: Node Graph Jumper supports Nuke {sorted(SUPPORTED_NUKE_MAJORS)}, "
              f"this is Nuke {nuke.NUKE_VERSION_MAJOR}. Node Graph Jumper is about to register but might not work as expected!\033[0m")
        # raise SkipImport

    # # Adds it to Windows > Custom. The id is saved in workspaces, so it can't change.
    nukescripts.panels.registerWidgetAsPanel("__import__('node_graph_jumper').JumperPanel", "Node Graph Jumper",
                                             "node_graph_jumper.JumperPanel")

    print("\033[32m[jumper] Node Graph Jumper panel added successfully.\033[0m")

except SkipImport:
    pass

except ImportError:
    import traceback
    print("\033[31m[jumper] Node Graph Jumper import failed:")
    traceback.print_exc()
    print("\033[0m")

except Exception:
    import traceback
    print("\033[31m[jumper] Node Graph Jumper menu setup failed:")
    traceback.print_exc()
    print("\033[0m")
