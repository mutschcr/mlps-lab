# HTML link checker

`check_links.py` scans a directory and its subdirectories for links in static HTML. It reports missing files and anchors with the source filename and line number. The default scan runs offline.

## Quick start

You need Python 3.9 or newer. The script uses only the standard library, so there is nothing to install with pip.

Save `check_links.py`, open a terminal in the folder containing the script, and replace `./public` with the directory containing your published site.

```sh
python3 check_links.py ./public
```

On Windows, you can use `py -3 check_links.py .\public`. If you omit the directory, the script scans the terminal's current working directory.

**Choose the site root carefully.** With `./public` as the root, a link to `/images/logo.png` points to `./public/images/logo.png`. A relative link like `images/logo.png` starts from the HTML file's directory unless the page specifies a `<base href>`.

### Scanning a subfolder

If your site contains `pages/we-start-our-lab.html` and `assets/media/2026/07/mlps-logo_utn.png`, the relative URL `../assets/media/2026/07/mlps-logo_utn.png` goes up one directory from the HTML file. The default scan follows that path even when you scan only `pages`. It can check file existence outside the scan directory, but it does not read those HTML files to verify anchors.

To check only pages under `pages` while resolving both `../assets/logo.png` and `/assets/logo.png` against the same website, run this from the site directory.

```sh
python3 check_links.py pages --site-root . -v
```

With `--site-root`, URL paths stop at the website root as they would in a browser. The checker can read linked HTML files elsewhere within that root to verify anchors without scanning their outgoing links. For an untrusted tree, use `--site-root` with the scan directory itself and keep external checks off.

## Common commands

Show every link, including successful and skipped checks.

```sh
python3 check_links.py ./public --verbose
```

Check external HTTP and HTTPS links with two concurrent requests and a 15-second socket timeout.

```sh
python3 check_links.py ./public --external --workers 2 --timeout 15
```

Use `--external` only with trusted HTML. Links and redirects can send requests to services on your network.

Save a detailed report to a text file. This overwrites any existing file with the same name.

```sh
python3 check_links.py ./public -v > link-report.txt
```

## Options

| Argument | Default | Purpose |
| --- | --- | --- |
| `root` | Current directory | Directory to scan recursively |
| `--site-root DIR` | Unset | Set the website root to the scan directory or an ancestor and limit local checks to that tree |
| `--external` | Off | Check HTTP and HTTPS destinations |
| `--workers N` | `4` | Maximum concurrent web requests, from 1 to 128 |
| `--timeout SECONDS` | `10` | Socket timeout for web checks, greater than 0 and at most 86400 |
| `--encoding NAME` | `utf-8-sig` | Encoding for all HTML files. The default accepts UTF-8 with or without a BOM |
| `-v`, `--verbose` | Off | Include successful and skipped references in the output |
| `-h`, `--help` | | Show usage and exit |

## Reading the results

```text
Scanning /site
  index.html: 3 links
  docs/index.html: 1 link
Checking 4 references
BROKEN index.html:4 src='logo.png' — 'missing file /site/logo.png'
BROKEN index.html:5 href='docs/#intro' — 'missing #intro in docs/index.html'
2 HTML files, 4 references | 2 OK, 2 broken, 0 uncertain, 0 skipped, 0 scan errors
```

Start at the file and line on the left. In this example, check the image path on line 4. On line 5, the destination page exists, but it lacks an anchor named `intro`. Correct the fragment or add `id="intro"` to the intended element in `docs/index.html`.

| Status | Meaning |
| --- | --- |
| `OK` | The enabled checks passed for this reference. |
| `BROKEN` | A file or anchor is missing, a URL is malformed, or a server returned HTTP 404 or 410. |
| `WARN` | The result is uncertain. Check for timeouts, access restrictions, rate limits, or server errors. |
| `SKIP` | External checks are off or the link uses an unsupported scheme such as `mailto:` or `tel:`. |
| `ERROR` | The scan encountered a problem such as an unreadable file or no readable HTML files. |

The summary counts each occurrence. Web checks reuse the result for repeated URLs, including URLs that differ only by fragment.

## Exit codes for automation

| Code | Meaning |
| --- | --- |
| `0` | No broken links, warnings, or scan errors. Skipped links are allowed. |
| `1` | Broken links were found without warnings or scan errors. |
| `2` | Invalid arguments, a scan error, or an uncertain result. This takes precedence over code 1, so check the summary for broken links too. |

## Coverage and troubleshooting

- The scanner reads `.html` and `.htm` files regardless of extension case. It skips symbolic links during discovery.
- It checks common HTML attributes such as `href`, `src`, `poster`, and `<object data>`. It does not execute JavaScript, parse CSS, or inspect `srcset`.
- Local directory links require `index.html` or `index.htm`. If a route works only through server rewrites, it may appear broken. For generated sites, scan the build output.
- Local HTML fragments are checked against element IDs and named anchors. External checks follow redirects and check HTTP responses only. They do not validate remote anchors or crawl remote pages.
- If decoding fails, specify the site's encoding, for example `--encoding cp1252`. If servers rate-limit requests, try `--workers 1`.
