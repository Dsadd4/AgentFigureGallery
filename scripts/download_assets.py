#!/usr/bin/env python3
"""Download AgentFigureGallery asset packs from a manifest.

The script is intentionally dependency-free so a fresh clone can use it before
the Python package is installed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tarfile
import time
import zipfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "manifests" / "resource_manifest.json"
EXAMPLE_MANIFEST = ROOT / "manifests" / "resource_manifest.example.json"
GITHUB_API_MANIFEST = ROOT / "manifests" / "resource_manifest.github-api.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(path: Path) -> dict:
    if not path.exists() and path == DEFAULT_MANIFEST:
        path = EXAMPLE_MANIFEST
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


MAX_REDIRECTS = 8


def _validate_http_url(url: str) -> str:
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Unsupported URL scheme (only http/https allowed): {url}")
    return url


class _SafeHTTPRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urljoin(req.full_url, newurl)
        _validate_http_url(resolved)
        count = getattr(req, "_afg_redirects", 0) + 1
        if count > MAX_REDIRECTS:
            raise URLError(f"Too many redirects (>{MAX_REDIRECTS}) for {req.full_url}")
        redirected = super().redirect_request(req, fp, code, msg, headers, resolved)
        if redirected is not None:
            redirected._afg_redirects = count  # type: ignore[attr-defined]
        return redirected


_SAFE_OPENER = build_opener(_SafeHTTPRedirectHandler)


def load_manifest_from_url(url: str, timeout: int = 25) -> dict:
    _validate_http_url(url)
    req = Request(url, headers={"User-Agent": "AgentFigureGallery/0.2"})
    with _SAFE_OPENER.open(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def rewrite_mirror_url(url: str, mirror: str) -> str:
    if not mirror or mirror == "github-api":
        return url
    mirror_base = mirror.rstrip("/")
    if url.startswith("https://huggingface.co/"):
        return mirror_base + url.removeprefix("https://huggingface.co")
    return url


def select_pack(manifest: dict, pack_name: str) -> dict:
    for pack in manifest.get("packs", []):
        if pack.get("name") == pack_name:
            return pack
    names = ", ".join(pack.get("name", "<unnamed>") for pack in manifest.get("packs", []))
    raise SystemExit(f"Unknown pack {pack_name!r}. Available packs: {names}")


def is_placeholder_url(url: str) -> bool:
    return not url or url.startswith("TODO_") or "TODO_PUBLIC_URL" in url


def download_one(
    url: str,
    target: Path,
    expected_sha256: str = "",
    force: bool = False,
    headers: dict[str, str] | None = None,
) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists() and not force:
        if expected_sha256 and sha256_file(target) != expected_sha256:
            print(f"checksum mismatch, redownloading: {target}")
        else:
            print(f"exists: {target}")
            return

    part = target.with_suffix(target.suffix + ".part")
    resume_at = part.stat().st_size if part.exists() and not force else 0
    request_headers = dict(headers or {})
    request_headers.setdefault("User-Agent", "AgentFigureGallery/0.2")
    mode = "ab"
    if resume_at:
        request_headers["Range"] = f"bytes={resume_at}-"
        print(f"  resuming from {resume_at / (1024 * 1024):.1f} MB: {target.name}")
    else:
        mode = "wb"

    _validate_http_url(url)
    request = Request(url, headers=request_headers)
    try:
        with _SAFE_OPENER.open(request, timeout=45) as response:
            if resume_at and response.getcode() == 200:
                print(f"server ignored resume range, restarting: {target}")
                mode = "wb"
                resume_at = 0
            content_len = response.headers.get("Content-Length")
            total_bytes = (resume_at + int(content_len)) if content_len and content_len.isdigit() else 0
            downloaded = resume_at
            start_t = time.monotonic()
            last_report = 0.0
            with part.open(mode) as handle:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
                    downloaded += len(chunk)
                    now = time.monotonic()
                    if now - last_report >= 1.5:
                        elapsed = max(0.01, now - start_t)
                        speed = (downloaded - resume_at) / (1024 * 1024 * elapsed)
                        if total_bytes > 0:
                            pct = min(100.0, downloaded * 100.0 / total_bytes)
                            print(
                                f"\r  progress: {downloaded/(1024*1024):.1f}/{total_bytes/(1024*1024):.1f} MB "
                                f"({pct:.1f}%) @ {speed:.2f} MB/s   ",
                                end="",
                                flush=True,
                            )
                        else:
                            print(
                                f"\r  downloaded: {downloaded/(1024*1024):.1f} MB @ {speed:.2f} MB/s   ",
                                end="",
                                flush=True,
                            )
                        last_report = now
            if last_report > 0:
                print()
    except HTTPError as exc:
        if resume_at and exc.code == 416:
            if expected_sha256 and part.exists() and sha256_file(part) != expected_sha256:
                part.unlink(missing_ok=True)
                raise RuntimeError(f"partial file checksum invalid after HTTP 416 for {url}; removed .part") from exc
        else:
            raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"download failed for {url}: {exc}") from exc

    if not part.exists():
        raise RuntimeError(f"missing downloaded temp file for {target}")
    if expected_sha256:
        actual = sha256_file(part)
        if actual != expected_sha256:
            part.unlink(missing_ok=True)
            raise RuntimeError(f"sha256 mismatch for {target}: expected {expected_sha256}, got {actual}")
    os.replace(part, target)
    print(f"downloaded: {target}")


def safe_extract_tar(archive: Path, destination: Path) -> None:
    destination = destination.resolve()
    with tarfile.open(archive, "r:*") as handle:
        for member in handle.getmembers():
            if not (member.isfile() or member.isdir()):
                raise SystemExit(f"refusing unsafe tar member type ({member.type!r}): {member.name}")
            if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                raise SystemExit(f"refusing unsafe tar link/device member: {member.name}")
            target = (destination / member.name).resolve()
            try:
                target.relative_to(destination)
            except ValueError as exc:
                raise SystemExit(f"refusing unsafe tar member path: {member.name}") from exc
        if sys.version_info >= (3, 12):
            handle.extractall(destination, filter="data")
        else:
            handle.extractall(destination)


def safe_extract_zip(archive: Path, destination: Path) -> None:
    destination = destination.resolve()
    with zipfile.ZipFile(archive) as handle:
        for member in handle.namelist():
            target = (destination / member).resolve()
            try:
                target.relative_to(destination)
            except ValueError as exc:
                raise SystemExit(f"refusing unsafe zip member path: {member}") from exc
        handle.extractall(destination)


def unpack_archive(path: Path, destination: Path) -> None:
    if path.suffix == ".zip":
        safe_extract_zip(path, destination)
    elif path.suffix in {".gz", ".tgz", ".bz2", ".xz"} or ".tar." in path.name:
        safe_extract_tar(path, destination)
    else:
        raise SystemExit(f"don't know how to unpack archive: {path}")
    print(f"unpacked: {path} -> {destination}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Download AgentFigureGallery asset packs.")
    parser.add_argument("--pack", default="minimal", help="Pack name from the manifest.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST, help="Resource manifest JSON.")
    parser.add_argument("--manifest-url", help="Remote resource manifest URL.")
    parser.add_argument("--mirror", default="", help="Optional mirror base URL (or 'github-api' fallback).")
    parser.add_argument("--root", type=Path, default=ROOT, help="Output root for manifest paths.")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without downloading.")
    parser.add_argument("--force", action="store_true", help="Redownload existing files.")
    parser.add_argument("--unpack", action="store_true", help="Unpack entries marked with unpack=true.")
    args = parser.parse_args()

    if args.mirror == "github-api" and not args.manifest_url and args.manifest == DEFAULT_MANIFEST and GITHUB_API_MANIFEST.exists():
        print(f"using github-api fallback manifest: {GITHUB_API_MANIFEST}")
        manifest = load_manifest(GITHUB_API_MANIFEST)
    elif args.manifest_url:
        manifest_url = rewrite_mirror_url(args.manifest_url, args.mirror)
        try:
            manifest = load_manifest_from_url(manifest_url)
        except Exception as exc:
            if args.pack == "full-public" and GITHUB_API_MANIFEST.exists():
                print(f"remote manifest unreachable ({exc}); falling back to {GITHUB_API_MANIFEST}", file=sys.stderr)
                manifest = load_manifest(GITHUB_API_MANIFEST)
            else:
                raise SystemExit(f"failed to load manifest from {manifest_url}: {exc}") from exc
    else:
        manifest = load_manifest(args.manifest)
    pack = select_pack(manifest, args.pack)

    fallback_entries: dict[str, dict] = {}
    if args.pack == "full-public" and GITHUB_API_MANIFEST.exists():
        try:
            fb_pack = select_pack(load_manifest(GITHUB_API_MANIFEST), args.pack)
            fallback_entries = {e["path"]: e for e in fb_pack.get("entries", []) if e.get("path")}
        except Exception:
            fallback_entries = {}

    print(f"manifest version: {manifest.get('version', 'unknown')}")
    print(f"pack: {pack.get('name')} - {pack.get('description', '')}")

    root_resolved = args.root.resolve()
    for entry in pack.get("entries", []):
        url = rewrite_mirror_url(entry.get("url", ""), args.mirror)
        target = (root_resolved / entry["path"]).resolve()
        try:
            target.relative_to(root_resolved)
        except ValueError as exc:
            raise SystemExit(f"refusing unsafe manifest target path: {entry['path']}") from exc
        expected_sha256 = entry.get("sha256", "")
        size = entry.get("size_bytes", 0)
        print(f"{entry.get('description', '').strip()}")
        print(f"  target: {target}")
        print(f"  size: {size}")

        if is_placeholder_url(url):
            print(f"  skipped placeholder url: {url}")
            continue
        if args.dry_run:
            print(f"  would download: {url}")
            if args.unpack or entry.get("unpack"):
                print("  would unpack after download")
            continue
        try:
            download_one(
                url,
                target,
                expected_sha256=expected_sha256,
                force=args.force,
                headers=entry.get("headers"),
            )
        except Exception as exc:
            fb = fallback_entries.get(entry["path"])
            if fb and fb.get("url") and fb["url"] != url:
                print(f"  primary download failed ({exc}); retrying via GitHub API fallback...", file=sys.stderr)
                download_one(
                    fb["url"],
                    target,
                    expected_sha256=expected_sha256 or fb.get("sha256", ""),
                    force=args.force,
                    headers=fb.get("headers"),
                )
            else:
                raise SystemExit(str(exc)) from exc
        if args.unpack or entry.get("unpack"):
            unpack_archive(target, args.root)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
