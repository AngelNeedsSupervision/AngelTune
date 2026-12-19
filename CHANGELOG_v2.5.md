# AngelTune v2.5

Technical changes since v2.4:

- Config loading now supports UTF-8, UTF-8 BOM, UTF-16 LE/BE and preserves the original encoding and line endings when saving.
- Config detection and reload handling were hardened, including stale-editor prevention and external file change detection before overwrite.
- Saving writes only changed known keys and uses safer backup/recovery handling, including backup compare, single-setting restore, cleanup and crash recovery.
- Added config diff, health check, compatibility check, unknown-key discovery and value-source inspection.
- Search/navigation now includes aliases, reliable target scrolling/highlighting, favorites folders and config-key context actions.
- Preset/profile changes can be previewed before saving. Random Text Hat monitoring remains opt-in and performs no polling while disabled.
- GitHub update checking remains explicit opt-in at startup and now supports release notes plus ZIP asset discovery/download assistance.
- Runtime UI behavior was improved with tooltips, keyboard shortcuts, compact mode, working UI scaling and isolated dropdown mouse-wheel scrolling.
- Recent Activity and diagnostics now keep meaningful config-change details, session grouping and exported-file path handling.

v2.4 is the baseline public release for this changelog.
