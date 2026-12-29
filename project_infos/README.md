# Webserver Creator

Made with Open Code (AI) for the world

> **Status: Early Alpha, Testing needed, Bug reports welcome, Commits appreciated**


*This Program has* **NO COPYRIGHT** *protection and is* **FREE TO USE** *for*
*everyone!*
*Feel free to use it however you want!*

*But think of: Supporting* **this original** *and committing code to it for*
*making it better will make* **EVERYBODY** *profit.*
*To copy and improve this program just for yourself is fine too but egoistic.*



This tool works completely independent from my other projects but is a great
addition for my web GUI projects.
It creates small web servers on different ports so you can run multiple web
servers on one machine or in one container.

It can also manage the web servers you allready run on your machine.


This toll makes web server hosting easy and beginner friendly for everyone!




## Features

- **Create**: name + document root + port. The root is created via mkdir
  when missing; a fresh (or empty) root receives the EMPTY TEMPLATE of
  our web projects (index.html with all base functions + the
  complete folder structure: CSS chain, favicons).
- **Start / stop / restart**: single servers, all servers - here in the
  GUI, in the TUI and on the command line.
- **State survives reboots**: every server remembers whether it was
  running; the package's boot service starts everything that was on.
- **Fresh templates open themselves**: after creating a fresh template
  the tool can open `localhost:<port>` in the browser to demonstrate
  that everything runs (plus a status message in GUI/TUI).
- **Permissions**: no dedicated web user - the servers inherit the
  permissions of the user who started the tool.
- **Per-server local-only switch**: bind a server to 127.0.0.1 instead
  of all interfaces.
- **Discovery (optional)**: finds the installed web projects of this
  project family and - when Apache2 is installed - controls it
  (restart/stop/start + rights grant on /var/www/html, executed
  automatically after every start/restart).

## Usage

```sh
webservercreator --gui   # GTK window (asks for the admin password
                          #  itself - the menu entry does exactly this)
sudo webservercreator --tui                    # text interface
sudo webservercreator create Demo --root /var/www/demo --port 8100 --open
sudo webservercreator list
sudo webservercreator start Demo
sudo webservercreator stop-all
sudo webservercreator discover
sudo webservercreator apache restart
```

## Files

| File | Purpose |
| --- | --- |
| `launcher` | installed as /usr/bin/webservercreator |
| `webservercreator/app.py` | CLI (list/create/start/stop/restart/all/discover/apache) |
| `webservercreator/servers.py` | server lifecycle (php -S + router + PID) |
| `webservercreator/roots.py` | document roots + the empty web template |
| `webservercreator/discover.py` | family projects + Apache2 control |
| `webservercreator/gui.py` | GTK window |
| `webservercreator/tui.py` | text interface |
| `packaging/template/` | the empty web template |
| `tests/test_core.py` | unit tests |

## The "Made with Open Code (AI)" standard

Projects by author Open Code (AI) with co-author @FriendlyHacker follow
this self-imposed standardized norm and are therefore easily combinable.

## License

CC0 1.0 Universal - see `LICENSE`. Author: Open Code (AI) with
@FriendlyHacker.
