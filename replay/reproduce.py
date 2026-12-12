"""Replay the published pandas versions, exact Git revisions and skfolio control using Docker."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import urllib.request

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path, help="new directory for source, wheels and pytest logs")
args = parser.parse_args()
work = args.output.resolve()
work.mkdir(parents=True, exist_ok=False)
consumer = Path(__file__).resolve().parents[1]
upstream = json.loads((consumer / "replay/upstream.json").read_text())
platform = ["--platform", "linux/amd64"]
image = "skfolio-pandas-replay:cp313"
subprocess.run(["docker", "build", *platform, "-t", image, "-f", consumer / "replay/Dockerfile", consumer], check=True)
docker = ["docker", "run", "--rm", *platform]
wheels = work / "wheels"
wheels.mkdir()
for version in ("3.0.6", "3.1.0"):
    subprocess.run([*docker, "-v", f"{wheels}:/out", image, "python", "-m", "pip", "download",
                    "--no-deps", "--only-binary=:all:", "-d", "/out", f"pandas=={version}"], check=True)
    wheel, = wheels.glob(f"pandas-{version}-*.whl")
    with urllib.request.urlopen(f"https://pypi.org/pypi/pandas/{version}/json") as response:
        release = json.load(response)
    published, = (f for f in release["urls"] if f["filename"] == wheel.name)
    assert hashlib.sha256(wheel.read_bytes()).hexdigest() == published["digests"]["sha256"]
for key in ("pandas_parent", "pandas_merged"):
    ref = upstream[key]["commit"]
    tar = work / (ref + ".tar.gz")
    urllib.request.urlretrieve(f"https://codeload.github.com/pandas-dev/pandas/tar.gz/{ref}", tar)
    assert hashlib.sha256(tar.read_bytes()).hexdigest() == upstream[key]["archive_sha256"]
    with tarfile.open(tar) as archive:
        archive.extractall(work, filter="data")
    src = work / ("pandas-" + ref)
    (src / "_version_meson.py").write_text(f'__version__ = "3.1.0.dev0+g{ref[:7]}"\n__git_version__ = "{ref}"\n')
    subprocess.run([*docker, "--network", "none", "-v", f"{src}:/src", "-v", f"{wheels}:/out", "-w", "/src",
                    "-e", "PIP_NO_INDEX=1", "-e", "PIP_FIND_LINKS=/opt/commitkin/wheels", image, "sh", "-ec",
                    "python /opt/replay/build-setup.py && python -m pip wheel --no-deps -w /out ."], check=True)
cases = [("published-base", "3.0.6", False), ("published-candidate", "3.1.0", True),
         ("parent", "3.1.0.dev0+g1b89229", False), ("candidate", "3.1.0.dev0+gb108e25", True),
         ("candidate-retry", "3.1.0.dev0+gb108e25", True), ("control", "3.1.0.dev0+gb108e25", False)]
fingerprints = set()
for label, version, failure in cases:
    wheel, = wheels.glob(f"pandas-{version}-*.whl")
    command = [*docker, "--network", "none", "-v", f"{consumer}:/consumer:ro",
               "-v", f"{wheel}:/inputs/change.whl:ro", image, "python", "/consumer/replay/control.py"]
    if label != "control":
        command.append("--original")
    log = work / (label + ".txt")
    with log.open("w") as file:
        run = subprocess.run(command, stdout=file, stderr=subprocess.STDOUT)
    output = log.read_text()
    identity, = (json.loads(line) for line in output.splitlines() if line.startswith('{"dependencies":'))
    assert identity["wheel_sha256"] == hashlib.sha256(wheel.read_bytes()).hexdigest()
    fingerprints.add(identity["dependency_sha256"])
    if failure:
        assert run.returncode != 0 and "ValueError: sort array is read-only" in output, log
    else:
        assert run.returncode == 0 and "1 passed" in output, log
    print(f"{label}: {'read-only sort failure' if failure else 'pass'} ({log})", flush=True)
assert len(fingerprints) == 1, fingerprints
