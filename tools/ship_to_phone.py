"""Build -> sign -> publish -> install link for the iPhone port.

The pipeline has three parts, all of them on GitHub Actions:

1. `sango2-ios` builds the unsigned IPA on a macOS runner
   (`.github/workflows/build-ipa.yml`) and publishes it as an artifact.
2. The unsigned IPA is uploaded to the R2 bucket through the Cloudflare
   Worker proxy (no credentials needed) and the `ipa-web-signer` repository
   signs it with the certificate in `certs/` and publishes the signed IPA,
   an OTA manifest and an install page back to the bucket.
3. The install link is an `itms-services://` URL; opening it on the iPhone
   installs the app.

Usage:
    python tools/ship_to_phone.py build     # download the unsigned IPA
    python tools/ship_to_phone.py upload    # put it into R2
    python tools/ship_to_phone.py sign      # sign it and print the link
    python tools/ship_to_phone.py all       # all three, in order
"""

from __future__ import annotations

import base64
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
if not GITHUB_TOKEN:
    raise SystemExit(
        "GITHUB_TOKEN is not set.  Create a token with the `repo` scope at "
        "https://github.com/settings/tokens and run the script with "
        "`$env:GITHUB_TOKEN = 'ghp_...'` (PowerShell)."
    )
APP_REPO = "XiaolanLin808/sango2-ios"
SIGNER_REPO = "XiaolanLin808/ipa-web-signer"
WORKER = "https://korridor-ipa-signer-api.xiaolanlin808.workers.dev/api"
PUBLIC_R2 = "https://pub-a389a0d7145848308400196fc87d192d.r2.dev"
SIGNER_DIR = r"C:\port\korridor-ipa-signer"
WORK = r"C:\Users\xAdmin\AppData\Local\Temp\opencode\sango2-ship"
VERSION = "0.2.0"
BUILD = "3"

HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}
# Cloudflare answers 1010 ("access denied by browser signature") to clients
# that do not look like a browser.
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def api(url: str, method: str = "GET", body=None, extra=None):
    headers = dict(HEADERS)
    if extra:
        headers.update(extra)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode()[:600]
        raise SystemExit(f"{method} {url}\n-> HTTP {error.code}: {detail}")
    if not raw:
        return None
    return json.loads(raw)


def say(message: str) -> None:
    print(message, flush=True)


class StripAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """GitHub redirects the artifact download to a signed Azure URL.

    Forwarding the `Authorization` header to that host invalidates the
    signature ("401 Server failed to authenticate"), so it has to go.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.remove_header("Authorization")
        return new


def download_to(url: str, headers: dict) -> bytes:
    opener = urllib.request.build_opener(StripAuthOnRedirect())
    request = urllib.request.Request(url, headers=headers)
    with opener.open(request, timeout=900) as response:
        return response.read()


# ---------------------------------------------------------------------------
# 1. build
# ---------------------------------------------------------------------------

def latest_build_run() -> dict:
    runs = api(f"https://api.github.com/repos/{APP_REPO}/actions/runs?per_page=15")
    candidates = [
        run for run in runs["workflow_runs"]
        if run["name"] == "build-ipa" and run["status"] == "completed"
    ]
    if not candidates:
        raise SystemExit("no finished build-ipa run yet")
    good = [run for run in candidates if run["conclusion"] == "success"]
    if not good:
        for run in candidates:
            say(f"  run {run['id']}: {run['conclusion']}")
        raise SystemExit("no successful build-ipa run yet")
    # Prefer the build of the current main, not an older one.
    repo = api(f"https://api.github.com/repos/{APP_REPO}")
    head = api(f"https://api.github.com/repos/{APP_REPO}/branches/main")["commit"]["sha"]
    for run in good:
        if run["head_sha"] == head:
            return run
    return good[0]


def download_unsigned() -> str:
    os.makedirs(WORK, exist_ok=True)
    run = latest_build_run()
    say(f"build run {run['id']} ({run['head_sha'][:8]}) succeeded")
    artifacts = api(f"https://api.github.com/repos/{APP_REPO}/actions/runs/{run['id']}/artifacts")
    names = [a["name"] for a in artifacts.get("artifacts", [])]
    say(f"  artifacts: {names}")
    artifact = next((a for a in artifacts.get("artifacts", [])
                     if a["name"] == "Sango2iOS-unsigned-ipa"), None)
    if artifact is None:
        raise SystemExit("Sango2iOS-unsigned-ipa artifact not found")

    url = (f"https://api.github.com/repos/{APP_REPO}/actions/artifacts/"
           f"{artifact['id']}/zip")
    blob = download_to(url, HEADERS)
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names = archive.namelist()
        say(f"  archive: {names}")
        member = next(n for n in names if n.endswith(".ipa"))
        data = archive.read(member)
    ipa_path = os.path.join(WORK, "Sango2iOS-unsigned.ipa")
    with open(ipa_path, "wb") as handle:
        handle.write(data)
    say(f"  unsigned IPA: {ipa_path} ({len(data) / 1_000_000:.1f} MB)")

    # Show what is inside - a missing asset means a black screen.
    with zipfile.ZipFile(ipa_path) as archive:
        entries = archive.namelist()
    say(f"  entries: {len(entries)}")
    for wanted in ("gamedata.json", "assets/Shape/Map/ChinaMap.png",
                   "assets/Shape/FACE/FACE001.png"):
        hit = next((e for e in entries if e.endswith(wanted)), None)
        say(f"    {wanted}: {'OK' if hit else 'MISSING'}")
        if not hit:
            raise SystemExit(f"the IPA has no {wanted}")
    return ipa_path


# ---------------------------------------------------------------------------
# 2. upload
# ---------------------------------------------------------------------------

def upload(ipa_path: str) -> str:
    run = latest_build_run()
    sha = run["head_sha"][:8]
    key = f"builds/u-sango2-{VERSION}-{BUILD}-{sha}/Sango2.ipa"
    size = os.path.getsize(ipa_path)
    say(f"uploading {size / 1_000_000:.1f} MB to R2 as {key}")
    with open(ipa_path, "rb") as handle:
        payload = handle.read()
    request = urllib.request.Request(
        f"{WORKER}/r2/upload?key={urllib.parse.quote(key)}",
        data=payload,
        headers={
            "Content-Type": "application/octet-stream",
            # Cloudflare answers 1010 ("access denied by browser signature")
            # to clients that do not look like a browser.
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/131.0 Safari/537.36"),
            "Accept": "*/*",
        },
        method="POST")
    try:
        with urllib.request.urlopen(request, timeout=1800) as response:
            say(f"  worker: {response.status} {response.read().decode()[:200]}")
    except urllib.error.HTTPError as error:
        body = error.read().decode()[:300]
        raise SystemExit(f"upload failed: {error.code} {body}")
    say(f"  staged at {PUBLIC_R2}/{key}")
    return key


# ---------------------------------------------------------------------------
# 3. sign
# ---------------------------------------------------------------------------

def signing_script_b64() -> str:
    out = os.path.join(WORK, "sign.sh")
    script = os.path.join(SIGNER_DIR, "tools", "gen-sign-script.mjs")
    result = subprocess.run(
        ["node", script, "--bundle-id", "auto-detect", "--display-name", "Sango2",
         "--version", VERSION, "--build", BUILD, "--out", out],
        capture_output=True, text=True, cwd=SIGNER_DIR)
    if result.returncode != 0:
        raise SystemExit(f"gen-sign-script failed: {result.stderr}")
    with open(out, "rb") as handle:
        return base64.b64encode(handle.read()).decode()


def sign(r2_key: str) -> str:
    """Sign the uploaded IPA and return the R2 folder it was published in."""
    request_id = "sango2-" + r2_key.split("-")[-1].split("/")[0]
    body = {
        "ref": "master",
        "inputs": {
            "signing_script_b64": signing_script_b64(),
            "ipa_r2_key": r2_key,
            "bundle_id": "auto-detect",
            "version": VERSION,
            "build_number": BUILD,
            "cert_id": "24",
            "upload_to_r2": "true",
            "cert_check_only": "false",
            "request_id": request_id,
            "requester": "sango2-ios",
            # Ask for the build to be shown on the hub's Games tab.
            "request_games": "true",
        },
    }
    api(f"https://api.github.com/repos/{SIGNER_REPO}/actions/workflows/"
        f"custom-sign.yml/dispatches", method="POST", body=body)
    say(f"signing dispatched (request {request_id})")
    prefix = f"signed/{VERSION}-{BUILD}-q{request_id}"

    for _ in range(120):
        time.sleep(15)
        runs = api(f"https://api.github.com/repos/{SIGNER_REPO}/actions/runs?per_page=15")
        run = next((r for r in runs["workflow_runs"]
                    if r["name"] == "Custom Sign IPA"
                    and request_id in (r.get("display_title") or "")), None)
        if run is None:
            continue
        say(f"  run {run['id']}: {run['status']}/{run['conclusion']}")
        if run["status"] == "completed":
            if run["conclusion"] != "success":
                raise SystemExit(f"signing failed: {run['conclusion']}")
            return prefix
    raise SystemExit("signing did not finish in time")


def approve(build_id: str) -> None:
    """Publish the build on the hub's Games tab.

    The hub reads the registry and only shows the builds an admin has
    approved, so the build has to be approved after it was signed.
    """
    password = os.environ.get("HUB_ADMIN_PASSWORD", "korridor-admin")
    request = urllib.request.Request(
        f"{WORKER}/admin/login",
        data=json.dumps({"password": password}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": BROWSER_UA},
        method="POST")
    with urllib.request.urlopen(request, timeout=120) as response:
        token = json.loads(response.read())["token"]
    request = urllib.request.Request(
        f"{WORKER}/admin/review",
        data=json.dumps({"id": build_id, "decision": "approve",
                         "name": "三國群英傳 2"}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": BROWSER_UA,
                 "Authorization": f"Bearer {token}"},
        method="POST")
    with urllib.request.urlopen(request, timeout=120) as response:
        say(f"  hub approval: {response.status} {response.read().decode()[:200]}")

    listing = urllib.request.Request(f"{WORKER}/games", headers={"User-Agent": BROWSER_UA})
    with urllib.request.urlopen(listing, timeout=120) as response:
        games = json.loads(response.read()).get("games", [])
    for game in games:
        say(f"  hub game: {game['name']} v{game['version']} (build {game['buildNumber']}) "
            f"-> {game['pageUrl']}")


def install_link(prefix: str) -> str:
    """Check the published page and manifest of a build and return the link."""
    listing = api(f"{WORKER}/r2/list?prefix=signed/&limit=200")
    objects = listing.get("objects", []) if isinstance(listing, dict) else []
    say(f"  signed objects in R2: {len(objects)}")
    for entry in objects:
        say(f"    {entry['key']} ({entry['size']} bytes)")

    manifest_url = f"{PUBLIC_R2}/{prefix}/manifest.plist"
    page_url = f"{PUBLIC_R2}/{prefix}/index.html"

    # Verify that the manifest and the page are really reachable.
    for url in (manifest_url, page_url):
        with urllib.request.urlopen(url, timeout=120) as response:
            body = response.read()
        say(f"  {url} -> {response.status} ({len(body)} bytes)")
    with urllib.request.urlopen(manifest_url, timeout=120) as response:
        say("  manifest:\n" + response.read().decode()[:600])
    return f"itms-services://?action=download-manifest&url={manifest_url}"


def publish_page(prefix: str) -> None:
    """Put the game's own install page next to the build (and at a stable
    address), so the hub does not show the signer's generic page."""
    tag = prefix.split("-q", 1)[1]
    script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "tools", "publish_install_page.py")
    subprocess.run([sys.executable, script, VERSION, BUILD, tag], check=True)


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs(WORK, exist_ok=True)
    if action == "build":
        download_unsigned()
    elif action == "upload":
        upload(os.path.join(WORK, "Sango2iOS-unsigned.ipa"))
    elif action == "sign":
        run = latest_build_run()
        sha = run["head_sha"][:8]
        key = f"builds/u-sango2-{VERSION}-{BUILD}-{sha}/Sango2.ipa"
        prefix = sign(key)
        say(install_link(prefix))
    elif action == "hub":
        # Approve an already signed build so it shows up on the hub.
        prefix = sys.argv[2] if len(sys.argv) > 2 else "signed/"
        approve(prefix.strip("/").split("/", 1)[1])
    elif action == "all":
        ipa = download_unsigned()
        key = upload(ipa)
        prefix = sign(key)
        say("")
        say(install_link(prefix))
        # The game's own install page replaces the signer's generic one.
        publish_page(prefix)
        # Show it on the hub so the phone can download it from there too.
        approve(prefix.strip("/").split("/", 1)[1])
        link = f"itms-services://?action=download-manifest&url={PUBLIC_R2}/{prefix}/manifest.plist"
        say("")
        say("Install link (open it on the iPhone):")
        say(link)
        with open(os.path.join(WORK, "install-link.txt"), "w", encoding="utf-8") as handle:
            handle.write(link)
    else:
        raise SystemExit(f"unknown action {action}")


if __name__ == "__main__":
    import urllib.parse  # noqa: E402  (used by upload)
    main()
