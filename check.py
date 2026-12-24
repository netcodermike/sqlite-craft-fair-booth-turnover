from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
schema = json.loads((root / "check.json").read_text(encoding="utf-8"))

def command():
    tools = {"{python}": sys.executable, "{bash}": "bash"}
    if os.name == "nt" and "{bash}" in schema["command"]:
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Git Bash is required on Windows.")
        tools["{bash}"] = str(Path(git).resolve().parents[1] / "bin/bash.exe")
    return [tools.get(element, element) for element in schema["command"]]

def run(fixture):
    return subprocess.run([*command(), fixture], cwd=root, capture_output=True,
                          text=True, encoding="utf-8", timeout=45)

if __name__ == "__main__":
    sample = run(schema["sample"])
    assert sample.returncode == 0, sample.stderr
    data = json.loads(sample.stdout)
    assert data["movementCount"] == 6
    assert [[x[k] for k in ("vendor", "item", "closing", "sold", "restocked", "reachedZero", "deficitRows")]
            for x in data["items"]] == schema["expected"]
    invalid = run(schema["invalid"])
    assert invalid.returncode == 2 and invalid.stderr, invalid.stdout
    print("Sample and invalid input checks passed.")

root = Path(__file__).resolve().parent
with TemporaryDirectory() as directory:
    path = Path(directory) / "case.json"
    data = json.loads((root / "sample.json").read_text(encoding="utf-8"))
    data.update({})
    path.write_text(json.dumps(data), encoding="utf-8")
    args = ['python', 'app.py'] + [str(path)]
    actual = json.loads(subprocess.check_output(args, cwd=root, timeout=30))
    assert actual["restockList"] == [['Blue', 'soap'], ['Ridge', 'ornament']], actual
    path.write_text("{" + json.dumps(next(iter(data))) + ":-1," + json.dumps(data)[1:], encoding="utf-8")
    duplicate = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert duplicate.returncode == 2 and b"Duplicate field" in duplicate.stderr, duplicate

    invalid_offset = json.loads((root / "sample.json").read_text(encoding="utf-8"))
    invalid_offset["movements"][0]["at"] = "2026-12-02T00:00+00:60"
    path.write_text(json.dumps(invalid_offset), encoding="utf-8")
    invalid_time = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert invalid_time.returncode == 2 and not invalid_time.stdout and invalid_time.stderr
    data.update({'stock': None})
    path.write_text(json.dumps(data), encoding="utf-8")
    bad = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert bad.returncode == 2 and bad.stderr and not bad.stdout, bad
print("restockList and input validation passed.")
