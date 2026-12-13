#!/usr/bin/env python3
"""Check static HTML links using Python 3.9+ and the standard library.

The given directory is the website root. Only use --external on trusted
trees: linked URLs and redirects can reach services on your network.
Exit codes: 0 clean, 1 broken links, 2 incomplete scan or invalid arguments.
"""
import argparse
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import Request, urlopen

HTML = {".html", ".htm"}
INDEX = ("index.html", "index.htm")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.anchors = set()
        self.base = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.anchors.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.anchors.add(attrs["name"])
        if tag == "base":
            if self.base is None and attrs.get("href") is not None:
                self.base = attrs["href"].strip()
            return
        for key in ("href", "src", "poster", "data" if tag == "object" else "xlink:href"):
            if attrs.get(key) is not None:
                self.links.append((self.getpos()[0], key, attrs[key].strip()))


def read_page(path, encoding):
    page = Page()
    with path.open(encoding=encoding) as stream:
        for chunk in iter(lambda: stream.read(65536), ""):
            page.feed(chunk)
    page.close()
    return page


def local_check(root, pages, url):
    path = unquote(url.path, errors="strict")
    target = (root / path.lstrip("/")).resolve()
    if not target.is_relative_to(root):
        return "WARN", "outside site root"
    if target.is_dir():
        for name in INDEX:
            candidate = target / name
            if candidate.is_file():
                target = candidate.resolve()
                if not target.is_relative_to(root):
                    return "WARN", "index outside site root"
                break
        else:
            return "BROKEN", f"no index.html or index.htm in {target.relative_to(root)}"
    elif path.endswith("/") or not target.is_file():
        return "BROKEN", f"missing file {target.relative_to(root)}"

    anchor = unquote(url.fragment.split(":~:", 1)[0])
    if anchor and anchor.lower() != "top" and target.suffix.lower() in HTML:
        if target not in pages:
            return "WARN", "could not read target to check anchor"
        if anchor not in pages[target]:
            return "BROKEN", f"missing #{anchor} in {target.relative_to(root)}"
    return "OK", str(target.relative_to(root))


def web_check(url, timeout):
    # Some servers reject HEAD even when GET succeeds. Never read the body.
    for method in ("HEAD", "GET"):
        try:
            request = Request(url, method=method, headers={"User-Agent": "HTMLLinkChecker/1.0"})
            with urlopen(request, timeout=timeout) as response:
                return "OK", f"HTTP {response.status}"
        except HTTPError as exc:
            exc.close()
            if method == "HEAD" and exc.code not in (401, 429) and exc.code < 500:
                continue
            status = "BROKEN" if exc.code in (404, 410) else "WARN"
            return status, f"HTTP {exc.code} {exc.reason}"
        except (OSError, HTTPException, ValueError, OverflowError) as exc:
            return "WARN", str(exc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd(),
                        help="site directory (default: current directory)")
    parser.add_argument("--external", action="store_true", help="also check HTTP(S) URLs")
    parser.add_argument("--workers", type=int, default=4, help="parallel web requests (default 4)")
    parser.add_argument("--timeout", type=float, default=10, help="socket timeout in seconds (default 10)")
    parser.add_argument("--encoding", default="utf-8-sig", help="HTML encoding (default UTF-8)")
    parser.add_argument("-v", "--verbose", action="store_true", help="show successful and skipped links")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error(f"not a directory: {root}")
    if not (1 <= args.workers <= 128 and 0 < args.timeout <= 86400):
        parser.error("use 1–128 workers and a positive timeout of at most 86400 seconds")

    counts = Counter()
    pages, links, web = {}, [], {}

    def scan_error(error):
        counts["ERROR"] += 1
        print(f"ERROR {error}", flush=True)

    def report(source, status, message):
        counts[status] += 1
        if args.verbose or status in ("BROKEN", "WARN"):
            print(f"{status:6} {source} — {message!r}", flush=True)

    print(f"Scanning {root}", flush=True)
    for folder, dirs, names in os.walk(root, onerror=scan_error):
        dirs.sort()
        for name in sorted(names):
            path = Path(folder) / name
            if path.suffix.lower() not in HTML or path.is_symlink():
                continue
            rel = path.relative_to(root).as_posix()
            try:
                if not path.is_file():
                    continue
                page = read_page(path, args.encoding)
            except (OSError, ValueError, LookupError, AssertionError) as exc:
                scan_error(f"{rel}: {exc}")
                continue
            pages[path] = page.anchors
            print(f"  {rel}: {len(page.links)} links", flush=True)
            # A virtual file URL gives /links site-root semantics on every OS.
            base = "file:///" + quote(rel)
            if page.base is not None:
                try:
                    base = urljoin(base, page.base)
                except ValueError as exc:
                    scan_error(f"{rel}: invalid base URL: {exc}")
                    continue
            for line, key, raw in page.links:
                links.append((f"{rel}:{line} {key}={raw!r}", base, key, raw))

    if not pages:
        scan_error("No readable .html or .htm files found")
    print(f"Checking {len(links)} references", flush=True)
    for source, base, key, raw in links:
        try:
            if not raw and key in ("src", "poster", "data"):
                report(source, "BROKEN", "empty resource URL")
                continue
            url = urlsplit(urljoin(base, raw))
            if url.scheme == "file" and url.netloc and not raw.lower().startswith("file:"):
                url = url._replace(scheme="https")
            if url.scheme in ("http", "https"):
                if not url.hostname or any(c.isspace() for c in url.netloc):
                    raise ValueError("invalid hostname")
                _ = url.port  # Validate even when offline.
                if args.external:
                    address = url._replace(fragment="", path=quote(url.path, safe="/%:@!$&'()*+,;="),
                                           query=quote(url.query, safe="/?%:@!$&'()*+,;=")).geturl()
                    web.setdefault(address, []).append(source)
                else:
                    report(source, "SKIP", "external checks disabled")
            elif url.scheme == "file" and not url.netloc and not raw.lower().startswith("file:"):
                report(source, *local_check(root, pages, url))
            else:
                report(source, "SKIP", f"unsupported scheme {url.scheme}")
        except ValueError as exc:
            report(source, "BROKEN", str(exc))
        except (OSError, RuntimeError) as exc:
            report(source, "WARN", str(exc))

    if web:
        print(f"Checking {len(web)} unique web URLs", flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            jobs = {pool.submit(web_check, url, args.timeout): url for url in web}
            for i, job in enumerate(as_completed(jobs), 1):
                for source in web[jobs[job]]:
                    report(source, *job.result())
                if i % 10 == 0 or i == len(web):
                    print(f"  Web progress {i}/{len(web)}", flush=True)

    print(f"{len(pages)} HTML files, {len(links)} references | "
          f"{counts['OK']} OK, {counts['BROKEN']} broken, {counts['WARN']} uncertain, "
          f"{counts['SKIP']} skipped, {counts['ERROR']} scan errors")
    if counts["ERROR"] or counts["WARN"]:
        return 2
    return int(bool(counts["BROKEN"]))


if __name__ == "__main__":
    raise SystemExit(main())
