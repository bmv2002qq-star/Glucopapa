"""Apply the Q17 QA-10 candidate only to the exact reconstructed QA baseline source."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def snapshot(root):
    return {file.relative_to(root).as_posix(): sha256(file.read_bytes()).hexdigest()
            for file in root.rglob("*") if file.is_file()}


def main():
    source, patch, manifest, result = map(Path, sys.argv[1:])
    transfer = json.loads(manifest.read_text())
    assert sha256(patch.read_bytes()).hexdigest() == transfer["patchSha256"]
    before = snapshot(source)
    entries = {row["path"]: row for row in transfer["files"]}
    assert entries and len(entries) == len(transfer["files"])
    for rel, row in entries.items():
        path = Path(rel)
        assert path.parts[:3] in (("app", "src", "main"), ("app", "src", "androidTest"))
        allowed = path.parts[3] == "java" and path.suffix == ".kt"
        allowed |= path.as_posix() in {f"app/src/main/assets/db/schema_v{v}.sql" for v in (18, 19)}
        assert allowed and ".." not in path.parts
        assert before.get(rel) == row["beforeSha256"], rel
    subprocess.run(["patch", "-p1", "--batch", "--fuzz=0", "-i", str(patch.resolve())],
                   cwd=source, check=True)
    after = snapshot(source)
    assert {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)} == entries.keys()
    for path, row in entries.items():
        assert after.get(path) == row["afterSha256"], path
    result.parent.mkdir(parents=True, exist_ok=True)
    result.write_text(json.dumps(transfer, indent=2) + "\n")


if __name__ == "__main__":
    main()
