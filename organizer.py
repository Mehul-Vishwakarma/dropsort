import os
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from plyer import notification

DOWNLOADS_DIR = Path.home() / "Downloads"

FILE_CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp"],
    "Videos": [".mp4", ".mkv", ".mov", ".avi", ".webm"],
    "Documents": [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx", ".csv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Installers": [".exe", ".msi"],
    "Audio": [".mp3", ".wav", ".aac", ".flac"],
}

# Temporary files, active downloads, and Windows system files to ignore
IGNORE_EXTENSIONS = {".crdownload", ".tmp", ".part", ".ini", ".lnk"}
IGNORE_FILENAMES = {"desktop.ini"}


def is_ignored(file_path: Path) -> bool:
    """True for active-download/system files that should never be touched."""
    return (
        file_path.name.lower() in IGNORE_FILENAMES
        or file_path.suffix.lower() in IGNORE_EXTENSIONS
    )


def is_in_downloads_root(file_path: Path) -> bool:
    """True only when the file sits directly inside the Downloads folder."""
    try:
        return file_path.resolve().parent == DOWNLOADS_DIR.resolve()
    except OSError:
        return False


def reserve_unique_path(target_folder: Path, filename: str):
    """
    Atomically reserve a collision-free destination path.

    Returns the reserved Path, or None if no free name was found. The reserved
    file is empty; the caller is expected to move the source over it.
    """
    stem = Path(filename).stem
    suffix = Path(filename).suffix

    for counter in range(10_000):
        name = filename if counter == 0 else f"{stem}_{counter}{suffix}"
        candidate = target_folder / name
        try:
            fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.close(fd)
            return candidate
        except FileExistsError:
            continue
    return None


def wait_until_ready(
    file_path: Path,
    timeout: int = 15,
    interval: float = 1.0,
    stable_checks: int = 2,
) -> bool:
    """
    Wait until a file stops changing size.

    The size must be unchanged across `stable_checks` consecutive checks, so
    partial downloads are not moved. Zero-byte files are accepted once their
    size is stable, which means genuine empty files still get organized.
    """
    start_time = time.time()
    last_size = None
    stable = 0

    while time.time() - start_time < timeout:
        try:
            current_size = file_path.stat().st_size
        except FileNotFoundError:
            return False
        except PermissionError:
            time.sleep(interval)
            continue

        if current_size == last_size:
            stable += 1
            if stable >= stable_checks:
                return True
        else:
            stable = 0
            last_size = current_size

        time.sleep(interval)

    return False


def notify_user(title: str, message: str):
    """Triggers a native Windows desktop notification."""
    try:
        notification.notify(
            title=title,
            message=message,
            app_name="Downloads Organizer",
            timeout=4,
        )
    except Exception:
        pass


def move_file_to_category(file_path: Path, notify: bool = True) -> bool:
    """
    Organize one file into Downloads/<Year>/<Month>/<Category>/.

    Returns True only when the file was actually moved.
    """
    if is_ignored(file_path) or not is_in_downloads_root(file_path):
        return False

    if not wait_until_ready(file_path):
        print(f"[Skipped] {file_path.name} never finished downloading.")
        return False

    try:
        file_ext = file_path.suffix.lower()
        target_category = "Others"
        for category, extensions in FILE_CATEGORIES.items():
            if file_ext in extensions:
                target_category = category
                break

        file_date = datetime.fromtimestamp(file_path.stat().st_mtime)
        year_str = file_date.strftime("%Y")
        month_str = file_date.strftime("%B")

        destination_folder = DOWNLOADS_DIR / year_str / month_str / target_category
        destination_folder.mkdir(parents=True, exist_ok=True)
        target_path = reserve_unique_path(destination_folder, file_path.name)
        if target_path is None:
            print(f"[Error] No free filename for {file_path.name}")
            return False
    except (FileNotFoundError, PermissionError, OSError) as e:
        print(f"[Error] Could not prepare {file_path.name}: {e}")
        return False

    try:
        shutil.move(str(file_path), str(target_path))
    except Exception as e:
        try:
            target_path.unlink()
        except OSError:
            pass
        print(f"[Error] Could not move {file_path.name}: {e}")
        return False

    rel_display = f"{year_str}/{month_str}/{target_category}"
    print(f"[Organized] {file_path.name} -> {rel_display}")
    if notify:
        notify_user("File Organized", f"{file_path.name} -> {rel_display}")
    return True


def initial_cleanup():
    """Scans and organizes all pre-existing files sitting directly in Downloads."""
    print("Running initial cleanup on existing files...")
    organized_count = 0
    failed_count = 0

    try:
        items = [
            item
            for item in DOWNLOADS_DIR.iterdir()
            if item.is_file() and not is_ignored(item) and is_in_downloads_root(item)
        ]
    except OSError as e:
        print(f"[Error] Could not read {DOWNLOADS_DIR}: {e}")
        return

    for item in items:
        try:
            if move_file_to_category(item, notify=False):
                organized_count += 1
            else:
                failed_count += 1
        except Exception as e:
            failed_count += 1
            print(f"[Error] Failed to organize {item.name}: {e}")

    if organized_count > 0:
        print(f"Initial cleanup finished: {organized_count} files organized.")
        notify_user(
            "Downloads Cleaned",
            f"Organized {organized_count} existing files on startup.",
        )
    else:
        print("Initial cleanup finished: Downloads folder is already clean.")

    if failed_count > 0:
        print(f"Initial cleanup: {failed_count} files were left in place.")


class FileProcessor:
    """
    Serializes file processing on a background worker.

    Watchdog handlers only enqueue work, so the observer thread is never
    blocked by download-readiness polling.
    """

    def __init__(self):
        self._queue: Queue = Queue()
        self._pending = set()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def submit(self, file_path: Path, notify: bool = True):
        key = str(file_path)
        with self._lock:
            if key in self._pending:
                return
            self._pending.add(key)
        self._queue.put((file_path, notify))

    def stop(self):
        self._stop.set()
        self._queue.put(None)
        self._thread.join(timeout=5)

    def _run(self):
        while True:
            try:
                item = self._queue.get(timeout=0.5)
            except Empty:
                if self._stop.is_set():
                    break
                continue

            if item is None:
                break

            file_path, notify = item
            try:
                move_file_to_category(file_path, notify=notify)
            except Exception as e:
                print(f"[Error] Unhandled error for {file_path.name}: {e}")
            finally:
                with self._lock:
                    self._pending.discard(str(file_path))
                self._queue.task_done()


class DownloadHandler(FileSystemEventHandler):
    def __init__(self, processor: FileProcessor):
        super().__init__()
        self.processor = processor

    def _handle(self, raw_path):
        file_path = Path(raw_path)
        if is_ignored(file_path) or not is_in_downloads_root(file_path):
            return
        self.processor.submit(file_path, notify=True)

    def on_created(self, event):
        if event.is_directory:
            return
        self._handle(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        self._handle(event.dest_path)


def main():
    """Entry point: clean existing files, then watch for new downloads."""
    print(f"Monitoring folder: {DOWNLOADS_DIR}")

    # 1. Sweep existing clutter before watching for new downloads
    initial_cleanup()

    # 2. Start the background worker and live filesystem monitoring
    processor = FileProcessor()
    processor.start()

    event_handler = DownloadHandler(processor)
    observer = Observer()
    observer.schedule(event_handler, str(DOWNLOADS_DIR), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\nOrganizer stopped.")
    finally:
        observer.join()
        processor.stop()


if __name__ == "__main__":
    main()
