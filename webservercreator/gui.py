# Made with Open Code (AI) for the world
"""GTK window: server list, create dialog, start/stop/restart controls,
Apache2 + family project discovery, status bar."""

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from . import config, discover, roots, servers  # noqa: E402


class CreateDialog(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title="New web server", transient_for=parent, modal=True)
        self.set_default_size(460, 260)
        self.add_button("Cancel", Gtk.ResponseType.CANCEL)
        self.add_button("Create", Gtk.ResponseType.OK)

        box = self.get_content_area()
        box.set_spacing(8)
        box.set_margin_top(10)

        self.name_entry = Gtk.Entry()
        self.name_entry.set_placeholder_text("Server name")
        box.pack_start(Gtk.Label(label="Server name", xalign=0), False, False, 0)
        box.pack_start(self.name_entry, False, False, 0)

        self.root_entry = Gtk.Entry()
        self.root_entry.set_placeholder_text("/var/www/my-server")
        box.pack_start(Gtk.Label(label="Document root (created via mkdir when missing)", xalign=0), False, False, 0)
        box.pack_start(self.root_entry, False, False, 0)

        self.port_spin = Gtk.SpinButton.new_with_range(1024, 65535, 1)
        self.port_spin.set_value(config.find_free_port())
        box.pack_start(Gtk.Label(label="Port", xalign=0), False, False, 0)
        box.pack_start(self.port_spin, False, False, 0)

        self.open_check = Gtk.CheckButton(label="Open localhost:<port> in the browser after creation (fresh templates)")
        box.pack_start(self.open_check, False, False, 0)

        box.show_all()

    def values(self):
        return {
            "name": self.name_entry.get_text().strip(),
            "root": self.root_entry.get_text().strip(),
            "port": int(self.port_spin.get_value()),
            "open": self.open_check.get_active(),
        }


