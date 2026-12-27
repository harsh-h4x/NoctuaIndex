# NoctuaIndex

Offline terminal research archive for saved, authorized public-record material.
Named after the Latin word for a night owl. Import local plain-text advisories,
court records or other lawfully acquired reports, then locate passages and export
source-attributed JSON results. Uses Python 3.10+ and SQLite; no runtime dependencies.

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
