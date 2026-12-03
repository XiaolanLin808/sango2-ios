"""Publish a small install page for the signed Sango2 build.

The signing script's generic page says "KORRIDOR" in the heading, so the page
for this game is replaced with one that names the game and explains the
certificate step.

Usage: python tools/publish_install_page.py <version> <build> <run-tag>
"""

from __future__ import annotations

import sys
import urllib.parse
import urllib.request

WORKER = "https://korridor-ipa-signer-api.xiaolanlin808.workers.dev/api"
PUBLIC_R2 = "https://pub-a389a0d7145848308400196fc87d192d.r2.dev"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

PAGE = """<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>三國群英傳 2 — 安裝</title>
<style>
  :root {{ color-scheme: dark; font: 17px -apple-system, BlinkMacSystemFont, "PingFang TC", sans-serif;
           background: #14100c; color: #efe4d2; }}
  body {{ margin: 0; min-height: 100vh; display: grid; place-items: center; }}
  main {{ width: min(88vw, 430px); padding: 30px 26px; border: 1px solid #4a3a26;
          border-radius: 20px; background: #1d1710; text-align: center; }}
  h1 {{ margin: 0 0 6px; font-size: 26px; letter-spacing: 2px; }}
  p {{ color: #b9a98f; line-height: 1.6; }}
  a {{ display: block; margin: 24px 0 10px; padding: 17px 20px; border-radius: 12px;
      background: #b8352c; color: #fff; text-decoration: none; font-weight: 700; }}
  small {{ color: #8b7d67; }}
</style></head>
<body><main>
<h1>三國群英傳 2</h1>
<p>第一關 · 三國群英傳 2 iPhone 版<br>版本 {version}（build {build}）</p>
<a href="itms-services://?action=download-manifest&url={manifest}">在 iPhone 上安裝</a>
<p><small>若提示「無法驗證 App」，請到<br>設定 → 一般 → VPN 與裝置管理 → 信任開發者</small></p>
</main></body></html>
"""


def upload(key: str, body: bytes, content_type: str) -> None:
    request = urllib.request.Request(
        f"{WORKER}/r2/upload?key={urllib.parse.quote(key)}",
        data=body,
        headers={"Content-Type": content_type, "User-Agent": UA},
        method="POST")
    with urllib.request.urlopen(request, timeout=180) as response:
        print(f"upload {key}:", response.status, response.read().decode()[:120])


def main() -> None:
    version, build, tag = sys.argv[1], sys.argv[2], sys.argv[3]
    prefix = f"signed/{version}-{build}-q{tag}"
    manifest = f"{PUBLIC_R2}/{prefix}/manifest.plist"
    html = PAGE.format(version=version, build=build, manifest=manifest).encode("utf-8")

    # The versioned page next to the build ...
    upload(f"{prefix}/index.html", html, "text/html; charset=utf-8")
    # ... and a stable address that always points at the newest build.
    upload("sango2/install.html", html, "text/html; charset=utf-8")
    with urllib.request.urlopen(
            urllib.request.Request(f"{PUBLIC_R2}/{prefix}/manifest.plist", headers={"User-Agent": UA}),
            timeout=120) as response:
        manifest_body = response.read()
    upload("sango2/manifest.plist", manifest_body, "application/xml")

    page_url = f"{PUBLIC_R2}/{prefix}/index.html"
    with urllib.request.urlopen(urllib.request.Request(page_url, headers={"User-Agent": UA}),
                                timeout=120) as response:
        body = response.read().decode()
    print("page:", response.status, page_url)
    print("stable:", f"{PUBLIC_R2}/sango2/install.html")
    print("install link: itms-services://?action=download-manifest&url=" + manifest)
    if "三國群英傳 2" not in body:
        raise SystemExit("the page does not contain the game title")


if __name__ == "__main__":
    main()
