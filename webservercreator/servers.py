# Made with Open Code (AI) for the world
"""Server lifecycle: create, start, stop, restart, status.

Every managed web server is a PHP built-in server (php -S) that this tool
starts with a small router (same pattern as the family projects). The
process runs in the background with its PID in /run/webservercreator; the
STATE ("on"/"off") is remembered in the registry, so the boot service of
the package can restart every server that was on after a reboot.
"""

import os
import signal
import subprocess
import time

from . import config
from .config import DRY_RUN

ROUTER_TEMPLATE = """<?php
/* Web server managed by Webserver Creator - blocks private files. */
$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
$path = is_string($path) ? rawurldecode($path) : '/';
if (preg_match('#(^|/)\\.[^/]+#', $path) || preg_match('#\\.(json|log|lock|tmp)$#i', $path)) {
    http_response_code(403);
    exit;
}
return false;
"""


def _log(message):
    if DRY_RUN:
        print("[dry-run] " + message)


def normalize(server):
    """One registry entry with safe defaults."""
    return {
        "id": str(server.get("id", "")),
        "name": str(server.get("name", "")),
        "port": int(server.get("port", 0)),
        "root": str(server.get("root", "")),
        "state": "on" if server.get("state", "off") == "on" else "off",
        "created": str(server.get("created", "")),
        "template": bool(server.get("template", False)),
    }


def _router_path(server_id):
    return os.path.join(config.RUN, "router-%s.php" % server_id)


def _pid_file(server_id):
    return os.path.join(config.PID_DIR, "%s.pid" % server_id)


def _log_file(server_id):
    return os.path.join(config.LOG_DIR, "%s.log" % server_id)


def running(server):
    """True when the managed process is alive."""
    pid_file = _pid_file(server["id"])
    if not os.path.isfile(pid_file):
        return False
    try:
        with open(pid_file, "r", encoding="utf-8") as handle:
            pid = int(handle.read().strip())
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def stop(server):
    if not running(server):
        if server["state"] == "on":
            server["state"] = "off"
        return True, "not running"
    pid_file = _pid_file(server["id"])
    with open(pid_file, "r", encoding="utf-8") as handle:
        pid = int(handle.read().strip())
    _log("kill %d" % pid)
    if not DRY_RUN:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(20):
            try:
                os.kill(pid, 0)
                time.sleep(0.1)
            except OSError:
                break
        try:
            os.remove(pid_file)
        except OSError:
            pass
    return True, "stopped"


def start(server):
    if running(server):
        return True, "already running"
    if not os.path.isdir(server["root"]):
        return False, "document root is missing"
    router = _router_path(server["id"])
    if not DRY_RUN:
        with open(router, "w", encoding="utf-8") as handle:
            handle.write(ROUTER_TEMPLATE)
    log_file = _log_file(server["id"])
    bind = "127.0.0.1" if server.get("local_only") else "0.0.0.0"
    command = [
        config.php_bin(), "-S", "%s:%d" % (bind, server["port"]),
        "-t", server["root"], router,
    ]
    _log("start: " + " ".join(command))
    if DRY_RUN:
        return True, "started (dry run)"
    try:
        with open(log_file, "ab") as log_handle:
            process = subprocess.Popen(
                command, stdout=log_handle, stderr=log_handle,
                start_new_session=True,
            )
    except OSError as exc:
        return False, str(exc)
    os.makedirs(config.PID_DIR, exist_ok=True)
    with open(_pid_file(server["id"]), "w", encoding="utf-8") as handle:
        handle.write(str(process.pid))
    return True, "started on port %d" % server["port"]


def restart(server):
    stop(server)
    time.sleep(0.3)
    ok, message = start(server)
    return ok, "restarted" if ok else message


def status(server):
    if running(server):
        return "running (port %d)" % server["port"]
    return "off"