class Window(Gtk.Window):
    def __init__(self):
        super().__init__(title="%s %s" % (config.APP_NAME, config.APP_VERSION))
        self.set_default_size(940, 560)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.add(outer)

        header = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        header.set_border_width(14)
        title = Gtk.Label(xalign=0)
        title.set_markup("<span size='x-large' weight='bold'>%s</span>" % config.APP_NAME)
        subtitle = Gtk.Label(xalign=0, label=config.APP_TAGLINE)
        header.pack_start(title, False, False, 0)
        header.pack_start(subtitle, False, False, 0)
        outer.pack_start(header, False, False, 0)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar.set_border_width(10)
        for label, callback in (
            ("New server", self.on_new),
            ("Start", self.on_start),
            ("Stop", self.on_stop),
            ("Restart", self.on_restart),
            ("Start all", self.on_start_all),
            ("Stop all", self.on_stop_all),
            ("Refresh", lambda *_: self.refresh()),
            ("Discover", self.on_discover),
        ):
            button = Gtk.Button(label=label)
            button.connect("clicked", callback)
            toolbar.pack_start(button, False, False, 0)
        outer.pack_start(toolbar, False, False, 0)

        self.store = Gtk.ListStore(str, str, str, str)
        self.tree = Gtk.TreeView(model=self.store)
        for index, title_text in enumerate(("Name", "Port", "State", "Document root")):
            renderer = Gtk.CellRendererText()
            column = Gtk.TreeViewColumn(title_text, renderer, text=index)
            column.set_resizable(True)
            column.set_min_width(120 if index < 3 else 260)
            self.tree.append_column(column)
        scroller = Gtk.ScrolledWindow()
        scroller.set_hexpand(True)
        scroller.set_vexpand(True)
        scroller.add(self.tree)
        outer.pack_start(scroller, True, True, 0)

        self.status_label = Gtk.Label(xalign=0)
        self.status_label.set_margin_start(8)
        self.status_label.set_margin_top(4)
        self.status_label.set_margin_bottom(4)
        outer.pack_start(self.status_label, False, False, 0)

        footer = Gtk.Label(xalign=0.5, label=config.BRANDING)
        footer.set_margin_top(3)
        footer.set_margin_bottom(6)
        outer.pack_start(footer, False, False, 0)

        self.refresh()

    def set_status(self, text):
        self.status_label.set_text(text)

    def selected_server(self):
        model, tree_iter = self.tree.get_selection().get_selected()
        if tree_iter is None:
            return None
        name = model[tree_iter][0]
        for entry in config.load_servers():
            if entry.get("name") == name:
                return servers.normalize(entry)
        return None

    def _save_state(self, name, state):
        registry = config.load_servers()
        for entry in registry:
            if entry.get("name") == name:
                entry["state"] = state
        config.save_servers(registry)

    def refresh(self, *_args):
        self.store.clear()
        registry = config.load_servers()
        for entry in registry:
            server = servers.normalize(entry)
            self.store.append([
                server["name"], str(server["port"]),
                servers.status(server), server["root"],
            ])
        self.set_status("%d managed server(s) - states survive reboots." % len(registry))

    def on_new(self, _button):
        dialog = CreateDialog(self)
        response = dialog.run()
        values = dialog.values()
        dialog.destroy()
        if response != Gtk.ResponseType.OK:
            return
        if not values["name"] or not values["root"]:
            self.set_status("Name and document root are required.")
            return
        import os
        import uuid
        server = {
            "id": uuid.uuid4().hex[:8],
            "name": values["name"],
            "port": values["port"],
            "root": os.path.abspath(os.path.expanduser(values["root"])),
            "state": "on",
            "created": "",
            "template": True,
        }
        ok, message = roots.create_root(server)
        self.set_status(message)
        if not ok:
            return
        registry = config.load_servers()
        registry.append(server)
        config.save_servers(registry)
        ok, message = servers.start(server)
        self.set_status(message)
        if values["open"] and ok:
            ok_open, message = roots.open_in_browser(server)
            self.set_status(message)
        self.refresh()

    def on_start(self, _button):
        server = self.selected_server()
        if not server:
            self.set_status("Select a server first.")
            return
        ok, message = servers.start(server)
        self.set_status(message)
        if ok:
            self._save_state(server["name"], "on")
        self.refresh()

    def on_stop(self, _button):
        server = self.selected_server()
        if not server:
            self.set_status("Select a server first.")
            return
        ok, message = servers.stop(server)
        self.set_status(message)
        if ok:
            self._save_state(server["name"], "off")
        self.refresh()

    def on_restart(self, _button):
        server = self.selected_server()
        if not server:
            self.set_status("Select a server first.")
            return
        ok, message = servers.restart(server)
        self.set_status(message)
        if ok:
            self._save_state(server["name"], "on")
        self.refresh()

    def on_start_all(self, _button):
        ok_count = 0
        for entry in config.load_servers():
            server = servers.normalize(entry)
            ok, message = servers.start(server)
            if ok:
                self._save_state(server["name"], "on")
                ok_count += 1
        self.set_status("%d of %d server(s) started." % (
            ok_count, len(config.load_servers())))
        self.refresh()

    def on_stop_all(self, _button):
        for entry in config.load_servers():
            server = servers.normalize(entry)
            servers.stop(server)
            self._save_state(server["name"], "off")
        self.set_status("All servers stopped.")
        self.refresh()

    def on_discover(self, _button):
        found = discover.find_family_projects()
        unit = discover.apache_unit()
        lines = ["Family web projects found: %d" % len(found)]
        for path in found:
            lines.append("  " + path)
        if unit:
            running = discover.apache_running()
            lines.append("Apache2: unit '%s' (running: %s)" % (unit, running))

            answer = Gtk.MessageDialog(
                transient_for=self, modal=True,
                message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.NONE,
                text="Apache2 is installed - grant rights on /var/www/html now?",
            ).run()
            # (message dialog with explicit buttons comes below)
        # Apache controls as a small question dialog
        if unit:
            dialog = Gtk.MessageDialog(
                transient_for=self, modal=True,
                message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.NONE,
                text="Apache2 control",
            )
            dialog.format_secondary_text(
                "Unit '%s' is %s.\n\nRestart / stop / start Apache2 from here?"
                % (unit, "running" if discover.apache_running() else "stopped")
            )
            dialog.add_button("Close", Gtk.ResponseType.CANCEL)
            dialog.add_button("Restart", 1)
            dialog.add_button("Stop", 2)
            dialog.add_button("Start", 3)
            response = dialog.run()
            dialog.destroy()
            if response == 1:
                ok, message = discover.apache_control("restart")
                self.set_status(message)
                if ok:
                    rights_ok, rights_message = discover.apache_grant_rights()
                    self.set_status(rights_message)
            elif response == 2:
                ok, message = discover.apache_control("stop")
                self.set_status(message)
            elif response == 3:
                ok, message = discover.apache_control("start")
                self.set_status(message)
                if ok:
                    rights_ok, rights_message = discover.apache_grant_rights()
                    self.set_status(rights_message)
        self.set_status("  ".join(lines[:1]) if lines else "")


def main():
    try:
        win = Window()
        win.connect("destroy", Gtk.main_quit)
        win.show_all()
        Gtk.main()
    except Exception as exc:  # noqa: BLE001 - Gtk aborts on display errors
        # Started without a desktop session the window cannot open; the
        # message names the way out instead of a bare traceback.
        print("The GTK window could not be opened: %s" % exc)
        print("Start the Webserver Creator from the application menu or from")
        print("a graphical terminal session.")
        return 1
    return 0
