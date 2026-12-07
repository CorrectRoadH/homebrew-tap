#!/usr/bin/env python3
"""Synchronize Homebrew Casks in this tap from GitHub Releases."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
CASKS_DIR = ROOT / "Casks"


def gh_json(endpoint: str) -> dict:
    out = subprocess.check_output(["gh", "api", endpoint], text=True)
    return json.loads(out)


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "homebrew-tap-cask-sync"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8")


def asset_sha256(asset: dict) -> str:
    digest = asset.get("digest") or ""
    if digest.startswith("sha256:"):
        sha = digest.removeprefix("sha256:").strip().lower()
        if re.fullmatch(r"[0-9a-f]{64}", sha):
            return sha
    req = urllib.request.Request(
        asset["browser_download_url"],
        headers={"User-Agent": "homebrew-tap-cask-sync"},
    )
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=300) as resp:
        while chunk := resp.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def parse_checksum_file(text: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            name = parts[1].lstrip("*")
            mapping[name] = parts[0].lower()
    return mapping


def render_herdr_cask(version: str, sha256: str) -> str:
    return f'''cask "herdr-app" do
  version "{version}"
  sha256 "{sha256}"

  url "https://github.com/CorrectRoadH/herdr-app/releases/download/v#{{version}}/herdr-app-macos-x86_64.tar.gz"
  name "Herdr"
  desc "Desktop app for the Herdr terminal workspace"
  homepage "https://github.com/CorrectRoadH/herdr-app"

  livecheck do
    url :url
    strategy :github_latest
  end

  auto_updates true
  depends_on arch: :x86_64
  # The executable declares macOS 10.12, below Homebrew's minimum.
  depends_on :macos

  app "Herdr.app"
  binary "#{{appdir}}/Herdr.app/Contents/MacOS/Herdr", target: "herdr-app"

  postflight_steps do
    run "/usr/bin/xattr", args: ["-dr", "com.apple.quarantine", "{{{{appdir}}}}/Herdr.app"]
  end

  zap trash: "~/.config/herdr-app"

  caveats <<~EOS
    This Intel build is ad hoc signed and has not been notarized by Apple.
  EOS
end
'''


def render_dataflare_cask(version: str, arm_sha: str, intel_sha: str) -> str:
    return f'''cask "dataflare" do
  arch arm: "aarch64", intel: "x64"

  version "{version}"
  sha256 arm:   "{arm_sha}",
         intel: "{intel_sha}"

  url "https://github.com/CorrectRoadH/dataflare/releases/download/v#{{version}}/Dataflare_#{{version}}_#{{arch}}.dmg"
  name "Dataflare"
  desc "Desktop database manager"
  homepage "https://github.com/CorrectRoadH/dataflare"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on :macos

  app "Dataflare.app"

  postflight_steps do
    run "/usr/bin/xattr", args: ["-dr", "com.apple.quarantine", "{{{{appdir}}}}/Dataflare.app"]
  end

  zap trash: [
    "~/Library/Application Support/app.dataflare.desktop",
    "~/Library/Caches/app.dataflare.desktop",
    "~/Library/Preferences/app.dataflare.desktop.plist",
    "~/Library/Saved Application State/app.dataflare.desktop.savedState",
  ]

  caveats <<~EOS
    This build is ad hoc signed and has not been notarized by Apple.
    In-app updates are disabled; upgrade via `brew upgrade --cask dataflare`.
  EOS
end
'''


def sync_herdr() -> str | None:
    rel = gh_json("repos/CorrectRoadH/herdr-app/releases/latest")
    if rel.get("draft"):
        return None
    tag = rel["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise SystemExit(f"Unexpected herdr-app tag: {tag}")
    version = tag.removeprefix("v")
    assets = {a["name"]: a for a in rel.get("assets", [])}
    tarball = assets.get("herdr-app-macos-x86_64.tar.gz")
    if not tarball:
        print(f"herdr-app {tag}: missing macOS x86_64 archive, skipping")
        return None
    sha = asset_sha256(tarball)
    sha_asset = assets.get("herdr-app-macos-x86_64.tar.gz.sha256")
    if sha_asset:
        expected = parse_checksum_file(fetch_text(sha_asset["browser_download_url"])).get(
            "herdr-app-macos-x86_64.tar.gz"
        )
        if expected and expected != sha:
            raise SystemExit(f"herdr-app {tag}: sha256 mismatch ({sha} != {expected})")
    content = render_herdr_cask(version, sha)
    target = CASKS_DIR / "herdr-app.rb"
    if target.exists() and target.read_text(encoding="utf-8") == content:
        print(f"herdr-app {version}: up to date")
        return None
    target.write_text(content, encoding="utf-8")
    print(f"herdr-app {version}: updated {target}")
    return f"herdr-app {version}"


def sync_dataflare() -> str | None:
    rel = gh_json("repos/CorrectRoadH/dataflare/releases/latest")
    if rel.get("draft"):
        return None
    tag = rel["tag_name"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise SystemExit(f"Unexpected dataflare tag: {tag}")
    version = tag.removeprefix("v")
    assets = {a["name"]: a for a in rel.get("assets", [])}
    arm_name = f"Dataflare_{version}_aarch64.dmg"
    intel_name = f"Dataflare_{version}_x64.dmg"
    arm_asset = assets.get(arm_name)
    intel_asset = assets.get(intel_name)
    if not arm_asset or not intel_asset:
        print(f"dataflare {tag}: missing macOS DMG assets ({arm_name}, {intel_name}), skipping")
        return None
    arm_sha = asset_sha256(arm_asset)
    intel_sha = asset_sha256(intel_asset)
    sums_asset = assets.get("SHA256SUMS.txt")
    if sums_asset:
        sums = parse_checksum_file(fetch_text(sums_asset["browser_download_url"]))
        for name, got in [(arm_name, arm_sha), (intel_name, intel_sha)]:
            expected = sums.get(name)
            if expected and expected != got:
                raise SystemExit(f"dataflare {tag}: sha256 mismatch for {name} ({got} != {expected})")
    content = render_dataflare_cask(version, arm_sha, intel_sha)
    target = CASKS_DIR / "dataflare.rb"
    if target.exists() and target.read_text(encoding="utf-8") == content:
        print(f"dataflare {version}: up to date")
        return None
    target.write_text(content, encoding="utf-8")
    print(f"dataflare {version}: updated {target}")
    return f"dataflare {version}"


def main() -> int:
    CASKS_DIR.mkdir(parents=True, exist_ok=True)
    changes = [item for item in (sync_herdr(), sync_dataflare()) if item]
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if gh_output:
        with open(gh_output, "a", encoding="utf-8") as out:
            out.write(f"changed={'true' if changes else 'false'}\n")
            out.write(f"summary={', '.join(changes)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
