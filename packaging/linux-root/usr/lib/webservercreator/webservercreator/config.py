# Made with Open Code (AI) for the world
"""Configuration, paths and the server registry.

The registry (servers.json) remembers EVERY server the tool manages,
including whether it was running ("on") - the state survives reboots
(the package's systemd unit reads it at boot and restarts every server
that was on).
"""

import json
import os
import pwd
import shutil
import subprocess

APP_NAME = "Webserver Creator"
APP_COMMAND = "webservercreator"
APP_VERSION = "1.0.0"
APP_TAGLINE = "Create and manage simple PHP web servers on your own ports"
AUTHOR = "Open Code (AI) with @FriendlyHacker"
LICENSE_NAME = "CC0 1.0 Universal"
BRANDING = "Made with Open Code (AI) for the world"

# Paths can be redirected for tests (same pattern as the other tools).
ETC = os.environ.get("WEBSERVERCREATOR_ETC", "/etc/webservercreator")
VAR = os.environ.get("WEBSERVERCREATOR_VAR", "/var/lib/webservercreator")
RUN = os.environ.get("WEBSERVERCREATOR_RUN", "/run/webservercreator")
DRY_RUN = os.environ.get("WEBSERVERCREATOR_DRY_RUN") == "1"

REGISTRY_FILE = os.path.join(ETC, "servers.json")
PID_DIR = os.path.join(RUN, "pids")
LOG_DIR = os.path.join(VAR, "logs")

# The public web template that gets copied into fresh document roots.
# The PRIVATE fork of this tool uses a different template source
# (see TEMPLATE_SOURCE below - the package sets it at install time).
TEMPLATE_SOURCE = os.environ.get(
    "WEBSERVERCREATOR_TEMPLATE",
    "/usr/share/webservercreator/template",
)

# Ports below 1024 need root; the tool warns instead of failing silently.
PRIVILEGED_PORT = 1024

# The family web projects of this workspace: recognizable markers.
FAMILY_MARKERS = {
    "Power Scheduler public (system)": "/opt/power-scheduler/start-server.sh",
    "Network Check public": None,
    "WoL custom private": None,
}


def ensure_dirs():
    for path in (ETC, VAR, RUN, PID_DIR, LOG_DIR):
        try:
            os.makedirs(path, exist_ok=True)
        except OSError:
            pass


def php_bin():
    return shutil.which("php") or "php"


def load_servers():
    ensure_dirs()
    if not os.path.isfile(REGISTRY_FILE):
        return []
    try:
        with open(REGISTRY_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def save_servers(servers):
    ensure_dirs()
    tmp = REGISTRY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(servers, handle, indent=2)
        handle.write("\n")
    os.replace(tmp, REGISTRY_FILE)


def find_free_port(start=8100, limit=100):
    """Next free port, used for the default suggestion of new servers."""
    import socket
    for port in range(start, start + limit):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if probe.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start


def port_in_use(port):
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        return probe.connect_ex(("127.0.0.1", port)) == 0


def current_user():
    """The user that started the tool (sudo-aware)."""
    sudo_user = os.environ.get("SUDO_USER")
    if sudo_user:
        return sudo_user
    return pwd.getpwuid(os.getuid()).pw_name


def _log(message):
    if DRY_RUN:
        print("[dry-run] " + message)


def chown_tree(path):
    """The web server inherits the permissions of the user who started the
    script (task rule: no dedicated web user needed)."""
    if DRY_RUN:
        _log("chown -R %s %s" % (current_user(), path))
        return
    try:
        uid = pwd.getpwnam(current_user()).pw_uid
        gid = pwd.getpwnam(current_user()).pw_gid
        for dirpath, dirnames, filenames in os.walk(path):
            for name in dirnames + filenames:
                try:
                    os.chown(os.path.join(dirpath, name), uid, gid)
                except (OSError, PermissionError):
                    pass
    except (KeyError, OSError):
        pass
