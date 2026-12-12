"""Provide pandas' offline Meson wraps and bound compiler memory on the runner."""
from pathlib import Path
import shutil

shutil.copytree("/opt/replay/packagecache", "subprojects/packagecache", dirs_exist_ok=True)
manifest = Path("pyproject.toml")
text = manifest.read_text()
section = "[tool.meson-python.args]"
assert text.count(section) == 1
manifest.write_text(text.replace(section, section + "\ncompile = ['-j2']\nsetup = ['-Doptimization=0']"))
