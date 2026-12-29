# Local research API

```sh
python -m fraudgraph.storage output/archive.sqlite
python -m fraudgraph.web --database output/archive.sqlite --port 8000
curl http://127.0.0.1:8000/api/source
curl 'http://127.0.0.1:8000/api/communities?window=1440'
```

The optional archive is read and verified at startup, then one immutable
synthetic stream feeds the casebook and community reports. Restart after
changing the archive. The dashboard supports 10–10,000 rows and needs both
training/validation classes. The server binds only to loopback and rejects
unexpected Host headers; it is not a production web service.

| GET path | Result |
|---|---|
| /api/source | Source type, row count, SHA-256, last minute |
| /api/cases | Existing held-out casebook |
| /api/communities | Structural community report; optional cutoff and window |

Only the community endpoint accepts query parameters. Cutoff defaults to
the final observed minute, must be in [0, last minute]; window defaults to
1440 and must be 1–10080 minutes. Unknown, duplicate or malformed arguments
return 400; disallowed Host returns 403; writes return 405; unknown paths
return 404. All results are fictional research data.
