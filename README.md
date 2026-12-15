# fdf-to-txt

A lightweight, zero-dependency Windows CLI tool to convert Adobe Acrobat comment exports (`.fdf`) into clean, readable plain text (`.txt`) grouped by page.

## Features

- **Zero external dependencies:** Uses only the Python 3 standard library.
- **Full PDF string decoding:** Handles nested parentheses, octal escapes, line continuations, and UTF-16BE encoded strings (accents, symbols, emojis).
- **Clean chronological grouping:** Sorts annotations by page number and preserves author, timestamp, and annotation type metadata.
- **Native Windows CLI integration:** Includes a `.bat` wrapper and one-click `PATH` installer.

## Requirements

- Windows 10 / 11
- [Python 3.10+](https://www.python.org/downloads/)

## Installation

1. Clone or download this repository to a permanent folder (e.g., `C:\Tools\fdf-to-txt`):
   ```cmd
   git clone [https://github.com/guillermogbdev/fdf-to-txt.git](https://github.com/guillermogbdev/fdf-to-txt.git)
   ```
2. Run **`install.bat`** (double-click or run from Command Prompt) to register the folder in your User `PATH` *(note: if you move the folder later, run `install.bat` again)*.

3. Open a new terminal window (`cmd`, PowerShell, or Windows Terminal).

*(Alternatively, add the cloned folder to your Windows `PATH` environment variable manually.)*

## Usage

Export your comments from Adobe Acrobat Reader/Pro (`Comments` -> `...` -> `Export All To Data File...` -> `.fdf`), then run:

```cmd
fdf2txt annotations.fdf
```

This creates `annotations.txt` in your current working directory. You can also specify a custom output path:
```cmd
fdf2txt annotations.fdf notes_summary.txt
```

### Example Output

```text
========== Page 1 ==========

[Guillermo - 15/12/2026 14:30] (Highlight)
Key definition for the upcoming section.

[Guillermo - 15/12/2026 14:32] (Text)
Review the boundary conditions on this formula.
```

## License

MIT