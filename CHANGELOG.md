# Changelog

All notable changes to this project are documented here.

## [1.0.0] - 2026-12-03

### Added

- Initial public release.
- Automatic classification into Images, Videos, Documents, Archives, Installers, Audio, and Others.
- `Year/Month/Category` folder structure.
- Live Downloads watcher backed by a background worker.
- Startup cleanup for files already in the Downloads root.
- Native Windows desktop notifications.
- Duplicate-safe moves that never overwrite an existing file.
- Packaging with `pyproject.toml` and the `dropsort` console command.
