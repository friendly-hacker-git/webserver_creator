# Made with Open Code (AI) for the world
"""Unit tests for the Webserver Creator core."""

import os
import tempfile
import unittest

ROOT = tempfile.mkdtemp(prefix="webservercreator-test-")
os.environ["WEBSERVERCREATOR_ETC"] = os.path.join(ROOT, "etc")
os.environ["WEBSERVERCREATOR_VAR"] = os.path.join(ROOT, "var")
os.environ["WEBSERVERCREATOR_RUN"] = os.path.join(ROOT, "run")
os.environ["WEBSERVERCREATOR_DRY_RUN"] = "1"

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from webservercreator import config, roots, servers  # noqa: E402


class RegistryTests(unittest.TestCase):
    def test_roundtrip(self):
        config.save_servers([{"id": "abc", "name": "test", "port": 8100,
                               "root": "/tmp/x", "state": "on"}])
        loaded = config.load_servers()
        self.assertEqual(len(loaded), 1)
        self.assertEqual(servers.normalize(loaded[0])["port"], 8100)
        config.save_servers([])

    def test_normalize_defaults(self):
        server = servers.normalize({"name": "x"})
        self.assertEqual(server["state"], "off")
        self.assertFalse(server["template"])

    def test_free_port_is_free(self):
        port = config.find_free_port(20000)
        self.assertFalse(config.port_in_use(port))

    def test_root_creation_with_dry_run(self):
        # Template source: the project's own packaging/template copy.
        import webservercreator.config as cfg
        template = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(cfg.__file__))), "packaging", "template")
        old = os.environ.get("WEBSERVERCREATOR_TEMPLATE")
        os.environ["WEBSERVERCREATOR_TEMPLATE"] = template
        cfg.TEMPLATE_SOURCE = template
        server = {"id": "t1", "name": "t", "port": 8100,
                  "root": os.path.join(ROOT, "fresh"), "state": "on"}
        ok, message = roots.create_root(server)
        if old:
            os.environ["WEBSERVERCREATOR_TEMPLATE"] = old
        cfg.TEMPLATE_SOURCE = old or "/usr/share/webservercreator/template"
        self.assertTrue(ok)
        self.assertIn("template installed", message)

    def test_root_exists_not_empty(self):
        existing = os.path.join(ROOT, "keep")
        os.makedirs(existing, exist_ok=True)
        with open(os.path.join(existing, "index.html"), "w") as handle:
            handle.write("keep me")
        server = {"id": "t2", "name": "t2", "port": 8101,
                  "root": existing, "state": "on"}
        ok, message = roots.create_root(server)
        self.assertTrue(ok)
        self.assertIn("nothing copied", message)


if __name__ == "__main__":
    unittest.main()
