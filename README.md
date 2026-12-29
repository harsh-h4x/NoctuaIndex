# NoctuaIndex

A Python and SQLite command-line index for supplied public-record text, such as advisories or court records. Search saved passages and export matches with source labels and acquisition timestamps. Runs offline on Python 3.10+ with no runtime dependencies.

## Demonstration (fictional)

```sh
python -m pip install .
noctuaindex --db lab.sqlite add demo/fictional-notice.txt --title "Fictional notice" --source https://example.org/fictional-notice --retrieved 2026-12-27T00:00:00Z --category fictional-demo --authorized
noctuaindex --db lab.sqlite search provenance
noctuaindex --db lab.sqlite verify
```

Search results include source label, UTC acquisition timestamp, SHA-256 of the
supplied text bytes, matching line number and a bounded excerpt. Redirect stdout
to a local JSON file to retain a result. Duplicate content/provenance inputs are
deduplicated; identical content from different sources retains distinct records.

## Local backup and recovery

Keep the original authorized text separately. To make a consistent SQLite backup
without moving or removing the original database, use Python's built-in backup
API rather than copying a database file while a writer is active.

```python
from pathlib import Path
import sqlite3
from contextlib import closing

original = Path("lab.sqlite")
backup = Path("lab-backup.sqlite")
if not original.is_file() or backup.exists():
    raise SystemExit("Original missing or backup already exists")
with closing(sqlite3.connect(original.resolve().as_uri() + "?mode=ro", uri=True)) as source:
    with closing(sqlite3.connect(backup)) as target:
        source.backup(target)
```

Check that the recovered copy opens before depending on it:

```sh
noctuaindex --db lab-backup.sqlite verify
noctuaindex --db lab-backup.sqlite search provenance
```

Use the recovered copy as a separate database; do not replace the original
until you have checked the report and retained the source. Backups contain the
same unencrypted records as the live index and require identical access
controls. Verification checks recorded consistency, not external authenticity.

## Limits

No network requests, web scraping, live dark-web access, Tor, VPNs, proxies,
credentials, monitoring, or infrastructure enrichment. The HTTPS source value is
only an unverified text reference; never opened. Do not import stolen credentials,
private communications, illicit material, or personal data. Report such material
through appropriate official channels rather than storing it.

Input is UTF-8 plain text, max 1 MiB/document and 5,000 records. Search is a literal
case-insensitive phrase within a single line, returning the first matching line
per record (max 100 results). Source timestamps and titles are supplied by the
researcher; hashes are not signatures or proof of authenticity. Verification
detects mismatches in recorded content/metadata but does not establish chain of
custody, evidentiary integrity against a deliberate attacker, or source truth.
SQLite is not encrypted; use this only in a private local workspace and review
exports for sensitive information before sharing. The CLI does not access real
hidden services and the examples are fictional. 

```sh
python -m unittest discover -s tests -v
```
