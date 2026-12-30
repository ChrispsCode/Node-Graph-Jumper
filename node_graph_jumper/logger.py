"""
Node Graph Jumper's logger, copied from Precomper's (a simplified copy of TMM's).

    from node_graph_jumper import logger

    logger.info("Jumped to %s", name)
    logger.warning("None of the nodes exist any more")
    logger.info("Saved", color="green")

Output goes to two places:

- The terminal (the real one, sys.__stdout__/__stderr__), optionally in
  colour. Warnings and errors are coloured by default, info and debug only
  when color= is given.
- In GUI Nuke only, the Script Editor (print) and, for warnings and above,
  Nuke's error console (nuke.warning/error). Never coloured, because the
  Script Editor shows ANSI codes as junk.

Changes from TMM's version: the caller's module, function and line come from
logging's own `stacklevel` instead of walking the stack by hand, there are no
per-module child loggers, and the Script Editor copy is skipped in terminal
Nuke, where it would duplicate the terminal line.
"""

from __future__ import annotations

import logging
import sys

from node_graph_jumper import config

try:
    import nuke
except ImportError:
    nuke = None

# #----------------------------------------------------------------------------
# # Colours (terminal only)

_RESET = "\033[0m"

_NAMED_COLORS = {
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "grey": "\033[90m",
    "gray": "\033[90m",
}

_LEVEL_COLORS = {
    logging.DEBUG: _NAMED_COLORS["grey"],
    logging.INFO: _NAMED_COLORS["cyan"],
    logging.WARNING: _NAMED_COLORS["yellow"],
    logging.ERROR: _NAMED_COLORS["red"],
    logging.CRITICAL: "\033[1m" + _NAMED_COLORS["red"],
}


def _resolve_color(level: int, color: bool | str | None) -> str | None:
    """Turn the color= argument into an ANSI code, or None for no colour.

    None (the default) colours warnings and above only. True uses the
    level's colour, a name like "green" uses that colour, False turns it off.
    """
    if color is None:
        return _LEVEL_COLORS[level] if level >= logging.WARNING else None
    if color is True:
        return _LEVEL_COLORS.get(level)
    if isinstance(color, str):
        return _NAMED_COLORS.get(color.lower(), _LEVEL_COLORS.get(level))
    return None


# #----------------------------------------------------------------------------
# # Formatting and handlers

class _Formatter(logging.Formatter):

    def __init__(self, colorize: bool):
        super().__init__()
        self.colorize = colorize

    def format(self, record: logging.LogRecord) -> str:
        if config.LOG_PREFIX_STYLE == "full":
            prefix = f"{config.LOG_TAG}.{record.module}.{record.funcName}:{record.lineno}"
        else:
            prefix = config.LOG_TAG

        label = f"[{prefix}] {record.levelname}:"
        message = record.getMessage()

        color = getattr(record, "ansi_color", None)
        if not self.colorize or not color:
            return f"{label} {message}"
        if config.LOG_COLOR_STYLE == "label":
            return f"{color}{label}{_RESET} {message}"
        return f"{color}{label} {message}{_RESET}"


class _TerminalHandler(logging.Handler):
    """Writes to the real terminal. Warnings and above go to stderr.

    Uses sys.__stdout__ rather than sys.stdout because GUI Nuke points
    sys.stdout at the Script Editor.
    """

    def __init__(self):
        super().__init__()
        self.setFormatter(_Formatter(colorize=True))

    def emit(self, record: logging.LogRecord) -> None:
        stream = sys.__stderr__ if record.levelno >= logging.WARNING else sys.__stdout__
        if stream is None:
            return
        try:
            stream.write(self.format(record) + "\n")
            stream.flush()
        except Exception:
            self.handleError(record)


class _NukeConsoleHandler(logging.Handler):
    """GUI Nuke only: the Script Editor, plus the error console for warnings and up."""

    def __init__(self):
        super().__init__()
        self.setFormatter(_Formatter(colorize=False))

    def emit(self, record: logging.LogRecord) -> None:
        if nuke is None or not nuke.GUI:
            return
        try:
            text = self.format(record)
            if record.levelno >= logging.CRITICAL:
                nuke.critical(text)
            elif record.levelno >= logging.ERROR:
                nuke.error(text)
            elif record.levelno >= logging.WARNING:
                nuke.warning(text)
            print(text)
        except Exception:
            self.handleError(record)


# #----------------------------------------------------------------------------
# # Setup. Handlers are replaced (not just added once) so a reload picks up
# # changes to this module instead of keeping the old handler classes.

_logger = logging.getLogger(config.LOG_TAG)
_logger.propagate = False
_logger.setLevel(config.LOG_LEVEL)

for _handler in list(_logger.handlers):
    _logger.removeHandler(_handler)
_logger.addHandler(_TerminalHandler())
_logger.addHandler(_NukeConsoleHandler())


# #----------------------------------------------------------------------------
# # Public API

def _log(level: int, msg: str, *args, color: bool | str | None = None) -> None:
    # # stacklevel=3 skips _log and the public function, so the record's
    # # module, function and line are the caller's.
    _logger.log(level, msg, *args, stacklevel=3,
                extra={"ansi_color": _resolve_color(level, color)})


def debug(msg: str, *args, color: bool | str | None = None) -> None:
    _log(logging.DEBUG, msg, *args, color=color)


def info(msg: str, *args, color: bool | str | None = None) -> None:
    _log(logging.INFO, msg, *args, color=color)


def warning(msg: str, *args, color: bool | str | None = None) -> None:
    _log(logging.WARNING, msg, *args, color=color)


def error(msg: str, *args, color: bool | str | None = None) -> None:
    _log(logging.ERROR, msg, *args, color=color)


def critical(msg: str, *args, color: bool | str | None = None) -> None:
    _log(logging.CRITICAL, msg, *args, color=color)


def set_level(level: int) -> None:
    """Change the level for this session, e.g. set_level(logging.DEBUG).

    A reload puts it back to config.LOG_LEVEL.
    """
    _logger.setLevel(level)
