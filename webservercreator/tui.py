# Made with Open Code (AI) for the world
"""Text interface (emulated GUI for terminals) of Webserver Creator."""

import os
import sys

from . import config, discover, roots, servers


def _clear():
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def _read_key():
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        return sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def _render(message=""):
    _clear()
    print("=" * 78)
    print(" %s %s - %s" % (config.APP_NAME, config.APP_VERSION, config.APP_TAGLINE))
    print("=" * 78)
    if message:
        print(" " + message)
        print("-" * 78)
    registry = config.load_servers()
    if not registry:
        print(" No servers yet. Press [n] to create one.")
    else:
        print(" %-3s %-22s %-7s %-18s %s" % ("#", "Name", "Port", "State", "Document root"))
        print("-" * 78)
        for index, entry in enumerate(registry, 1):
            server = servers.normalize(entry)
            print(" %-3d %-22s %-7d %-18s %s" % (
                index, server["name"][:22], server["port"],
                servers.status(server)[:18], server["root"]))
    print("-" * 78)
    print(" [n]ew  [1-9] start  [s]top selected  [r]estart selected")
    print(" [a]ll start  [z] all stop  [d]iscover  [q]uit")
    print(" Registry: %s" % config.REGISTRY_FILE)
    print("=" * 78)


def _select_number(registry):
    raw = input(" Number: ").strip()
    if not raw.isdigit():
        return None
    index = int(raw) - 1
    if 0 <= index < len(registry):
        return servers.normalize(registry[index])
    return None


def _set_state(name, state):
    registry = config.load_servers()
    for entry in registry:
        if entry.get("name") == name:
            entry["state"] = state
    config.save_servers(registry)


def _create():
    import os
    import uuid
    name = input(" Server name: ").strip()
    if not name:
        return "Name is required."
    root = input(" Document root (created when missing): ").strip()
    if not root:
        return "Document root is required."
    default_port = config.find_free_port()
    raw = input(" Port [%d]: " % default_port).strip()
    port = int(raw) if raw.isdigit() else default_port
    server = {
        "id": uuid.uuid4().hex[:8],
        "name": name,
        "port": port,
        "root": os.path.abspath(os.path.expanduser(root)),
        "state": "on",
        "created": "",
        "template": True,
    }
    ok, message = roots.create_root(server)
    if not ok:
        return message
    registry = config.load_servers()
    registry.append(server)
    config.save_servers(registry)
    ok, message = servers.start(server)
    open_it = input(" Open localhost:%d in the browser? [y/N]: " % port).strip().lower()
    if open_it in ("y", "yes", "j", "ja"):
        roots.open_in_browser(server)
    return message


def main():
    if not sys.stdin.isatty():
        print("The text interface needs an interactive terminal.")
        return 1
    # Managing servers writes the registry in /etc - without root every
    # action would fail individually; better to say it once up front.
    if not (config.DRY_RUN or os.geteuid() == 0
            or os.environ.get("WEBSERVERCREATOR_ALLOW_NONROOT") == "1"):
        print("Webserver Creator needs root permissions for the registry"
              " (/etc/webservercreator). Please run with sudo.")
        return 1
    message = ""
    while True:
        _render(message)
        message = ""
        key = _read_key().lower()
        registry = config.load_servers()
        if key == "q":
            return 0
        if key == "n":
            message = _create()
        elif key.isdigit() and key != "0":
            index = int(key) - 1
            if 0 <= index < len(registry):
                server = servers.normalize(registry[index])
                ok, msg = servers.start(server)
                if ok:
                    _set_state(server["name"], "on")
                message = "%s: %s" % (server["name"], msg)
        elif key == "s":
            server = _select_number(registry)
            if server:
                ok, msg = servers.stop(server)
                if ok:
                    _set_state(server["name"], "off")
                message = "%s: %s" % (server["name"], msg)
        elif key == "r":
            server = _select_number(registry)
            if server:
                ok, msg = servers.restart(server)
                if ok:
                    _set_state(server["name"], "on")
                message = "%s: %s" % (server["name"], msg)
        elif key == "a":
            for entry in config.load_servers():
                server = servers.normalize(entry)
                ok, msg = servers.start(server)
                if ok:
                    _set_state(server["name"], "on")
            message = "All servers started."
        elif key == "z":
            for entry in config.load_servers():
                server = servers.normalize(entry)
                servers.stop(server)
                _set_state(server["name"], "off")
            message = "All servers stopped."
        elif key == "d":
            found = discover.find_family_projects()
            lines = ["Family projects: %d" % len(found)]
            for path in found:
                lines.append("  " + path)
            unit = discover.apache_unit()
            if unit:
                lines.append("Apache2 unit '%s', running: %s" % (
                    unit, discover.apache_running()))
                raw = input(" Apache2 control? (r)estart / (s)top / st(a)rt / (n)o: ").strip().lower()
                if raw in ("r", "restart"):
                    ok, msg = discover.apache_control("restart")
                    if ok:
                        rights_ok, rights_msg = discover.apache_grant_rights()
                        lines.append(rights_msg)
                elif raw in ("s", "stop"):
                    ok, msg = discover.apache_control("stop")
                elif raw in ("a", "start"):
                    ok, msg = discover.apache_control("start")
                    if ok:
                        rights_ok, rights_msg = discover.apache_grant_rights()
                        lines.append(rights_msg)
            message = " | ".join(lines)
