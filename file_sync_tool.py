"""
File Synchronization Tool with GUI
A comprehensive bidirectional file sync tool with real-time monitoring
"""

import os
import sys
import json
import shutil
import hashlib
import logging
import threading
import time
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent
import queue

try:
    import pystray
    from PIL import Image, ImageDraw
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False


# ============================================================================
# Enums and Data Classes
# ============================================================================

class SyncMode(Enum):
    """Synchronization mode options"""
    BIDIRECTIONAL = "bidirectional"
    MIRROR = "mirror"
    BACKUP = "backup"


class ConflictResolution(Enum):
    """Conflict resolution strategies"""
    NEWEST_WINS = "newest_wins"
    MANUAL = "manual"
    KEEP_BOTH = "keep_both"


class SyncStatus(Enum):
    """Sync group status"""
    ACTIVE = "active"
    PAUSED = "paused"
    ERROR = "error"
    STOPPED = "stopped"


@dataclass
class SyncGroupConfig:
    """Configuration for a sync group"""
    name: str
    paths: List[str] = field(default_factory=list)
    mode: str = SyncMode.BIDIRECTIONAL.value
    conflict_resolution: str = ConflictResolution.NEWEST_WINS.value
    include_patterns: List[str] = field(default_factory=lambda: ["*"])
    exclude_patterns: List[str] = field(default_factory=list)
    sync_deletions: bool = True
    throttle_seconds: float = 0.5
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> 'SyncGroupConfig':
        """Create from dictionary"""
        return cls(**data)


# ============================================================================
# Utility Functions
# ============================================================================

def calculate_file_hash(file_path: str, chunk_size: int = 8192) -> Optional[str]:
    """
    Calculate MD5 hash of a file efficiently

    Args:
        file_path: Path to the file
        chunk_size: Size of chunks to read

    Returns:
        MD5 hash string or None if error
    """
    try:
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        return hasher.hexdigest()
    except Exception as e:
        logging.error(f"Error calculating hash for {file_path}: {e}")
        return None


def are_files_identical(file1: str, file2: str) -> bool:
    """
    Check if two files are identical using size and hash comparison

    Args:
        file1: Path to first file
        file2: Path to second file

    Returns:
        True if files are identical
    """
    try:
        # Quick size check first
        if os.path.getsize(file1) != os.path.getsize(file2):
            return False

        # Then compare hashes
        return calculate_file_hash(file1) == calculate_file_hash(file2)
    except Exception:
        return False


def safe_copy_file(src: str, dst: str, preserve_metadata: bool = True) -> bool:
    """
    Safely copy a file with error handling

    Args:
        src: Source file path
        dst: Destination file path
        preserve_metadata: Whether to preserve timestamps

    Returns:
        True if successful
    """
    try:
        # Create destination directory if needed
        os.makedirs(os.path.dirname(dst), exist_ok=True)

        # Copy file
        shutil.copy2(src, dst) if preserve_metadata else shutil.copy(src, dst)

        logging.info(f"Copied: {src} -> {dst}")
        return True
    except PermissionError:
        logging.error(f"Permission denied: Cannot copy {src} to {dst}")
        return False
    except OSError as e:
        logging.error(f"OS error copying {src} to {dst}: {e}")
        return False
    except Exception as e:
        logging.error(f"Unexpected error copying {src} to {dst}: {e}")
        return False


def safe_delete_file(file_path: str) -> bool:
    """
    Safely delete a file with error handling

    Args:
        file_path: Path to file to delete

    Returns:
        True if successful
    """
    try:
        if os.path.isfile(file_path):
            os.remove(file_path)
            logging.info(f"Deleted: {file_path}")
        elif os.path.isdir(file_path):
            shutil.rmtree(file_path)
            logging.info(f"Deleted directory: {file_path}")
        return True
    except PermissionError:
        logging.error(f"Permission denied: Cannot delete {file_path}")
        return False
    except Exception as e:
        logging.error(f"Error deleting {file_path}: {e}")
        return False


