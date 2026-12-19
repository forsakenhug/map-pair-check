# Map Pair Check

Check whether a saved JavaScript bundle, its external source map, and the Debug ID from an error event agree. Run on the **actual deployed build files**, not a fresh rebuild. No tokens, uploads, dependencies or network requests.

```sh
python map_pair.py dist/app.js dist/app.js.map --expected-debug-id 6b749ab7-4de5-44cc-82a5-b539fe429495
```

| Exit | Result |
| --- | --- |
| 0 | Both files agree with each other and, when provided, with the event ID. |
| 1 | A Debug ID is missing, the pair differs, or the event ID differs. JSON distinguishes the cases. |
| 2 | Unreadable, invalid or unsupported input. |

The JSON also counts sources with no embedded text. This is informational: it can explain missing context even when the IDs agree, but does not invalidate the pair. Supported input: UTF-8 JavaScript with a standalone `//# debugId=...` comment and an explicit flat v3 map with `debug_id` or `debugId`. Intentional limits: 32 MiB per file; no inline or indexed maps; no VLQ decoding, remote release inspection, or proof an upload succeeded. If the pair matches, check the affected service's project and release next. For Outpost, see its [troubleshooting guide](https://github.com/skolldev/outpost/blob/main/site/src/content/docs/docs/guides/using/troubleshoot-source-maps.md).

```sh
python -m unittest discover -v
```
