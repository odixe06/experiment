"""Download one GitHub release asset with parallel HTTP range requests (owner 06/12: every pull/push multi-threaded).

    python scripts/release_fetch.py REPO ASSET_ID DEST [--parts 16]
    from release_fetch import fetch; fetch(repo, asset_id, dest, parts=16)

The asset API redirects to a signed storage URL; curl drops the Authorization header on that cross-host redirect.
The token goes to curl through a 0600 header file, never argv. Each range is retried; the size is checked at the end.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CHUNK_MIN = 32 << 20


def _token():
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def fetch(repo, asset_id, dest, parts=16, size=None, retries=5):
    dest = Path(dest)
    if size is None:
        size = json.loads(subprocess.run(["gh", "api", f"repos/{repo}/releases/assets/{asset_id}"],
                                         capture_output=True, text=True, check=True).stdout)["size"]
    fd, header = tempfile.mkstemp(prefix="gh-hdr-")
    try:
        os.write(fd, f"Authorization: Bearer {_token()}\nAccept: application/octet-stream\n".encode())
        os.close(fd)
        url = f"https://api.github.com/repos/{repo}/releases/assets/{asset_id}"
        n = max(1, min(parts, size // CHUNK_MIN or 1))
        bounds = [(i * size // n, (i + 1) * size // n - 1) for i in range(n)]
        with open(dest, "wb") as f:
            f.truncate(size)

        def get(b):
            lo, hi = b
            for _ in range(retries):   # stream the range to its offset; RAM stays at one 8 MiB block per thread
                got = 0
                with open(dest, "r+b") as f, subprocess.Popen(
                        ["curl", "-sSfL", "-H", f"@{header}", "-r", f"{lo}-{hi}", url],
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as c:
                    f.seek(lo)
                    while block := c.stdout.read(8 << 20):
                        f.write(block)
                        got += len(block)
                if c.returncode == 0 and got == hi - lo + 1:
                    return
            raise RuntimeError(f"range {lo}-{hi} of asset {asset_id} failed")

        with ThreadPoolExecutor(n) as ex:
            list(ex.map(get, bounds))
    finally:
        os.unlink(header)
    if dest.stat().st_size != size:
        raise RuntimeError(f"size mismatch {dest}")
    return dest


if __name__ == "__main__":
    a = sys.argv[1:]
    parts = int(a[a.index("--parts") + 1]) if "--parts" in a else 16
    print(fetch(a[0], a[1], a[2], parts=parts))
