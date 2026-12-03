# Contributing to DropSort

Thanks for your interest in improving DropSort.

## Getting started

```powershell
git clone https://github.com/Mehul-Vishwakarma/dropsort.git
cd dropsort
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Running locally

```powershell
python organizer.py
```

## Making changes

1. Fork the repository.
2. Create a branch: `git checkout -b feature/my-change`.
3. Keep changes focused and match the existing style.
4. Test your change on a **temporary folder** first (edit `DOWNLOADS_DIR`).
5. Commit with a clear message, for example:
   - `feat: add custom category rules`
   - `fix: skip zero-byte files correctly`
6. Open a pull request describing the problem and the solution.

## Code style

- Python 3.9+ compatible.
- Type hints where practical.
- Keep functions small and documented.
- Do not introduce new dependencies without a good reason.

## Reporting bugs

Open an issue and include:

- Windows version and Python version
- The file name/extension that caused the problem
- The terminal output or error message
- Steps to reproduce

## Safety

DropSort moves real files. When testing, always point `DOWNLOADS_DIR` at a
temporary folder, never your real Downloads directory.