def matches_pattern(file_path: str, patterns: List[str]) -> bool:
    """
    Check if file path matches any of the given patterns

    Args:
        file_path: File path to check
        patterns: List of glob patterns

    Returns:
        True if matches any pattern
    """
    from fnmatch import fnmatch
    file_name = os.path.basename(file_path)
    return any(fnmatch(file_name, pattern) for pattern in patterns)


# ============================================================================
# Config Manager
# ============================================================================

class ConfigManager:
    """Manages saving and loading sync group configurations"""

    def __init__(self, config_file: str = "sync_config.json"):
        """
        Initialize config manager

        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file
        self.lock = threading.Lock()

    def save_configs(self, sync_groups: List['SyncGroup']) -> bool:
        """
        Save all sync group configurations to file

        Args:
            sync_groups: List of sync groups to save

        Returns:
            True if successful
        """
        try:
            with self.lock:
                configs = [sg.config.to_dict() for sg in sync_groups]
                with open(self.config_file, 'w') as f:
                    json.dump(configs, f, indent=2)
                logging.info(f"Saved {len(configs)} configurations")
                return True
        except Exception as e:
            logging.error(f"Error saving configurations: {e}")
            return False

    def load_configs(self) -> List[SyncGroupConfig]:
        """
        Load sync group configurations from file

        Returns:
            List of sync group configurations
        """
        try:
            if not os.path.exists(self.config_file):
                return []

            with self.lock:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                configs = [SyncGroupConfig.from_dict(cfg) for cfg in data]
                logging.info(f"Loaded {len(configs)} configurations")
                return configs
        except Exception as e:
            logging.error(f"Error loading configurations: {e}")
            return []


# ============================================================================
# Sync Engine
# ============================================================================

class SyncEngine:
    """Handles the actual file synchronization logic"""

    def __init__(self, config: SyncGroupConfig):
        """
        Initialize sync engine

        Args:
            config: Sync group configuration
        """
        self.config = config
        self.lock = threading.Lock()
        self.stats = {
            'files_synced': 0,
            'bytes_transferred': 0,
            'errors': 0,
            'last_sync': None
        }

    def should_sync_file(self, file_path: str) -> bool:
        """
        Check if file should be synced based on include/exclude patterns

        Args:
            file_path: Path to check

        Returns:
            True if file should be synced
        """
        # Check exclude patterns first
        if self.config.exclude_patterns:
            if matches_pattern(file_path, self.config.exclude_patterns):
                return False

        # Check include patterns
        if self.config.include_patterns:
            return matches_pattern(file_path, self.config.include_patterns)

        return True

    def get_relative_path(self, file_path: str, base_path: str) -> str:
        """
        Get relative path from base path

        Args:
            file_path: Full file path
            base_path: Base path

        Returns:
            Relative path
        """
        try:
            return os.path.relpath(file_path, base_path)
        except ValueError:
            # Different drives on Windows
            return os.path.basename(file_path)

    def sync_file_change(self, source_path: str, event_type: str) -> int:
        """
        Synchronize a file change to all other locations

        Args:
            source_path: Path where change occurred
            event_type: Type of change (created, modified, deleted, moved)

        Returns:
            Number of successful syncs
        """
        if not self.should_sync_file(source_path):
            logging.debug(f"Skipping {source_path} due to filters")
            return 0

        with self.lock:
            success_count = 0

            # Find which base path this file belongs to
            source_base = None
            for path in self.config.paths:
                if source_path.startswith(path):
                    source_base = path
                    break

            if not source_base:
                logging.warning(f"Could not find base path for {source_path}")
                return 0

            # Get relative path
            rel_path = self.get_relative_path(source_path, source_base)

            # Sync to all other paths
            for target_base in self.config.paths:
                if target_base == source_base:
                    continue

                target_path = os.path.join(target_base, rel_path)

                try:
                    if event_type in ['created', 'modified']:
                        if os.path.isfile(source_path):
                            # Check if already identical
                            if os.path.exists(target_path) and are_files_identical(source_path, target_path):
                                logging.debug(f"Files already identical: {source_path} and {target_path}")
                                continue

                            # Handle conflicts
                            if os.path.exists(target_path) and self.config.conflict_resolution == ConflictResolution.NEWEST_WINS.value:
                                source_mtime = os.path.getmtime(source_path)
                                target_mtime = os.path.getmtime(target_path)
                                if target_mtime > source_mtime:
                                    logging.info(f"Target is newer, skipping: {target_path}")
                                    continue

                            if safe_copy_file(source_path, target_path):
                                success_count += 1
                                self.stats['files_synced'] += 1
                                self.stats['bytes_transferred'] += os.path.getsize(source_path)
                            else:
                                self.stats['errors'] += 1

                        elif os.path.isdir(source_path):
                            os.makedirs(target_path, exist_ok=True)
                            success_count += 1

                    elif event_type == 'deleted':
                        if self.config.sync_deletions and os.path.exists(target_path):
                            if safe_delete_file(target_path):
                                success_count += 1
                                self.stats['files_synced'] += 1
                            else:
                                self.stats['errors'] += 1

                except Exception as e:
                    logging.error(f"Error syncing {source_path} to {target_path}: {e}")
                    self.stats['errors'] += 1

            if success_count > 0:
                self.stats['last_sync'] = datetime.now().isoformat()

            return success_count

    def initial_sync(self, callback: Optional[callable] = None) -> bool:
        """
        Perform initial synchronization of all paths

        Args:
            callback: Optional callback for progress updates

        Returns:
            True if successful
        """
        if not self.config.paths or len(self.config.paths) < 2:
            return False

        try:
            # Use first path as source
            source_base = self.config.paths[0]

            if not os.path.exists(source_base):
                logging.error(f"Source path does not exist: {source_base}")
                return False

            # Collect all files from source
            files_to_sync = []
            if os.path.isfile(source_base):
                files_to_sync.append(source_base)
            else:
                for root, dirs, files in os.walk(source_base):
                    for file in files:
                        file_path = os.path.join(root, file)
                        if self.should_sync_file(file_path):
                            files_to_sync.append(file_path)

            # Sync each file to other locations
            total_files = len(files_to_sync)
            for i, file_path in enumerate(files_to_sync):
                self.sync_file_change(file_path, 'created')
                if callback:
                    callback(i + 1, total_files)

            logging.info(f"Initial sync completed: {total_files} files")
            return True

        except Exception as e:
            logging.error(f"Error during initial sync: {e}")
            return False


# ============================================================================
# File Monitor
# ============================================================================

class SyncEventHandler(FileSystemEventHandler):
    """Handles file system events for synchronization"""

    def __init__(self, sync_group: 'SyncGroup'):
        """
        Initialize event handler

        Args:
            sync_group: Parent sync group
        """
        super().__init__()
        self.sync_group = sync_group
        self.last_events: Dict[str, float] = {}

    def should_process_event(self, event_path: str) -> bool:
        """
        Check if event should be processed (throttling)

        Args:
            event_path: Path of the event

        Returns:
            True if should process
        """
        now = time.time()
        last_time = self.last_events.get(event_path, 0)

        if now - last_time < self.sync_group.config.throttle_seconds:
            return False

        self.last_events[event_path] = now
        return True

    def on_created(self, event: FileSystemEvent):
        """Handle file/directory creation"""
        if not event.is_directory and self.should_process_event(event.src_path):
            logging.debug(f"Created: {event.src_path}")
            self.sync_group.queue_sync(event.src_path, 'created')

    def on_modified(self, event: FileSystemEvent):
        """Handle file/directory modification"""
        if not event.is_directory and self.should_process_event(event.src_path):
            logging.debug(f"Modified: {event.src_path}")
            self.sync_group.queue_sync(event.src_path, 'modified')

    def on_deleted(self, event: FileSystemEvent):
        """Handle file/directory deletion"""
        if self.should_process_event(event.src_path):
            logging.debug(f"Deleted: {event.src_path}")
            self.sync_group.queue_sync(event.src_path, 'deleted')

    def on_moved(self, event: FileSystemEvent):
        """Handle file/directory move/rename"""
        if hasattr(event, 'dest_path'):
            logging.debug(f"Moved: {event.src_path} -> {event.dest_path}")
            self.sync_group.queue_sync(event.src_path, 'deleted')
            self.sync_group.queue_sync(event.dest_path, 'created')


class FileMonitor:
    """Monitors file system changes using watchdog"""

    def __init__(self, sync_group: 'SyncGroup'):
        """
        Initialize file monitor

        Args:
            sync_group: Parent sync group
        """
        self.sync_group = sync_group
        self.observer = Observer()
        self.event_handler = SyncEventHandler(sync_group)
        self.watching = False

    def start(self) -> bool:
        """
        Start monitoring all paths

        Returns:
            True if started successfully
        """
        try:
            for path in self.sync_group.config.paths:
                if os.path.exists(path):
                    recursive = os.path.isdir(path)
                    self.observer.schedule(
                        self.event_handler,
                        path,
                        recursive=recursive
                    )
                    logging.info(f"Monitoring: {path} (recursive={recursive})")

            self.observer.start()
            self.watching = True
            return True

        except Exception as e:
            logging.error(f"Error starting file monitor: {e}")
            return False

    def stop(self):
        """Stop monitoring"""
        if self.watching:
            self.observer.stop()
            self.observer.join(timeout=5)
            self.watching = False
            logging.info("File monitoring stopped")


# ============================================================================
# Sync Group
# ============================================================================

class SyncGroup:
    """Manages a single sync group configuration and operation"""

    def __init__(self, config: SyncGroupConfig):
        """
        Initialize sync group

        Args:
            config: Sync group configuration
        """
        self.config = config
        self.engine = SyncEngine(config)
        self.monitor = FileMonitor(self)
        self.status = SyncStatus.STOPPED
        self.sync_queue: queue.Queue = queue.Queue()
        self.worker_thread: Optional[threading.Thread] = None
        self.running = False

    def queue_sync(self, file_path: str, event_type: str):
        """
        Queue a file change for synchronization

        Args:
            file_path: Path to file
            event_type: Type of event
        """
        self.sync_queue.put((file_path, event_type))

    def _worker(self):
        """Worker thread that processes sync queue"""
        while self.running:
            try:
                # Get item with timeout to allow checking running flag
                file_path, event_type = self.sync_queue.get(timeout=0.5)

                # Process sync
                self.engine.sync_file_change(file_path, event_type)

                self.sync_queue.task_done()

            except queue.Empty:
                continue
            except Exception as e:
                logging.error(f"Error in sync worker: {e}")

    def start(self, initial_sync: bool = True) -> bool:
        """
        Start the sync group

        Args:
            initial_sync: Whether to perform initial sync

        Returns:
            True if started successfully
        """
        if self.status == SyncStatus.ACTIVE:
            logging.warning(f"Sync group '{self.config.name}' already active")
            return False

        try:
            # Validate paths
            valid_paths = [p for p in self.config.paths if os.path.exists(p)]
            if len(valid_paths) < 2:
                raise ValueError("At least 2 valid paths required")

            # Perform initial sync if requested
            if initial_sync:
                logging.info(f"Performing initial sync for '{self.config.name}'")
                self.engine.initial_sync()

            # Start worker thread
            self.running = True
            self.worker_thread = threading.Thread(target=self._worker, daemon=True)
            self.worker_thread.start()

            # Start file monitoring
            if not self.monitor.start():
                raise RuntimeError("Failed to start file monitor")

            self.status = SyncStatus.ACTIVE
            logging.info(f"Sync group '{self.config.name}' started")
            return True

        except Exception as e:
            logging.error(f"Error starting sync group '{self.config.name}': {e}")
            self.status = SyncStatus.ERROR
            return False

    def pause(self):
        """Pause the sync group"""
        if self.status == SyncStatus.ACTIVE:
            self.monitor.stop()
            self.status = SyncStatus.PAUSED
            logging.info(f"Sync group '{self.config.name}' paused")

    def resume(self):
        """Resume the sync group"""
        if self.status == SyncStatus.PAUSED:
            self.monitor.start()
            self.status = SyncStatus.ACTIVE
            logging.info(f"Sync group '{self.config.name}' resumed")

    def stop(self):
        """Stop the sync group"""
        self.running = False
        self.monitor.stop()

        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=5)

        self.status = SyncStatus.STOPPED
        logging.info(f"Sync group '{self.config.name}' stopped")

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics for this sync group"""
        return {
            'name': self.config.name,
            'status': self.status.value,
            'paths': len(self.config.paths),
            **self.engine.stats
        }


