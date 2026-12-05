"""Download the pinned course inputs, run the lab, and verify its outputs."""

import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile, TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "tools/input_manifest.json").read_text(encoding="utf-8"))
COURSE_PATH = PurePosixPath("Практика_OpenCode/practice")


def input_paths():
    pending = []
    for folder, files in MANIFEST["files"].items():
        for index, (name, digest) in enumerate(sorted(files.items()), 1):
            path = ROOT / folder / name
            archived = ROOT / "data/original" / f"photo_{index:03}.jpg"
            if folder == "data" and archived.exists():
                if path.exists():
                    raise ValueError(f"Both the working and archived copies of {name} exist.")
                path = archived
            if path.exists():
                if sha256(path.read_bytes()).hexdigest() != digest:
                    raise ValueError(f"Existing input does not match the manifest: {path.relative_to(ROOT)}")
            else:
                pending.append((COURSE_PATH / folder / name, path, digest))
    return pending


def download_inputs():
    pending = input_paths()
    if not pending:
        print("Course inputs already match the GitVerse manifest.", flush=True)
        return

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    with TemporaryDirectory(prefix="opencode-practice-") as temporary:
        git = ["git", "-C", temporary, "-c", "credential.helper="]
        subprocess.run([*git, "init", "--quiet"], check=True, env=env)
        commit = MANIFEST["commit"]
        subprocess.run([*git, "fetch", "--quiet", "--no-tags", "--depth", "1",
                        MANIFEST["repository"] + ".git", commit], check=True, env=env)
        for remote, local, digest in pending:
            data = subprocess.check_output([*git, "cat-file", "blob", f"{commit}:{remote}"], env=env)
            if sha256(data).hexdigest() != digest:
                raise ValueError(f"Downloaded input does not match the SHA-256 manifest: {remote.name}")
            local.parent.mkdir(exist_ok=True, parents=True)
            with NamedTemporaryFile(dir=local.parent, delete=False) as handle:
                handle.write(data)
            Path(handle.name).replace(local)
    print(f"Downloaded and verified {len(pending)} course inputs.", flush=True)


if __name__ == "__main__":
    download_inputs()
    for name in ("run_lab.py", "verify_lab.py"):
        subprocess.run([sys.executable, str(ROOT / "tools" / name)], check=True)
