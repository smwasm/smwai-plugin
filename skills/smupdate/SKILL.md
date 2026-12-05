---
name: smupdate
description: Incrementally update local smwasm method-description Markdown files and their smuse.DOC timestamps from a configured smwasm server. Use when Codex is asked to refresh, synchronize, download, or update smwasm method documentation.
---

# Update smwasm method documents

Run the bundled updater:

```powershell
python scripts/update_smwasm_docs.py
```

Read the YAML file selected by `--config`, then `SMW_NATIVE_CONFIG`, then `/opt/smw/smw-native.yml`.
Use `smw.path` for the local manager directory (the download path) and `smw.remote` for the server URL. Treat both values as literal strings, as smwext does.
Use `--path` and `--remote` to override those values. The remote URL defaults to `https://smwasm.com`.

Use `--dry-run` when the user asks only to inspect pending updates. The normal command fetches `/query/docs`, compares it with `md/lastquery.txt`, downloads new, changed, or locally missing documents from `/usage/<method>.md`, deletes documents removed from the query, and updates the database. After a successful synchronization it saves the query response as indented UTF-8 JSON in `md/lastquery.txt`.

Request approval when network access or the target path requires it. Report the resolved settings, counts, per-method failures, and `md` directory. Verify reported updated files exist, and do not claim a complete update after a nonzero exit code.
