<div align="center">

# DropSort

**Automatically organize your Windows Downloads folder — by year, month, and category.**

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](#requirements)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

DropSort watches your Downloads folder and files every download into a clean, predictable structure:

```text
Downloads/2026/November/Images/
```

No more digging through a messy pile of installers, screenshots, PDFs, and videos.

</div>

## Features

- 🗂️ **Automatic sorting** by file category, year, and month
- 👀 **Live watching** — new and moved files are organized as they arrive
- 🕒 **Correct dates** — grouping uses each file's last-modified time, not the time it was organized
- 🧹 **Startup cleanup** — organizes files already sitting in the Downloads root
- 🔔 **Desktop notifications** — a native Windows toast after each file is sorted
- 🛡️ **Safe moves** — ignores partial downloads and never overwrites an existing file
- ⚡ **Non-blocking** — a background worker keeps the watcher responsive during large downloads

## Demo

```text
$ python organizer.py
Monitoring folder: C:\Users\you\Downloads
Running initial cleanup on existing files...
[Organized] invoice.pdf     -> 2026/December/Documents
[Organized] photo.jpg       -> 2026/November/Images
[Organized] setup.exe       -> 2026/November/Installers
[Organized] vacation.mp4    -> 2026/November/Videos
Initial cleanup finished: 4 files organized.
[Organized] notes.txt       -> 2026/December/Documents
```

## Folder structure

```text
Downloads/
└── 2026/
    ├── November/
    │   ├── Images/
    │   ├── Documents/
    │   ├── Videos/
    │   ├── Audio/
    │   ├── Archives/
    │   ├── Installers/
    │   └── Others/
    └── December/
        ├── Documents/
        └── Images/
```

Each month is its own folder, and categories live inside it. This keeps an entire month together instead of scattering it across category folders.

## Supported categories

| Category | Extensions |
| --- | --- |
| Images | `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.svg`, `.bmp` |
| Videos | `.mp4`, `.mkv`, `.mov`, `.avi`, `.webm` |
| Documents | `.pdf`, `.docx`, `.doc`, `.txt`, `.xlsx`, `.pptx`, `.csv` |
| Archives | `.zip`, `.rar`, `.7z`, `.tar`, `.gz` |
| Installers | `.exe`, `.msi` |
| Audio | `.mp3`, `.wav`, `.aac`, `.flac` |
| Others | Any extension not listed above |

### Ignored files

Active downloads and Windows system files are never touched:

- `.crdownload`, `.tmp`, `.part`
- `.ini`, `.lnk`
- `desktop.ini`

## Requirements

- Windows 10 or 11
- Python 3.9+
- [`watchdog`](https://pypi.org/project/watchdog/) and [`plyer`](https://pypi.org/project/plyer/)

## Installation

### Option 1 — run from source

```powershell
git clone https://github.com/Mehul-Vishwakarma/dropsort.git
cd dropsort
python -m pip install -r requirements.txt
python organizer.py
```

### Option 2 — install as a command with pipx

```powershell
pipx install .
dropsort
```

## Usage

```powershell
python organizer.py
```

DropSort cleans the existing files in Downloads, then keeps running and watches for new ones. Press `Ctrl+C` to stop.

## Configuration

Open `organizer.py` and edit:

| Setting | Purpose |
| --- | --- |
| `DOWNLOADS_DIR` | Folder to organize (defaults to `%USERPROFILE%\Downloads`) |
| `FILE_CATEGORIES` | Category → extension mapping |
| `IGNORE_EXTENSIONS` / `IGNORE_FILENAMES` | Files to skip |

The readiness timeout and stability checks can be tuned in `wait_until_ready()`.

## How it works

1. On startup, files sitting directly inside Downloads are organized.
2. Each file is classified by its extension.
3. Its year and month come from the file's modification time.
4. The destination is `Downloads/<Year>/<Month>/<Category>/`.
5. A `watchdog` observer watches the Downloads root for new files.
6. A background worker waits for each download to finish before moving it.

## Project structure

```text
dropsort/
├── organizer.py        # application
├── requirements.txt    # runtime dependencies
├── pyproject.toml      # packaging and console script
├── README.md
├── CONTRIBUTING.md
├── CHANGELOG.md
└── LICENSE
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python` is not recognized | Install Python and enable **Add Python to PATH** |
| Notifications do not appear | Windows Focus Assist may be hiding them; DropSort keeps working |
| Downloads is redirected to OneDrive | Set `DOWNLOADS_DIR` in `organizer.py` to the real path |
| A file is skipped | Its size never stabilized within 15 seconds (still downloading or in use) |
| Permission error | Close the app or file that is using it, then run again |

## Roadmap

- [ ] Config file (`.dropsort.toml`)
- [ ] Custom category rules
- [ ] Dry-run mode
- [ ] Undo / move history
- [ ] System tray icon
- [ ] Automated tests and CI

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

[MIT](LICENSE) © 2026 Mehul Vishwakarma
