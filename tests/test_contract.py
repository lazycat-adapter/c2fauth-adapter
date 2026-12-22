import pathlib
import unittest

import yaml
from PIL import Image


ROOT = pathlib.Path(__file__).resolve().parents[1]


class C2FAuthContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = yaml.safe_load((ROOT / "lzc-manifest.yml").read_text())
        cls.package = yaml.safe_load((ROOT / "package.yml").read_text())
        cls.action = yaml.safe_load((ROOT / "lazycat-action.yml").read_text())

    def test_package_identity_and_upstream_release(self):
        self.assertEqual(self.package["package"], "cloud.lazycat.app.c2fauth")
        self.assertGreaterEqual(tuple(map(int, self.package["version"].split("."))), (9, 0, 3))
        self.assertEqual(self.action["source"]["select"]["strategy"], "semver-tag")
        self.assertRegex("v9.0.3", self.action["source"]["select"]["tag_regex"])
        self.assertEqual(self.action["images"][0]["source"], "docker.io/2fauth/2fauth:{source_version}")

    def test_preserves_data_and_uses_install_secret(self):
        service = self.manifest["services"]["2fauth"]
        self.assertIn("/lzcapp/var/data:/2fauth", service["binds"])
        env = "\n".join(service["environment"])
        self.assertIn("APP_KEY={{ .U.app_key }}", env)
        self.assertIn("APP_URL=https://{{ .S.AppDomain }}", env)

    def test_fixes_data_directory_ownership_before_non_root_start(self):
        service = self.manifest["services"]["2fauth"]
        self.assertEqual(service["user"], "1000:1000")
        self.assertIn("chown -R 1000:1000 /2fauth", service.get("setup_script", ""))
        build_config = yaml.safe_load((ROOT / "lzc-build.yml").read_text())
        self.assertEqual(build_config["deploy_params"], "./lzc-deploy-params.yml")

    def test_file_picker_bridge_is_complete(self):
        injects = self.manifest["application"]["injects"]
        bridge = next(item for item in injects if item["id"] == "lazycat-file-bridge")
        chooser = next(item for item in injects if item["id"] == "open-save-chooser")
        self.assertEqual(bridge.get("on", bridge.get(True)), "request")
        self.assertEqual(bridge["when"], ["/__lazycat_file_bridge/*"])
        self.assertIn("ctx.proxy.to", bridge["do"][0]["src"])
        self.assertEqual(chooser.get("on", chooser.get(True)), "browser")
        self.assertEqual(chooser["do"][0]["src"], "file:///lzcapp/pkg/content/lazycat-injects/lzc-file-chooser-inject.js")

    def test_icon_is_square_and_store_ready(self):
        icon_path = ROOT / "icon.png"
        with Image.open(icon_path) as image:
            self.assertEqual(image.size, (512, 512))
        self.assertLess(icon_path.stat().st_size, 200 * 1024)


if __name__ == "__main__":
    unittest.main()
