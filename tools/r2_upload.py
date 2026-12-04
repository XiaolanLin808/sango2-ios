"""Uploads files into the R2 bucket through the Cloudflare worker.

The workers cap a request body at 100 MB, so a bigger file has to go
through the multipart upload: the worker hands out signed part URLs and
the parts go straight to R2, so the file itself never travels through
the worker.

Usage:
    python tools/r2_upload.py <file> <key>
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

WORKER = "https://korridor-ipa-signer-api.xiaolanlin808.workers.dev/api"
PUBLIC_R2 = "https://pub-a389a0d7145848308400196fc87d192d.r2.dev"
# Cloudflare answers 1010 ("access denied by browser signature") to clients
# that do not look like a browser.
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
SINGLE_UPLOAD_LIMIT = 90 * 1000 * 1000


def worker_json(path: str, method: str = "POST", body=None):
    """Talks to the worker and returns the parsed answer."""
    request = urllib.request.Request(
        f"{WORKER}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "User-Agent": UA,
                 "Accept": "*/*"},
        method=method)
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode()[:300]
        raise SystemExit(f"worker {path} -> HTTP {error.code}: {detail}")
    return json.loads(raw) if raw else None


def upload_bytes(key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    """Uploads a small file in one request."""
    request = urllib.request.Request(
        f"{WORKER}/r2/upload?key={urllib.parse.quote(key)}",
        data=data,
        headers={"Content-Type": content_type, "User-Agent": UA, "Accept": "*/*"},
        method="POST")
    try:
        with urllib.request.urlopen(request, timeout=1800) as response:
            print(f"upload {key}:", response.status, response.read().decode()[:120])
    except urllib.error.HTTPError as error:
        body = error.read().decode()[:300]
        raise SystemExit(f"upload failed: {error.code} {body}")


def upload_file(path: str, key: str, content_type: str = "application/octet-stream",
                log=print) -> None:
    """Uploads a file, using the multipart upload when it is too big."""
    size = os.path.getsize(path)
    if size <= SINGLE_UPLOAD_LIMIT:
        with open(path, "rb") as handle:
            upload_bytes(key, handle.read(), content_type)
        return

    quoted = urllib.parse.quote(key)
    init = worker_json(f"/r2/multipart/init?key={quoted}&size={size}")
    upload_id = init["uploadId"]
    part_size = init["partSize"]
    part_count = max(1, -(-size // part_size))
    urls = {u["partNumber"]: u["url"] for u in init.get("urls", [])}
    log(f"multipart upload: {part_count} parts of {part_size / 1_000_000:.1f} MB")

    parts = []
    with open(path, "rb") as handle:
        for number in range(1, part_count + 1):
            if number not in urls:
                batch = worker_json(
                    f"/r2/multipart/presign?key={quoted}"
                    f"&uploadId={urllib.parse.quote(upload_id)}"
                    f"&from={number}&count=20")
                for entry in batch.get("urls", []):
                    urls[entry["partNumber"]] = entry["url"]
            url = urls.get(number)
            if url is None:
                raise SystemExit(f"no upload url for part {number}")
            data = handle.read(part_size)
            request = urllib.request.Request(url, data=data, method="PUT")
            with urllib.request.urlopen(request, timeout=1800) as response:
                etag = response.headers.get("ETag")
            if not etag:
                raise SystemExit(f"part {number} came back without an ETag")
            parts.append({"partNumber": number, "etag": etag})
            log(f"  part {number}/{part_count} ({len(data) / 1_000_000:.1f} MB)")

    worker_json(f"/r2/multipart/complete?key={quoted}"
                f"&uploadId={urllib.parse.quote(upload_id)}",
                body={"parts": parts})


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit("usage: r2_upload.py <file> <key>")
    upload_file(sys.argv[1], sys.argv[2])
    print(f"staged at {PUBLIC_R2}/{sys.argv[2]}")


if __name__ == "__main__":
    main()
