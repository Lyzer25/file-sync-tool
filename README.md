<div align="center">

# 🔄 File Sync Tool

### Real-time Bidirectional File Synchronization with GUI

[![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)](https://github.com)

*A comprehensive Python-based file synchronization tool with a graphical user interface that provides real-time bidirectional syncing between multiple files and directories.*

[Features](#-features) • [Installation](#-installation) • [Usage](#-usage) • [Examples](#-examples) • [Documentation](#-documentation)

</div>

---

## ✨ Features

<table>
<tr>
<td width="50%">

### 🚀 Core Functionality
- ⚡ **Real-time bidirectional sync** between multiple locations
- 📁 **Multiple sync groups** running simultaneously
- 🔀 **Mix files & directories** in same sync group
- 🌳 **Recursive directory monitoring** with nested support
- 🎯 **Intelligent conflict resolution** (newest wins)
- 🔐 **File integrity verification** using MD5 checksums
- 💾 **Persistent configuration** saved to JSON

</td>
<td width="50%">

### 🎨 GUI Interface
- 🖥️ Clean, intuitive tkinter-based interface
- 📊 Live status indicators per sync group
- 📈 Real-time statistics & monitoring
- ➕ Easy path management (add/remove)
- ⏯️ Pause/Resume/Delete controls
- 🔔 System tray integration (optional)
- 📝 Built-in log viewer

</td>
</tr>
</table>

### 🛠️ Advanced Options

- **Sync modes**: Bidirectional, mirror (one-way), or backup
- **File filters**: Include/exclude patterns (e.g., `*.txt`, ignore `*.tmp`)
- **Conflict resolution**: Automatic (newest wins) or manual prompt
- **Sync throttling**: Prevent rapid successive syncs
- **Deletion control**: Option to sync deletions or not
- **Initial sync**: Automatic synchronization when starting a group

### ⚡ Performance & Reliability

- ✅ Efficient file comparison using checksums
- ✅ Non-blocking operations (responsive GUI)
- ✅ Queue-based sync processing
- ✅ Comprehensive error handling and logging
- ✅ Minimal resource usage when idle

---

## 📦 Installation

### Prerequisites
- **Python 3.8+** ([Download here](https://www.python.org/downloads/))
- **pip** package manager

### Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/file-sync-tool.git
cd file-sync-tool

# Install dependencies
pip install -r requirements.txt

# Run the application
python file_sync_tool.py
```

### Dependencies

```
watchdog==4.0.0    # File system event monitoring
pystray==0.19.5    # System tray integration (optional)
Pillow==10.2.0     # Image handling for tray icon (optional)
```

---

## 🚀 Usage

### Starting the Application

```bash
python file_sync_tool.py
```

### Creating Your First Sync Group

1. **Click** the **"Add Sync Group"** button
2. **Enter** a descriptive name for your sync group
3. **Add paths** to synchronize:
   - 📄 **Add File** - Select individual files
   - 📁 **Add Folder** - Select directories
   - Mix files and folders in the same group
   - Minimum: 2 paths | Maximum: Unlimited
4. **Configure options**:
   - 🔄 **Sync Mode**: Bidirectional (default)
   - 🗑️ **Sync deletions**: Propagate file deletions
   - 🚫 **Exclude patterns**: `*.tmp,*.log,~*` (comma-separated)
5. **Click "Create"** to start syncing immediately!

### Managing Sync Groups

Each sync group displays:

| Component | Description |
|-----------|-------------|
| 📊 **Status** | Active, Paused, Error, or Stopped |
| 📂 **Paths** | All locations being synchronized |
| 📈 **Statistics** | Files synced, data transferred, errors, last sync time |
| 🎛️ **Controls** | Pause/Resume and Delete buttons |

### Menu Options

<table>
<tr><th>Menu</th><th>Action</th><th>Shortcut</th></tr>
<tr><td rowspan="2"><b>File</b></td><td>Add Sync Group</td><td><code>Ctrl+N</code></td></tr>
<tr><td>Exit</td><td><code>Ctrl+Q</code></td></tr>
<tr><td rowspan="3"><b>Actions</b></td><td>Pause All</td><td>-</td></tr>
<tr><td>Resume All</td><td>-</td></tr>
<tr><td>Stop All</td><td>-</td></tr>
<tr><td><b>View</b></td><td>Show Logs</td><td>-</td></tr>
</table>

---

## 💡 Examples

### Example 1: Project Synchronization

Sync your project folder across multiple devices:

```
📁 Desktop      → C:\Users\YourName\Desktop\MyProject
📁 Laptop       → D:\Work\MyProject
📁 External     → E:\Backup\MyProject
```

✨ **Any change in any location syncs to all others instantly!**

### Example 2: Document Backup with Filters

Keep important documents synchronized with selective filtering:

```
📁 Main         → C:\Documents\Important
📁 Backup       → D:\Backup\Important
📁 Cloud        → C:\Users\YourName\OneDrive\Important

🚫 Exclude: *.tmp,~*,*.lock
```

### Example 3: Configuration File Sync

Sync specific configuration files across multiple locations:

```
📄 Config 1     → C:\Projects\config.ini
📄 Config 2     → D:\Work\config.ini
📄 Config 3     → E:\Backup\config.ini
```

Perfect for keeping configuration files in sync across environments!

---

## 🏗️ How It Works

### Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    File Sync Tool                        │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  SyncGroup  │  │  SyncEngine  │  │ FileMonitor  │  │
│  │             │  │              │  │              │  │
│  │ Manages     │→ │ Performs     │→ │ Detects      │  │
│  │ Config      │  │ Sync Logic   │  │ Changes      │  │
│  └─────────────┘  └──────────────┘  └──────────────┘  │
│         ↓                 ↓                  ↑          │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ConfigManager│  │     GUI      │  │   Watchdog   │  │
│  │ Save/Load   │  │  Interface   │  │   Library    │  │
│  └─────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Synchronization Process

```
1. 👁️  File Change Detection
   └─→ Watchdog monitors all paths for changes

2. 📋 Event Queuing
   └─→ Changes queued to prevent system overload

3. 🔄 Change Propagation (Location A changes)
   ├─→ Calculate MD5 hash for integrity
   ├─→ Copy to locations B, C, D...
   ├─→ Preserve timestamps & metadata
   └─→ Skip if files already identical

4. ⚖️  Conflict Resolution
   ├─→ Compare timestamps
   └─→ Keep newest version (default)
```

### File Comparison Strategy

```
Step 1: Quick size check ────→ Different? ────→ Sync needed
          │
          └─→ Same size? ────→ MD5 hash check ────→ Different? ────→ Sync needed
                                     │
                                     └─→ Same hash? ────→ Skip (identical)
```

---

## ⚙️ Configuration

### Configuration File (`sync_config.json`)

Automatically saved in the application directory:

```json
{
  "name": "My Project Sync",
  "paths": [
    "C:\\Projects\\MyApp",
    "D:\\Backup\\MyApp"
  ],
  "mode": "bidirectional",
  "exclude_patterns": ["*.tmp", "*.log", "~*"],
  "sync_deletions": true,
  "throttle_seconds": 0.5
}
```

### Log File (`file_sync.log`)

All operations logged with timestamps:

- 📘 **INFO**: Normal operations
- ⚠️ **WARNING**: Non-critical issues
- ❌ **ERROR**: Failed operations

---

## 🔧 Advanced Features

### System Tray Integration

When `pystray` and `Pillow` are installed:
- 🔵 System tray icon appears
- 👁️ Click "Show" to display main window
- ❌ Click "Exit" to quit application
- 💼 Minimize to tray for background operation

### File Filter Patterns

| Pattern | Description | Example |
|---------|-------------|---------|
| `*.txt` | Only text files | `document.txt` ✅ |
| `*.log` | Log files | `app.log` 🚫 |
| `~*` | Temp files (Office) | `~$document.docx` 🚫 |
| `*.tmp` | Temporary files | `cache.tmp` 🚫 |
| `.DS_Store` | macOS metadata | `.DS_Store` 🚫 |

**Combine multiple patterns**: `*.tmp,*.log,~*,.DS_Store`

### Sync Throttling

Default: **0.5 seconds**

Prevents rapid successive syncs, useful for:
- Applications writing files multiple times
- Large file copy operations
- Preventing sync loops

---

## 🐛 Troubleshooting

<details>
<summary><b>❌ "Permission denied" Errors</b></summary>

**Cause**: Insufficient permissions to read/write files

**Solutions**:
- Run as administrator (Windows)
- Check file/folder permissions
- Ensure files aren't locked by other applications

</details>

<details>
<summary><b>⚠️ Sync Group Won't Start</b></summary>

**Cause**: Less than 2 valid paths

**Solutions**:
- Verify all paths exist
- Check for typos in path names
- Ensure at least 2 paths are valid

</details>

<details>
<summary><b>🔥 High CPU Usage</b></summary>

**Cause**: Syncing very large files or many files simultaneously

**Solutions**:
- Increase `throttle_seconds` in configuration
- Exclude unnecessary files (logs, temp files)
- Pause syncing during intensive operations

</details>

<details>
<summary><b>🔄 Sync Loops</b></summary>

**Cause**: Files trigger mutual updates

**Solutions**:
- Increase `throttle_seconds`
- Check for apps modifying files automatically
- Review logs to identify problematic files

</details>

---

## 📊 Technical Details

### Performance Characteristics

| Metric | Value |
|--------|-------|
| ⚡ Startup time | Instant (no initial scan) |
| 👁️ Change detection | Real-time (< 1 second) |
| 🧮 File comparison | O(1) size, O(n) hash |
| 💾 Memory usage | < 50 MB typical |
| 🔋 CPU usage | Idle when no changes |

### Threading Model

- 🧵 **Main thread**: GUI interface
- 🧵 **Worker threads**: Per sync group processing
- 🧵 **Observer threads**: File system monitoring
- ✅ All threads properly managed and cleaned up

### Limitations

| Limitation | Details |
|------------|---------|
| 🌐 Network drives | May have slower performance |
| 📦 Very large files | Hash calculation slow (> 1 GB) |
| 🔗 Symlinks | Not followed by default |
| 🔒 File locking | Cannot sync locked files |

---

## 🏆 Best Practices

1. 🚫 **Use exclude patterns** to avoid syncing temporary files
2. 🧪 **Test with small folders** first before large directories
3. 💾 **Keep backups** of important data before first sync
4. 📝 **Monitor logs** when troubleshooting issues
5. 🏷️ **Use descriptive names** for sync groups
6. ⛔ **Avoid circular references** (don't sync folder to its subfolder)

---

## 📁 Code Structure

```
file_sync_tool.py (1,200+ lines)
├── 📦 Enums and Data Classes
│   ├── SyncMode
│   ├── ConflictResolution
│   ├── SyncStatus
│   └── SyncGroupConfig
│
├── 🛠️ Utility Functions
│   ├── calculate_file_hash()
│   ├── are_files_identical()
│   ├── safe_copy_file()
│   ├── safe_delete_file()
│   └── matches_pattern()
│
├── 💾 ConfigManager
│   ├── save_configs()
│   └── load_configs()
│
├── ⚙️ SyncEngine
│   ├── should_sync_file()
│   ├── sync_file_change()
│   └── initial_sync()
│
├── 👁️ FileMonitor
│   ├── SyncEventHandler
│   ├── start()
│   └── stop()
│
├── 🔄 SyncGroup
│   ├── queue_sync()
│   ├── start()
│   ├── pause()
│   ├── resume()
│   └── stop()
│
└── 🎨 GUI Components
    ├── SyncGroupFrame
    ├── AddSyncGroupDialog
    └── FileSyncApp
```

---

## 🚀 Future Enhancements

Potential improvements for future versions:

- [ ] Manual conflict resolution dialog
- [ ] Dry run mode to preview changes
- [ ] Network/cloud storage support
- [ ] File versioning and history
- [ ] Bandwidth throttling
- [ ] Schedule-based syncing
- [ ] Email notifications for errors
- [ ] Web-based remote management
- [ ] Multi-language support
- [ ] Dark mode theme

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📧 Support

For issues, questions, or contributions:
- 📝 Check the log files (`file_sync.log`)
- 🐛 Open an issue on GitHub
- 💬 Review existing documentation

---

## 🙏 Credits

Built with ❤️ using:

- [Python 3](https://www.python.org/) - Programming language
- [tkinter](https://docs.python.org/3/library/tkinter.html) - GUI framework
- [watchdog](https://github.com/gorakhargosh/watchdog) - File system monitoring
- [pystray](https://github.com/moses-palmer/pystray) - System tray integration
- [Pillow](https://python-pillow.org/) - Image handling

---

<div align="center">

### ⭐ Star this repository if you find it useful!

**Made with 🐍 Python**

[Report Bug](https://github.com/yourusername/file-sync-tool/issues) • [Request Feature](https://github.com/yourusername/file-sync-tool/issues)

</div>
