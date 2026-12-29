# Made with Open Code (AI) for the world
"""Document root creation with the empty family template.

A fresh (or empty) document root gets the empty template of our public web
projects: index.html with all base functions, the full folder structure
with the CSS chain and the favicon set. The template source is the
project's own copy (installed to /usr/share/webservercreator/template);
the PRIVATE fork installs a private template instead.
"""

import os
import shutil

from . import config
from .config import DRY_RUN


def _log(message):
    if DRY_RUN:
        print("[dry-run] " + message)


def root_is_empty(path):
    try:
        return not any(os.scandir(path))
    except OSError:
        return True


def create_root(server):
    """mkdir -p + template when empty. Returns (ok, message)."""
    path = server["root"]
    made = False
    if not os.path.isdir(path):
        _log("mkdir -p " + path)
        if not DRY_RUN:
            try:
                os.makedirs(path, exist_ok=True)
            except OSError as exc:
                return False, "cannot create %s: %s" % (path, exc)
        made = True

    if made or root_is_empty(path):
        source = config.TEMPLATE_SOURCE
        if os.path.isdir(source):
            _log("copy template %s -> %s" % (source, path))
            if not DRY_RUN:
                try:
                    for entry in os.listdir(source):
                        src = os.path.join(source, entry)
                        dst = os.path.join(path, entry)
                        if os.path.isdir(src):
                            shutil.copytree(src, dst, dirs_exist_ok=True)
                        else:
                            shutil.copy2(src, dst)
                except OSError as exc:
                    return False, "template copy failed: %s" % exc
            config.chown_tree(path)
            return True, "root created + template installed"
        return True, "root created (no template found at %s)" % source
    return True, "root exists (not empty - nothing copied)"


def _system_open(url):
    for opener in ("xdg-open",):
        if shutil.which(opener):
            return [opener, url]
    return None


def open_in_browser(server):
    """Opens localhost:<port> in the browser (after a fresh template) to
    demonstrate that everything runs."""
    url = "http://localhost:%d/" % server["port"]
    command = _system_open(url)
    if command is None:
        return False, "no browser opener found (xdg-open)"
    _log("open " + url)
    if DRY_RUN:
        return True, url
    import subprocess
    try:
        subprocess.Popen(command)
    except OSError as exc:
        return False, str(exc)
    return True, "opened " + url
