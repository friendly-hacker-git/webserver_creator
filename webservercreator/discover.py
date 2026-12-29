# Made with Open Code (AI) for the world
"""Optional discovery: the family web projects and Apache2.

Best effort - the GUI lists everything it finds and offers the same
start/stop/restart controls for it.
"""

import os
import shutil
import subprocess

from . import config
from .config import DRY_RUN

# Recognizable installed paths of the family projects (packages + source).
FAMILY_PATHS = [
    "/opt/power-scheduler",
    "/usr/lib/power-scheduler",
    "/usr/lib/open-code-kontingent",
    "/usr/lib/open-code-kontingent-public",
]

APACHE_UNITS = ("apache2", "httpd")


def find_family_projects():
    """Installed family web projects (start-server.sh present)."""
    found = []
    for base in FAMILY_PATHS:
        if os.path.isfile(os.path.join(base, "start-server.sh")):
            found.append(base)
    return found


def apache_unit():
    for unit in APACHE_UNITS:
        if shutil.which("systemctl"):
            result = subprocess.run(
                ["systemctl", "list-unit-files", "%s.service" % unit],
                capture_output=True, text=True,
            )
            if result.returncode == 0 and ("%s.service" % unit) in result.stdout:
                return unit
    return None


def apache_running():
    unit = apache_unit()
    if not unit:
        return None
    result = subprocess.run(
        ["systemctl", "is-active", "%s.service" % unit],
        capture_output=True, text=True,
    )
    return result.stdout.strip() == "active"


def apache_control(action):
    """restart | stop | start - returns (ok, message)."""
    unit = apache_unit()
    if not unit:
        return False, "Apache2 is not installed (no %s unit)." % " or ".join(APACHE_UNITS)
    command = ["systemctl", action, "%s.service" % unit]
    if DRY_RUN:
        print("[dry-run] " + " ".join(command))
        return True, " ".join(command)
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        return False, (result.stderr or result.stdout).strip()
    return True, "Apache2 %s done" % action


def apache_grant_rights():
    """chown -R <username>:www-data /var/www/html && chmod -R 777 (task spec
    - executed after every Apache start/restart when rights are missing)."""
    web_root = "/var/www/html"
    if not os.path.isdir(web_root):
        return False, "%s does not exist" % web_root
    user = config.current_user()
    commands = [
        ["chown", "-R", "%s:www-data" % user, web_root],
        ["chmod", "-R", "777", web_root],
    ]
    for command in commands:
        if DRY_RUN:
            print("[dry-run] " + " ".join(command))
            continue
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            return False, (result.stderr or result.stdout).strip()
    return True, "rights on %s granted to %s:www-data (777)" % (web_root, user)
