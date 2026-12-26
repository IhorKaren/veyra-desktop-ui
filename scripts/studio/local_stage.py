"""Index an isolated NVIDIA build for local use only. Never attest a publisher audit."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil


def index(stage, version):
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("expected major.minor.patch")
    if not (stage / "veyra_qml_ui.exe").is_file() or not (stage / "qml/Veyra/StudioWorkspace.qml").is_file():
        raise ValueError("not a Studio application stage")
    rows = []
    for p in sorted(stage.rglob("*")):
        name = p.relative_to(stage).as_posix()
        if p.is_symlink() or p.is_junction() or p.resolve() != stage.resolve() / name:
            raise ValueError(f"unexpected link: {name}")
        if p.is_dir():
            continue
        if (name.lower().startswith(("runtime_local/", "logs/", "runtime/experimental/",
                                     "runtime/nvidia-vfg/", "runtime/config/"))
                or p.suffix.lower() in {".pem", ".key", ".pfx", ".dpapi"}):
            raise ValueError(f"private data in stage: {name}")
        with p.open("rb") as stream:
            rows.append(dict(path=name, size=p.stat().st_size, sha256=hashlib.file_digest(stream, "sha256").hexdigest()))
    with (stage / "package-manifest.json").open("x", encoding="utf8") as out:
        json.dump(dict(version=version, gpuPackage="NVIDIA", localOnly=True, releaseReady=False, files=rows), out)


def install(stage, build, version, dest):
    trust = json.loads((build / "portable-update-trust.json").read_bytes())
    if trust["testBuild"] is not False or not re.fullmatch("[0-9a-f]{64}", trust["publicKey"]):
        raise ValueError("a managed installation needs a release key and no loopback port")
    if not (stage / "veyra_qml_ui.exe").read_bytes() == (build / "veyra_qml_ui.exe").read_bytes():
        raise ValueError("build does not match stage")
    dest.mkdir(exist_ok=False)
    shutil.copytree(stage, dest / "app")
    shutil.copy2(build / "veyra_update_worker.exe", dest / "app")
    shutil.copy2(build / "veyra_portable_launcher.exe", dest / "Veyra.exe")
    shutil.copy2(build / "portable-update-trust.json", dest)
    (dest / "current-version.txt").write_bytes(f"{version}\n\n".encode("ascii"))
    (dest / "portable-package.txt").write_bytes(b"VEYRA_PORTABLE_V1\nNVIDIA\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--build", type=Path)
    parser.add_argument("--install", type=Path)
    args = parser.parse_args()
    if bool(args.build) != bool(args.install):
        parser.error("--install requires --build and vice versa")
    index(args.stage, args.version)
    if args.install:
        install(args.stage, args.build, args.version, args.install)
