#!/usr/bin/env python3
"""Restore selected DVC objects or backup files from a verified GitHub release."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
import tempfile

sys_path_dir = os.path.dirname(os.path.abspath(__file__))
import sys
if sys_path_dir not in sys.path:
    sys.path.insert(0, sys_path_dir)
from release_fetch import fetch  # noqa: E402


REPOSITORY = "odixe06/experiment"
RELEASE = "dvc-backup-20261129"


def digest(path, algorithm):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def object_path(md5):
    if not re.fullmatch(r"[0-9a-f]{32}(\.dir)?", md5):
        raise ValueError(f"Invalid DVC MD5: {md5}")
    return f"dvc-storage/files/md5/{md5[:2]}/{md5[2:]}"


@contextmanager
def asset_reader(path):
    if path.suffix != ".zst":
        with path.open("rb") as stream:
            yield stream
        return
    with subprocess.Popen(["zstd", "-qdc", str(path)], stdout=subprocess.PIPE) as zstd:
        try:
            yield zstd.stdout
        finally:
            zstd.stdout.close()
        if zstd.wait():
            raise ValueError(f"zstd decompression failed: {path.name}")


class ReleaseBackup:
    def __init__(self, repo, tag, output, workers):
        self.release = ["gh", "release", "download", tag, "--repo", repo]
        self.repo = repo
        listing = subprocess.run(["gh", "api", "--paginate", f"repos/{repo}/releases/tags/{tag}", "-q", ".assets[]|[.name,.id,.size]|@tsv"],
                                 capture_output=True, text=True, check=True).stdout.split("\n")
        self.assets = {r.split("\t")[0]: (r.split("\t")[1], int(r.split("\t")[2])) for r in listing if r}
        self.output = output
        self.workers = workers
        self.output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output) as temporary:
            manifest = self.download("backup-manifest.json", Path(temporary))
            data = json.loads(manifest.read_text())
        if data["format_version"] != 1:
            raise ValueError("Unsupported backup manifest format")
        self.jobs = data["jobs"]
        self.redactions = {row["original"]: row["replacement"] for row in data.get("redactions", [])}
        self.by_path = {
            row["path"]: (index, row)
            for index, job in enumerate(self.jobs)
            for row in job["entries"]
        }

    def download(self, name, directory):
        if Path(name).name != name:
            raise ValueError(f"Invalid asset name: {name}")
        if name in self.assets:   # parallel range download (owner 06/12: multi-threaded transfers)
            asset_id, size = self.assets[name]
            return fetch(self.repo, asset_id, directory / name, parts=16, size=size)
        subprocess.run([*self.release, "--pattern", name, "--dir", str(directory)], check=True)
        return directory / name

    def destination(self, name):
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Invalid backup path: {name}")
        return self.output / relative

    def restore_workspace(self, outputs, requested, workspace):
        files = {}
        for out in outputs:
            name = object_path(out["md5"])
            if name.endswith(".dir"):
                self.restore([name])
                listing = json.loads(self.destination(name).read_text())
                by_entry = {row["relpath"]: row["md5"] for row in listing}
                for relative in requested or by_entry:
                    safe = PurePosixPath(relative)
                    if safe.is_absolute() or ".." in safe.parts:
                        raise ValueError(f"Invalid DVC directory entry: {relative}")
                    files[str(PurePosixPath(out["path"]) / safe)] = object_path(by_entry[relative])
            else:
                files[out["path"]] = name
        paths = {relative: self.redactions.get(name, name) for relative, name in files.items()}
        self.restore(paths.values())
        for relative, name in paths.items():
            path = PurePosixPath(relative)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Invalid output path: {relative}")
            destination = workspace / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                if self.matches(destination, self.by_path[name][1]):
                    continue
                raise FileExistsError(f"Existing file differs: {destination}")
            os.link(self.destination(name), destination)

    @staticmethod
    def matches(path, row):
        return (
            path.is_file() and path.stat().st_size == row["size"]
            and (not row.get("md5") or digest(path, "md5") == row["md5"])
            and (not row.get("sha256") or digest(path, "sha256") == row["sha256"])
        )

    def restore(self, names):
        selected = defaultdict(list)
        for name in sorted(set(names)):
            if name not in self.by_path:
                if name in self.redactions:
                    raise ValueError(f"{name} has a redacted replacement. Restore with --materialize.")
                raise ValueError(f"Backup manifest has no entry for {name}")
            index, row = self.by_path[name]
            has_digest = row.get("md5") or row.get("sha256")
            if not has_digest or not self.matches(self.destination(name), row):
                selected[index].append(row)
        with ThreadPoolExecutor(max_workers=self.workers) as workers:
            futures = [workers.submit(self.restore_job, self.jobs[index], rows)
                       for index, rows in selected.items()]
            for future in futures:
                future.result()

    def restore_job(self, job, rows):
        with tempfile.TemporaryDirectory(dir=self.output) as temporary:
            directory = Path(temporary)
            parts = []
            for asset in job["assets"]:
                path = self.download(asset["name"], directory)
                if (path.stat().st_size != asset["size"]
                        or f"sha256:{digest(path, 'sha256')}" != asset["digest"]):
                    raise ValueError(f"Asset failed SHA-256 verification: {path.name}")
                parts.append(path)
            if len(parts) == 1 and parts[0].name.endswith((".tar", ".tar.zst")):
                wanted = {row["path"]: row for row in rows}
                with asset_reader(parts[0]) as stream, tarfile.open(fileobj=stream, mode="r|") as archive:
                    for member in archive:
                        row = wanted.pop(member.name, None)
                        if row is None:
                            continue
                        if not member.isfile() or member.size != row["size"]:
                            raise ValueError(f"Invalid tar member: {member.name}")
                        with archive.extractfile(member) as source:
                            self.write(row, [source])
                    while stream.read(4 * 2**20):
                        pass
                if wanted:
                    raise ValueError(f"Missing tar members: {', '.join(wanted)}")
            else:
                if len(rows) != 1:
                    raise ValueError("Split assets must represent one backup file")
                self.write_split(rows[0], parts)

    def write(self, row, streams):
        target = self.destination(row["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as directory:
            stage = Path(directory) / target.name
            with stage.open("wb") as output:
                for source in streams:
                    shutil.copyfileobj(source, output, length=4 * 2**20)
            if not self.matches(stage, row):
                raise ValueError(f"Restored object failed verification: {row['path']}")
            stage.replace(target)

    def write_split(self, row, parts):
        def streams():
            for part in parts:
                with asset_reader(part) as stream:
                    yield stream

        self.write(row, streams())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pointer", type=Path, help="DVC pointer from the source checkout")
    source.add_argument("--path", action="append", help="backup manifest path, repeatable")
    parser.add_argument("--entry", action="append", help="relative file path within a DVC directory")
    parser.add_argument("--materialize", action="store_true",
                        help="restore the DVC output tree with redacted notebooks in place")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--repo", default=REPOSITORY)
    parser.add_argument("--tag", default=RELEASE)
    args = parser.parse_args()
    if args.entry and args.pointer is None:
        parser.error("--entry requires --pointer")
    if args.materialize and args.pointer is None:
        parser.error("--materialize requires --pointer")
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.path:
        ReleaseBackup(args.repo, args.tag, args.output, args.workers).restore(args.path)
        return

    import yaml  # Included in the project's DVC environment.

    outputs = yaml.safe_load(args.pointer.read_text())["outs"]
    names = [object_path(out["md5"]) for out in outputs]
    directories = [name for name in names if name.endswith(".dir")]
    if args.entry and len(directories) != 1:
        parser.error("--entry requires a pointer to one DVC directory")
    if args.materialize:
        args.output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output) as stage:
            ReleaseBackup(args.repo, args.tag, Path(stage), args.workers).restore_workspace(
                outputs, args.entry, args.output,
            )
        return
    backup = ReleaseBackup(args.repo, args.tag, args.output, args.workers)
    backup.restore(names)
    for name in directories:
        listing = json.loads(backup.destination(name).read_text())
        by_entry = {row["relpath"]: object_path(row["md5"]) for row in listing}
        backup.restore([by_entry[entry] for entry in args.entry] if args.entry else by_entry.values())


if __name__ == "__main__":
    main()
