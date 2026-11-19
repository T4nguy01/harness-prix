# Changelog

## 0.1.0
- First public version: 3-source search, optional web agent, ranking and flags, watches with feed alerts.
- Hardening: NaN threshold, detached agent, 240 s search timeout, state cleanup, size-limited JSON, `https` URLs only, per-day cap and cooldown for web searches, file lock for the cron.
- Python interpreter configurable (`PRIX_PYTHON`), helper module renamed `prix_common` to avoid clashing with other extensions.
