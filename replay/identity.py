"""Verify the installed pandas wheel and fingerprint the other installed distributions."""
import base64
import csv
import hashlib
from importlib import metadata
import io
import json
from pathlib import Path
import platform
import sys
import zipfile

import pandas


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    wheel = Path(sys.argv[1])
    target = metadata.distribution("pandas")
    assert Path(pandas.__file__).resolve() == target.locate_file("pandas/__init__.py").resolve()
    checked = 0
    with zipfile.ZipFile(wheel) as archive:
        record, = (entry for entry in archive.namelist() if entry.endswith(".dist-info/RECORD"))
        for name, digest, _ in csv.reader(io.StringIO(archive.read(record).decode())):
            if not name.startswith("pandas/") or not digest:
                continue
            expected = base64.urlsafe_b64decode(digest.split("=", 1)[1] + "==").hex()
            assert sha(target.locate_file(name)) == expected, name
            checked += 1
    assert checked > 100
    dependencies = {}
    content = hashlib.sha256()
    for dist in sorted(metadata.distributions(), key=lambda d: d.metadata["Name"].lower()):
        name = dist.metadata["Name"].lower()
        if name == "pandas":
            continue
        dependencies[name] = dist.version
        for entry in sorted(dist.files or []):
            if "__pycache__" in entry.parts or entry.suffix == ".pyc" or entry.name in {"RECORD", "direct_url.json"}:
                continue
            path = dist.locate_file(entry)
            if path.is_file():
                content.update(json.dumps([name, dist.version, str(entry), sha(path)]).encode())
    print(json.dumps(dict(python=platform.python_version(), machine=platform.machine(),
                          pandas=pandas.__version__, pandas_git=pandas.__git_version__,
                          pandas_module=pandas.__file__, wheel_sha256=sha(wheel), verified_files=checked,
                          dependencies=dependencies, dependency_sha256=content.hexdigest()), sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
