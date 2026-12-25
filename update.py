#!/usr/bin/env python3
"""Rebuild payloads.json from MotoSquid's PS5-Kraken-Jailbreak artifacts folder.

Usage: python3 update.py [path-to-existing-clone]

Every link is pinned to one upstream commit, so a file can never stop matching
its checksum. Nothing from upstream is executed; files are only read and hashed.

AniketosHEN is only published compressed, so it is unpacked into files/ and
served from your own repository. That entry needs GITHUB_REPOSITORY, which
GitHub Actions sets for you.
"""
import hashlib
import json
import lzma
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request

UPSTREAM = "MotoSquid/PS5-Kraken-Jailbreak"
ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "payloads.json"
FILES = ROOT / "files"
MY_REPO = os.environ.get("GITHUB_REPOSITORY")
MY_BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
MAX_UNPACKED = 95 * 1024 * 1024  # GitHub refuses files over 100 MB

# To add a payload, copy a block. "id" must stay the same forever.
PAYLOADS = [
    dict(id="kstuff-ng-1400-p3", name="1. kstuff-ng P3 (14.00)", version="1.05",
         path="artifacts/kstuff/kstuff-ng-14.00-notf-fpkgp2-p3.elf",
         category="Load in this order", author="EchoStretch, mja00 and others",
         description="Load first after every jailbreak. Lets homebrew run. Tested on 14.00 only."),
    dict(id="aniketoshen-1400", name="2. AniketosHEN (14.00)", version="2.1",
         path="artifacts/aniketoshen-1400/bootstrapper.elf.lzma", unpack=True,
         category="Load in this order", author="xS3Cx, Andrew-dll; port by MotoSquid",
         description="Load second, from the Home screen, once kstuff is running. Adds the Toolbox and overlay. "
                     "Send once and wait a minute. Back up saves first."),
    dict(id="shadowmountplus-1400", name="3. ShadowMountPlus (14.00)", version="1.7beta13",
         path="artifacts/shadowmountplus/shadowmountplus.elf",
         category="Load in this order", author="drakmor; 14.00 build by MotoSquid",
         description="Load third. Puts folders in /data/homebrew on the Home screen. "
                     "Needs the AniketosHEN 2.1 build from this list."),
    # Published as a release download, so "catalog" names its entry in Kraken's payloads/catalog.json.
    dict(id="recompstore-installer", name="RecompStore installer (14.00)", version="4.0.0",
         path="artifacts/recomp-store/RecompStore-Installer-14.00.elf", catalog="recompstore-installer",
         category="Apps", author="elripalda; 14.00 build by MotoSquid",
         description="Installs the RecompStore homebrew store. Run once, after kstuff, AniketosHEN and ShadowMountPlus. "
                     "The store is tested on 14.00; this full installer is not yet."),
    dict(id="mount-retro", name="RetroArch mount helper", version="1.0",
         path="artifacts/retroarch/mount-retro.elf",
         category="Only if needed", author="MotoSquid",
         description="Fallback for RetroArch. Use instead of ShadowMountPlus, not alongside it."),
    dict(id="shellui-toolbox", name="Toolbox reset", version="1.0",
         path="artifacts/shellui-reset/shellui-toolbox.elf",
         category="Only if needed", author="MotoSquid",
         description="Restarts the Home screen and asks AniketosHEN to bring its Toolbox back. "
                     "Only works while AniketosHEN is running."),
]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def release_file(repo, entry_id):
    """Download a release file and check it against Kraken's pinned size and hash."""
    catalog = json.loads((repo / "payloads/catalog.json").read_text(encoding="utf-8"))
    entries = catalog["payloads"] if isinstance(catalog, dict) else catalog
    entry = next((e for e in entries if e["id"] == entry_id), None)
    if not entry or not entry.get("url", "").startswith(f"https://github.com/{UPSTREAM}/releases/download/"):
        sys.exit(f"STOPPED: no Kraken release link for {entry_id}. payloads.json was not changed.")
    with urllib.request.urlopen(entry["url"], timeout=120) as r:
        data = r.read(entry["size"] + 1)
    if len(data) != entry["size"] or hashlib.sha256(data).hexdigest() != entry["sha256"]:
        sys.exit(f"STOPPED: {entry_id} does not match Kraken's catalog. payloads.json was not changed.")
    return entry["url"], data


def build(repo):
    commit = git(repo, "rev-parse", "HEAD")
    date = git(repo, "log", "-1", "--format=%cs")
    old = {}
    if OUT.exists():
        old = {p["id"]: p for p in json.loads(OUT.read_text(encoding="utf-8"))["payloads"]}

    items = []
    unpacked = []
    for p in PAYLOADS:
        if p.get("unpack") and not MY_REPO:
            print(f"Skipped {p['name']}: it is added when this runs on GitHub.")
            continue
        file = repo / p["path"]
        release_url = None
        if p.get("catalog"):
            release_url, data = release_file(repo, p["catalog"])
        elif file.is_symlink() or not file.is_file():
            sys.exit(f"STOPPED: {p['path']} is gone upstream. payloads.json was not changed.")
        else:
            data = file.read_bytes()
        name = file.name
        if p.get("unpack"):
            name = file.stem
            data = lzma.LZMADecompressor().decompress(data, max_length=MAX_UNPACKED)
        if data[:4] != b"\x7fELF":
            sys.exit(f"STOPPED: {p['path']} is not an ELF file. payloads.json was not changed.")
        sha = hashlib.sha256(data).hexdigest()
        published = file.with_name(name + ".sha256")
        if published.is_file() and published.read_text().split()[0].lower() != sha:
            sys.exit(f"STOPPED: {p['path']} does not match its published checksum.")

        item = {k: p[k] for k in ("id", "name")}
        item["filename"] = name
        prev = old.get(p["id"])
        same = prev and prev["checksum"] == sha
        if p.get("unpack"):
            unpacked.append((sha[:12], name, data))
            item["url"] = f"https://raw.githubusercontent.com/{MY_REPO}/{MY_BRANCH}/files/{sha[:12]}/{name}"
        elif release_url:
            item["url"] = release_url
        else:
            item["url"] = prev["url"] if same else f"https://raw.githubusercontent.com/{UPSTREAM}/{commit}/{p['path']}"
        item["version"] = p["version"]
        item["last_update"] = prev["last_update"] if same else date
        item["category"] = p["category"]
        item["description"] = p["description"]
        item["author"] = p["author"]
        item["source"] = f"https://github.com/{UPSTREAM}"
        readme = file.with_name("README.md")
        if readme.is_file():
            item["details_url"] = f"https://github.com/{UPSTREAM}/blob/main/{pathlib.PurePosixPath(p['path']).parent}/README.md"
        item["checksum"] = sha
        items.append(item)

    if unpacked:
        shutil.rmtree(FILES, ignore_errors=True)
        for folder, name, data in unpacked:
            (FILES / folder).mkdir(parents=True)
            (FILES / folder / name).write_bytes(data)

    text = json.dumps({"name": "Kraken 14.00 Payloads", "payloads": items}, indent=2, ensure_ascii=False)
    OUT.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(items)} payloads from upstream commit {commit[:12]}")


if len(sys.argv) > 1:
    build(pathlib.Path(sys.argv[1]).resolve())
else:
    with tempfile.TemporaryDirectory() as tmp:
        clone = pathlib.Path(tmp) / "kraken"
        subprocess.check_call(["git", "clone", "-q", "--depth", "1", f"https://github.com/{UPSTREAM}", str(clone)])
        build(clone)