# ============================================================================
# GUI Application
# ============================================================================

class SyncGroupFrame(ttk.LabelFrame):
    """GUI frame for displaying a single sync group"""

    def __init__(self, parent, sync_group: SyncGroup, on_delete: callable, on_pause_resume: callable):
        """
        Initialize sync group frame

        Args:
            parent: Parent widget
            sync_group: Sync group to display
            on_delete: Callback for delete action
            on_pause_resume: Callback for pause/resume action
        """
        super().__init__(parent, text=sync_group.config.name, padding=10)
        self.sync_group = sync_group
        self.on_delete = on_delete
        self.on_pause_resume = on_pause_resume

        self._create_widgets()

    def _create_widgets(self):
        """Create widgets for this frame"""
        # Status indicator
        status_frame = ttk.Frame(self)
        status_frame.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(status_frame, text="Status:", font=('TkDefaultFont', 9, 'bold')).pack(side=tk.LEFT)
        self.status_label = ttk.Label(status_frame, text=self.sync_group.status.value.upper())
        self.status_label.pack(side=tk.LEFT, padx=(5, 0))

        # Paths list
        paths_frame = ttk.Frame(self)
        paths_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))

        ttk.Label(paths_frame, text="Paths:", font=('TkDefaultFont', 9, 'bold')).pack(anchor=tk.W)

        paths_list = tk.Listbox(paths_frame, height=4)
        paths_list.pack(fill=tk.BOTH, expand=True)

        for path in self.sync_group.config.paths:
            paths_list.insert(tk.END, path)

        # Stats
        self.stats_label = ttk.Label(self, text="")
        self.stats_label.pack(fill=tk.X, pady=(0, 5))

        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X)

        self.pause_resume_btn = ttk.Button(
            button_frame,
            text="Pause" if self.sync_group.status == SyncStatus.ACTIVE else "Resume",
            command=lambda: self.on_pause_resume(self.sync_group)
        )
        self.pause_resume_btn.pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(
            button_frame,
            text="Delete",
            command=lambda: self.on_delete(self.sync_group)
        ).pack(side=tk.LEFT)

        self.update_display()

    def update_display(self):
        """Update the display with current stats"""
        stats = self.sync_group.get_stats()

        # Update status
        self.status_label.config(text=stats['status'].upper())

        # Update stats
        last_sync = stats.get('last_sync', 'Never')
        if last_sync and last_sync != 'Never':
            try:
                dt = datetime.fromisoformat(last_sync)
                last_sync = dt.strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass

        stats_text = (
            f"Files synced: {stats['files_synced']} | "
            f"Data: {stats['bytes_transferred'] / 1024 / 1024:.2f} MB | "
            f"Errors: {stats['errors']} | "
            f"Last sync: {last_sync}"
        )
        self.stats_label.config(text=stats_text)

        # Update button text
        if self.sync_group.status == SyncStatus.ACTIVE:
            self.pause_resume_btn.config(text="Pause")
        else:
            self.pause_resume_btn.config(text="Resume")


