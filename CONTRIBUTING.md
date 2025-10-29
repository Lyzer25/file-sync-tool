# Contributing to File Sync Tool

First off, thank you for considering contributing to File Sync Tool! It's people like you that make this tool better for everyone.

## Code of Conduct

By participating in this project, you are expected to uphold a respectful and collaborative environment.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues to avoid duplicates. When creating a bug report, include:

- **Clear title and description**
- **Steps to reproduce** the behavior
- **Expected vs actual behavior**
- **Screenshots** if applicable
- **Environment details** (OS, Python version)
- **Log files** (`file_sync.log`)

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, include:

- **Clear use case** - Why is this enhancement needed?
- **Detailed description** of the proposed functionality
- **Examples** of how it would work
- **Alternative solutions** you've considered

### Pull Requests

1. **Fork the repository** and create your branch from `main`
2. **Make your changes** following our coding standards
3. **Test your changes** thoroughly
4. **Update documentation** if needed
5. **Commit with clear messages**
6. **Submit a pull request**

## Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/file-sync-tool.git
cd file-sync-tool

# Install dependencies
pip install -r requirements.txt

# Run the application
python file_sync_tool.py
```

## Coding Standards

### Python Style Guide

- Follow **PEP 8** style guidelines
- Use **type hints** for function parameters and return values
- Write **docstrings** for all functions and classes
- Keep functions **focused and small**
- Use **meaningful variable names**

### Example:

```python
def calculate_file_hash(file_path: str, chunk_size: int = 8192) -> Optional[str]:
    """
    Calculate MD5 hash of a file efficiently

    Args:
        file_path: Path to the file
        chunk_size: Size of chunks to read

    Returns:
        MD5 hash string or None if error
    """
    # Implementation here
```

### Code Organization

- Keep related functionality together
- Use data classes for configuration
- Separate GUI logic from business logic
- Use threading properly with locks
- Handle errors gracefully

## Testing

Before submitting:

1. **Test basic functionality**:
   - Create sync group with 2-3 paths
   - Add/remove files in each location
   - Verify syncing works correctly
   - Test pause/resume/delete

2. **Test edge cases**:
   - Empty directories
   - Large files (> 100 MB)
   - Many files (> 1000)
   - Permission errors
   - Network drives (if applicable)

3. **Test error handling**:
   - Missing paths
   - Locked files
   - Disk full scenarios

## Commit Messages

Use clear and meaningful commit messages:

```bash
# Good
git commit -m "Add support for symbolic links in sync groups"
git commit -m "Fix permission error when syncing locked files"
git commit -m "Update README with macOS installation instructions"

# Bad
git commit -m "Fix bug"
git commit -m "Update"
git commit -m "Changes"
```

## Documentation

- Update README.md for new features
- Add docstrings to new functions
- Include code comments for complex logic
- Update CHANGELOG.md (if exists)

## Project Structure

```
file-sync-tool/
├── file_sync_tool.py      # Main application
├── requirements.txt        # Dependencies
├── README.md              # Documentation
├── LICENSE                # MIT License
├── .gitignore            # Git ignore rules
└── CONTRIBUTING.md       # This file
```

## Areas for Contribution

Here are some areas where contributions would be especially welcome:

### Features
- [ ] Manual conflict resolution dialog
- [ ] Dry run mode
- [ ] Network/cloud storage support
- [ ] File versioning
- [ ] Bandwidth throttling
- [ ] Schedule-based syncing
- [ ] Multi-language support
- [ ] Dark mode theme

### Improvements
- [ ] Unit tests
- [ ] Performance optimizations
- [ ] Better error messages
- [ ] macOS/Linux specific features
- [ ] Documentation improvements
- [ ] UI/UX enhancements

### Bug Fixes
- Check the issues page for known bugs

## Questions?

Feel free to open an issue with the "question" label if you have any questions about contributing.

## Recognition

Contributors will be recognized in the README and release notes.

Thank you for contributing! 🎉
