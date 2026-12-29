# Made with Open Code (AI) for the world
"""Command line interface of Webserver Creator."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid

from . import config, discover, roots, servers


def _print_servers():
    registry = config.load_servers()
    if not registry:
        print("No servers configured yet.")
        return 0
    print("%-24s %-7s %-9s %s" % ("Name", "Port", "State", "Document root"))
    print("-" * 78)
    for entry in registry:
        server = servers.normalize(entry)
        live = servers.status(server)
        print("%-24s %-7d %-9s %s" % (
            server["name"][:24], server["port"], live, server["root"]))
    return 0


def _get(name):
    for entry in config.load_servers():
        if entry.get("name") == name:
            return servers.normalize(entry)
    return None


def _require_root():
    if config.DRY_RUN:
        return True
    if os.geteuid() == 0:
        return True
    if os.environ.get("WEBSERVERCREATOR_ALLOW_NONROOT") == "1":
        # Tests + portable runs: the registry then lives in the redirected
        # paths (WEBSERVERCREATOR_ETC), no system folder is touched.
        return True
    print("Webserver Creator needs root permissions for the registry"
          " (/etc/webservercreator). Please run with sudo or pkexec.")
    return False


def _relaunch_gui_as_root():
    """GUI start without root: re-run the program via pkexec.

    pkexec resets the process environment, so the display variables of
    the calling desktop session are handed over explicitly - without
    them the root GUI could never open a window. Returns None when the
    relaunch is not possible.
    """
    if shutil.which("pkexec") is None or not sys.argv or not sys.argv[0]:
        return None
    program = os.path.abspath(sys.argv[0])
    if not os.path.isfile(program) or not os.access(program, os.X_OK):
        return None
    if not any(os.environ.get(var) for var in ("DISPLAY", "WAYLAND_DISPLAY")):
        return None
    command = ["pkexec", "env"]
    for var in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR",
                "XAUTHORITY", "XDG_SESSION_TYPE"):
        value = os.environ.get(var, "")
        if value:
            command.append("%s=%s" % (var, value))
    command.extend([program, "--gui"])
    try:
        return subprocess.call(command)
    except OSError:
        return None


def _run_gui():
    if not _require_root():
        code = _relaunch_gui_as_root()
        if code is not None:
            return code
        print("Webserver Creator needs root permissions. Start it from the")
        print("application launcher (it asks for the admin password itself),")
        print("or run:  sudo webservercreator --gui")
        return 1
    try:
        from . import gui
    except ImportError:
        print("GTK 3 is not available. Install python3-gi and gir1.2-gtk-3.0, or use --tui.")
        return 1
    return gui.main()


def cmd_list(_args):
    return _print_servers()


def cmd_create(args):
    if not _require_root():
        return 1
    port = args.port or config.find_free_port()
    if config.port_in_use(port):
        print("Port %d is already in use." % port)
        return 1
    registry = config.load_servers()
    for entry in registry:
        if entry.get("port") == port:
            print("Port %d is already managed by '%s'." % (port, entry.get("name")))
            return 1
    server = {
        "id": uuid.uuid4().hex[:8],
        "name": args.name,
        "port": port,
        "root": os.path.abspath(os.path.expanduser(args.root)),
        "state": "on",
        "created": "",
        "template": True,
    }
    ok, message = roots.create_root(server)
    print(message)
    if not ok:
        return 1
    registry.append(server)
    config.save_servers(registry)
    ok, message = servers.start(server)
    print(message)
    if args.open and ok:
        ok_open, message = roots.open_in_browser(server)
        if ok_open:
            print(message)
    print("Server '%s' created on port %d." % (server["name"], port))
    return 0


def cmd_start(args):
    if not _require_root():
        return 1
    server = _get(args.name)
    if not server:
        print("Server not found: %s" % args.name)
        return 1
    ok, message = servers.start(server)
    print(message)
    if ok:
        _set_state(args.name, "on")
    return 0 if ok else 1


def cmd_stop(args):
    if not _require_root():
        return 1
    server = _get(args.name)
    if not server:
        print("Server not found: %s" % args.name)
        return 1
    ok, message = servers.stop(server)
    print(message)
    if ok:
        _set_state(args.name, "off")
    return 0 if ok else 1


def cmd_restart(args):
    if not _require_root():
        return 1
    server = _get(args.name)
    if not server:
        print("Server not found: %s" % args.name)
        return 1
    ok, message = servers.restart(server)
    print(message)
    return 0 if ok else 1


def _set_state(name, state):
    registry = config.load_servers()
    for entry in registry:
        if entry.get("name") == name:
            entry["state"] = state
    config.save_servers(registry)


def cmd_start_all(_args):
    if not _require_root():
        return 1
    ok_count = 0
    for entry in config.load_servers():
        server = servers.normalize(entry)
        ok, message = servers.start(server)
        print("%s: %s" % (server["name"], message))
        if ok:
            _set_state(server["name"], "on")
            ok_count += 1
    print("%d server(s) started." % ok_count)
    return 0


def cmd_stop_all(_args):
    if not _require_root():
        return 1
    for entry in config.load_servers():
        server = servers.normalize(entry)
        ok, message = servers.stop(server)
        print("%s: %s" % (server["name"], message))
        if ok:
            _set_state(server["name"], "off")
    return 0


def cmd_discover(_args):
    found = discover.find_family_projects()
    print("Family web projects found: %d" % len(found))
    for path in found:
        print("  " + path)
    unit = discover.apache_unit()
    if unit:
        print("Apache2: unit '%s', running: %s" % (unit, discover.apache_running()))
    else:
        print("Apache2: not installed.")
    return 0


def cmd_apache(args):
    if not _require_root():
        return 1
    ok, message = discover.apache_control(args.action)
    print(message)
    if ok and args.action in ("start", "restart"):
        rights_ok, rights_message = discover.apache_grant_rights()
        print(rights_message)
    return 0 if ok else 1


def build_parser():
    parser = argparse.ArgumentParser(
        prog=config.APP_COMMAND,
        description="%s - %s" % (config.APP_NAME, config.APP_TAGLINE),
    )
    parser.add_argument("--version", action="version",
                        version="%s %s" % (config.APP_NAME, config.APP_VERSION))
    parser.add_argument("--gui", action="store_true", help="Open the GTK window")
    parser.add_argument("--tui", action="store_true", help="Open the text interface")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="List the managed servers")
    sub.add_parser("gui", help="Open the GTK window")
    sub.add_parser("tui", help="Open the text interface")

    create = sub.add_parser("create", help="Create + start a new web server")
    create.add_argument("name", help="Server name")
    create.add_argument("--root", required=True, help="Document root (created via mkdir when missing)")
    create.add_argument("--port", type=int, default=None,
                        help="Port (default: the next free one from 8100)")
    create.add_argument("--open", action="store_true",
                        help="Open localhost:<port> in the browser after creation")

    start = sub.add_parser("start", help="Start one server")
    start.add_argument("name")
    stop = sub.add_parser("stop", help="Stop one server")
    stop.add_argument("name")
    restart = sub.add_parser("restart", help="Restart one server")
    restart.add_argument("name")

    sub.add_parser("start-all", help="Start every managed server")
    sub.add_parser("stop-all", help="Stop every managed server")
    sub.add_parser("discover", help="Find family projects + Apache2")

    apache = sub.add_parser("apache", help="Control the Apache2 service")
    apache.add_argument("action", choices=("start", "stop", "restart"))
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.gui:
        args.command = "gui"
    elif args.tui:
        args.command = "tui"

    if args.command == "gui":
        return _run_gui()
    if args.command in (None, "tui"):
        from . import tui
        return tui.main()
    if args.command == "list":
        return cmd_list(args)
    if args.command == "create":
        return cmd_create(args)
    if args.command == "start":
        return cmd_start(args)
    if args.command == "stop":
        return cmd_stop(args)
    if args.command == "restart":
        return cmd_restart(args)
    if args.command == "start-all":
        return cmd_start_all(args)
    if args.command == "stop-all":
        return cmd_stop_all(args)
    if args.command == "discover":
        return cmd_discover(args)
    if args.command == "apache":
        return cmd_apache(args)
    _print_servers()
    return 0


if __name__ == "__main__":
    sys.exit(main())