class AddSyncGroupDialog(tk.Toplevel):
    """Dialog for creating a new sync group"""

    def __init__(self, parent):
        """
        Initialize add sync group dialog

        Args:
            parent: Parent window
        """
        super().__init__(parent)
        self.title("Add Sync Group")
        self.geometry("600x500")
        self.resizable(True, True)

        self.result: Optional[SyncGroupConfig] = None
        self.paths: List[str] = []

        self._create_widgets()

        # Make modal
        self.transient(parent)
        self.grab_set()

    def _create_widgets(self):
        """Create dialog widgets"""
        # Main container
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Name
        ttk.Label(main_frame, text="Group Name:", font=('TkDefaultFont', 9, 'bold')).pack(anchor=tk.W)
        self.name_entry = ttk.Entry(main_frame)
        self.name_entry.pack(fill=tk.X, pady=(0, 10))

        # Paths
        ttk.Label(main_frame, text="Paths to Sync:", font=('TkDefaultFont', 9, 'bold')).pack(anchor=tk.W)

        paths_frame = ttk.Frame(main_frame)
        paths_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.paths_listbox = tk.Listbox(paths_frame)
        self.paths_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(paths_frame, orient=tk.VERTICAL, command=self.paths_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.paths_listbox.config(yscrollcommand=scrollbar.set)

        # Path buttons
        path_btn_frame = ttk.Frame(main_frame)
        path_btn_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(path_btn_frame, text="Add File", command=self._add_file).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(path_btn_frame, text="Add Folder", command=self._add_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(path_btn_frame, text="Remove Selected", command=self._remove_path).pack(side=tk.LEFT)

        # Options frame
        options_frame = ttk.LabelFrame(main_frame, text="Options", padding=5)
        options_frame.pack(fill=tk.X, pady=(0, 10))

        # Sync mode
        mode_frame = ttk.Frame(options_frame)
        mode_frame.pack(fill=tk.X, pady=2)
        ttk.Label(mode_frame, text="Sync Mode:").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value=SyncMode.BIDIRECTIONAL.value)
        ttk.Radiobutton(mode_frame, text="Bidirectional", variable=self.mode_var, value=SyncMode.BIDIRECTIONAL.value).pack(side=tk.LEFT, padx=5)

        # Sync deletions
        self.sync_deletions_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Sync deletions", variable=self.sync_deletions_var).pack(anchor=tk.W, pady=2)

        # Exclude patterns
        exclude_frame = ttk.Frame(options_frame)
        exclude_frame.pack(fill=tk.X, pady=2)
        ttk.Label(exclude_frame, text="Exclude patterns (comma-separated):").pack(anchor=tk.W)
        self.exclude_entry = ttk.Entry(exclude_frame)
        self.exclude_entry.pack(fill=tk.X)
        self.exclude_entry.insert(0, "*.tmp,*.log,~*")

        # Action buttons
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X)

        ttk.Button(action_frame, text="Create", command=self._on_create).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(action_frame, text="Cancel", command=self.destroy).pack(side=tk.RIGHT)

    def _add_file(self):
        """Add file(s) to paths"""
        files = filedialog.askopenfilenames(parent=self, title="Select Files to Sync")
        for file in files:
            if file and file not in self.paths:
                self.paths.append(file)
                self.paths_listbox.insert(tk.END, file)

    def _add_folder(self):
        """Add folder to paths"""
        folder = filedialog.askdirectory(parent=self, title="Select Folder to Sync")
        if folder and folder not in self.paths:
            self.paths.append(folder)
            self.paths_listbox.insert(tk.END, folder)

    def _remove_path(self):
        """Remove selected path"""
        selection = self.paths_listbox.curselection()
        if selection:
            index = selection[0]
            self.paths_listbox.delete(index)
            del self.paths[index]

    def _on_create(self):
        """Handle create button"""
        name = self.name_entry.get().strip()

        if not name:
            messagebox.showerror("Error", "Please enter a group name", parent=self)
            return

        if len(self.paths) < 2:
            messagebox.showerror("Error", "Please select at least 2 paths", parent=self)
            return

        # Parse exclude patterns
        exclude_text = self.exclude_entry.get().strip()
        exclude_patterns = [p.strip() for p in exclude_text.split(',') if p.strip()]

        # Create config
        self.result = SyncGroupConfig(
            name=name,
            paths=self.paths.copy(),
            mode=self.mode_var.get(),
            sync_deletions=self.sync_deletions_var.get(),
            exclude_patterns=exclude_patterns
        )

        self.destroy()


