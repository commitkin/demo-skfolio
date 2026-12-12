"""Install the exact candidate and run the original test with skfolio's one-line fix."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--original", action="store_true", help="run the unmodified historical test")
args = parser.parse_args()

node = "tests/test_portfolio/test_portfolio.py::test_portfolio_methods"
env = Path("/tmp/commitkin-venv")
wheel = Path("/inputs/change.whl")
root = Path(tempfile.mkdtemp()) / "consumer"
shutil.copytree("/consumer", root, ignore=shutil.ignore_patterns(".git"))
os.chdir(root)
if not args.original:
    test = Path(node.split("::")[0])
    original = test.read_text()
    old = "names_2 = portfolio.composition.index.to_numpy()"
    new = "names_2 = portfolio.composition.index.to_numpy(copy=True)"
    assert original.count(old) == 1
    test.write_text(original.replace(old, new))
    print(f"Control patch: {old} -> {new}", flush=True)
subprocess.run(["python", "-m", "venv", env], check=True)
python = env / "bin/python"
os.environ.update(PIP_NO_INDEX="1", PIP_FIND_LINKS="/opt/commitkin/wheels")
pip = [python, "-m", "pip", "install"]
subprocess.run([*pip, "--require-hashes", "-r", "requirements.txt"], check=True)
subprocess.run([*pip, "--no-deps", "."], check=True)
with zipfile.ZipFile(wheel) as archive:
    metadata_file, = [n for n in archive.namelist() if n.endswith(".dist-info/WHEEL")]
    name = metadata_file.split(".dist-info")[0]
    tags = [line[5:].split("-") for line in archive.read(metadata_file).decode().splitlines() if line.startswith("Tag: ")]
    tag = "-".join(".".join(dict.fromkeys(t[i] for t in tags)) for i in range(3))
target = root.parent / (name + "-" + tag + ".whl")
target.symlink_to(wheel)
subprocess.run([*pip, "--no-deps", "--force-reinstall", target], check=True)
subprocess.run([python, "replay/identity.py", wheel], check=True)
subprocess.run([python, "-m", "pytest", "-o", "addopts=", "--tb=short", "--disable-warnings", "-q", node], check=True)
