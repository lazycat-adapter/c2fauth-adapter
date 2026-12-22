from pathlib import Path

import yaml


root = Path(__file__).resolve().parents[1]
manifest = yaml.safe_load((root / "lzc-manifest.yml").read_text())
package = yaml.safe_load((root / "package.yml").read_text())
assert package["package"] == "cloud.lazycat.app.c2fauth"
service = manifest["services"]["2fauth"]
assert service["binds"] == ["/lzcapp/var/data:/2fauth"]
assert service["user"] == "1000:1000"
assert "chown -R 1000:1000 /2fauth" in service.get("setup_script", "")
print("2FAuth adapter contract passed")