class FileSyncApp(tk.Tk):
    """Main application window"""

    def __init__(self):
        """Initialize the application"""
        super().__init__()

        self.title("File Sync Tool")
        self.geometry("900x700")

        # Data
        self.sync_groups: List[SyncGroup] = []
        self.config_manager = ConfigManager()
        self.group_frames: Dict[SyncGroup, SyncGroupFrame] = {}

        # Setup logging
        self._setup_logging()

        # Create GUI
        self._create_menu()
        self._create_widgets()

        # Load saved configs
        self._load_configs()

        # Start update loop
        self._update_loop()

        # Setup system tray
        self.tray_icon = None
        if TRAY_AVAILABLE:
            self._setup_tray()

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('file_sync.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )

    def _create_menu(self):
        """Create menu bar"""
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Add Sync Group", command=self._add_sync_group, accelerator="Ctrl+N")
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_closing, accelerator="Ctrl+Q")

        # Actions menu
        actions_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Actions", menu=actions_menu)
        actions_menu.add_command(label="Pause All", command=self._pause_all)
        actions_menu.add_command(label="Resume All", command=self._resume_all)
        actions_menu.add_command(label="Stop All", command=self._stop_all)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Show Logs", command=self._show_logs)

        # Keyboard shortcuts
        self.bind('<Control-n>', lambda e: self._add_sync_group())
        self.bind('<Control-q>', lambda e: self._on_closing())

    def _create_widgets(self):
        """Create main widgets"""
        # Toolbar
        toolbar = ttk.Frame(self, padding=5)
        toolbar.pack(fill=tk.X)

        ttk.Button(toolbar, text="Add Sync Group", command=self._add_sync_group).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Pause All", command=self._pause_all).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Resume All", command=self._resume_all).pack(side=tk.LEFT, padx=2)

        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X)

        # Main content area with scrollbar
        content_frame = ttk.Frame(self)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Canvas with scrollbar
        canvas = tk.Canvas(content_frame)
        scrollbar = ttk.Scrollbar(content_frame, orient=tk.VERTICAL, command=canvas.yview)

        self.scrollable_frame = ttk.Frame(canvas)
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Empty state label
        self.empty_label = ttk.Label(
            self.scrollable_frame,
            text="No sync groups yet. Click 'Add Sync Group' to create one.",
            font=('TkDefaultFont', 10)
        )
        self.empty_label.pack(pady=50)

        # Status bar
        self.status_bar = ttk.Label(self, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _setup_tray(self):
        """Setup system tray icon"""
        try:
            # Create icon image
            image = Image.new('RGB', (64, 64), color='blue')
            draw = ImageDraw.Draw(image)
            draw.rectangle([16, 16, 48, 48], fill='white')

            # Create menu
            menu = pystray.Menu(
                pystray.MenuItem('Show', self._show_window),
                pystray.MenuItem('Exit', self._quit_app)
            )

            self.tray_icon = pystray.Icon("file_sync", image, "File Sync Tool", menu)

            # Run in separate thread
            threading.Thread(target=self.tray_icon.run, daemon=True).start()
        except Exception as e:
            logging.error(f"Error setting up system tray: {e}")

    def _show_window(self):
        """Show main window"""
        self.deiconify()
        self.lift()

    def _quit_app(self):
        """Quit application"""
        self._on_closing()

    def _load_configs(self):
        """Load saved configurations"""
        configs = self.config_manager.load_configs()
        for config in configs:
            sync_group = SyncGroup(config)
            self.sync_groups.append(sync_group)
            self._add_group_frame(sync_group)
            # Auto-start the group
            sync_group.start(initial_sync=False)

        self._update_empty_state()

    def _save_configs(self):
        """Save current configurations"""
        self.config_manager.save_configs(self.sync_groups)

    def _add_sync_group(self):
        """Show dialog to add new sync group"""
        dialog = AddSyncGroupDialog(self)
        self.wait_window(dialog)

        if dialog.result:
            # Create sync group
            sync_group = SyncGroup(dialog.result)
            self.sync_groups.append(sync_group)

            # Add to GUI
            self._add_group_frame(sync_group)

            # Start sync
            if sync_group.start():
                self.status_bar.config(text=f"Started sync group: {sync_group.config.name}")
            else:
                messagebox.showerror("Error", f"Failed to start sync group: {sync_group.config.name}")

            # Save config
            self._save_configs()
            self._update_empty_state()

    def _add_group_frame(self, sync_group: SyncGroup):
        """Add GUI frame for sync group"""
        frame = SyncGroupFrame(
            self.scrollable_frame,
            sync_group,
            self._delete_group,
            self._pause_resume_group
        )
        frame.pack(fill=tk.X, padx=5, pady=5)
        self.group_frames[sync_group] = frame

    def _delete_group(self, sync_group: SyncGroup):
        """Delete a sync group"""
        if messagebox.askyesno("Confirm Delete", f"Delete sync group '{sync_group.config.name}'?"):
            # Stop and remove
            sync_group.stop()

            # Remove from GUI
            if sync_group in self.group_frames:
                self.group_frames[sync_group].destroy()
                del self.group_frames[sync_group]

            # Remove from list
            self.sync_groups.remove(sync_group)

            # Save config
            self._save_configs()
            self._update_empty_state()

            self.status_bar.config(text=f"Deleted sync group: {sync_group.config.name}")

    def _pause_resume_group(self, sync_group: SyncGroup):
        """Pause or resume a sync group"""
        if sync_group.status == SyncStatus.ACTIVE:
            sync_group.pause()
            self.status_bar.config(text=f"Paused: {sync_group.config.name}")
        elif sync_group.status == SyncStatus.PAUSED:
            sync_group.resume()
            self.status_bar.config(text=f"Resumed: {sync_group.config.name}")

    def _pause_all(self):
        """Pause all active sync groups"""
        for sg in self.sync_groups:
            if sg.status == SyncStatus.ACTIVE:
                sg.pause()
        self.status_bar.config(text="All sync groups paused")

    def _resume_all(self):
        """Resume all paused sync groups"""
        for sg in self.sync_groups:
            if sg.status == SyncStatus.PAUSED:
                sg.resume()
        self.status_bar.config(text="All sync groups resumed")

    def _stop_all(self):
        """Stop all sync groups"""
        for sg in self.sync_groups:
            sg.stop()
        self.status_bar.config(text="All sync groups stopped")

    def _show_logs(self):
        """Show log viewer window"""
        log_window = tk.Toplevel(self)
        log_window.title("Logs")
        log_window.geometry("800x600")

        text = scrolledtext.ScrolledText(log_window, wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Load log file
        try:
            with open('file_sync.log', 'r') as f:
                text.insert(tk.END, f.read())
            text.see(tk.END)
        except Exception as e:
            text.insert(tk.END, f"Error loading logs: {e}")

    def _update_empty_state(self):
        """Update empty state label visibility"""
        if self.sync_groups:
            self.empty_label.pack_forget()
        else:
            self.empty_label.pack(pady=50)

    def _update_loop(self):
        """Periodic update loop for GUI"""
        # Update all group frames
        for sync_group, frame in self.group_frames.items():
            frame.update_display()

        # Schedule next update
        self.after(1000, self._update_loop)

    def _on_closing(self):
        """Handle window close event"""
        if messagebox.askokcancel("Quit", "Stop all sync groups and quit?"):
            # Stop all groups
            for sg in self.sync_groups:
                sg.stop()

            # Save configs
            self._save_configs()

            # Stop tray icon
            if self.tray_icon:
                self.tray_icon.stop()

            # Destroy window
            self.destroy()


# ============================================================================
# Main Entry Point
# ============================================================================

def main():
    """Main entry point"""
    app = FileSyncApp()
    app.mainloop()


if __name__ == "__main__":
    main()
