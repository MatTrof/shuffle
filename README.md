# Shuffle

> File organizer with a GUI, a TUI, a command console, and a system tray.
> Deduplicates by SHA-256, sorts by extension / date / size / alphabet,
> and lets you edit every sorting rule with your own extensions.

**Languages:** English · Русский — auto-detected, switchable in-app.

**Other languages:** [Русский](READMERU.md)

---

## Features

- **GUI** (customtkinter) — dark theme, progress bar with ETA, per-category summary, in-window dialogs
- **TUI** (`--tty`) — full curses interface, same core logic
- **Command console** — 30+ commands, Tab completion, ↑/↓ history, `Ctrl+Shift+P` palette, `&&`/`||` chaining
- **System tray** — Hide button, tray menu with Show / Hide / Watch / Quit
- **Watch mode** — auto-sort new files as they arrive (polls every 2 s)
- **Deduplication** — SHA-256 content hash → `Duplicates/`
- **Rule editor** — add/delete categories, edit extensions, 6 built-in templates
- **800+ extensions** across 15 default categories
- **Strategies** — `ext`, `date`, `size`, `alpha`
- **Selective sorting** — `--only Images,Code`, `--skip Archives`
- **Ignore patterns** — glob-based (`node_modules`, `*.tmp`)
- **Multi-level undo** — `.sorter_history.json`, `:undo 3`
- **Profiles & favorites** — snapshot rule sets, pin directories
- **Persistence** — everything in `~/.shuffle_config.json`

---

## Installation

### Arch Linux

```bash
git clone https://github.com/<you>/shuffle.git
cd shuffle

python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt

# Recommended for a working tray
sudo pacman -S python-gobject libappindicator-gtk3 gtk3
```

`--system-site-packages` is important — `gi` (PyGObject) can't be pip-installed.

### Debian / Ubuntu

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo apt install python3-gi gir1.2-appindicator3-0.1 gtk3
```

### Fedora

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo dnf install python3-gobject libappindicator-gtk3 gtk3
```

### macOS / Windows

```bash
python3 -m venv .venv
source .venv/bin/activate    # or: .venv\Scripts\activate
pip install -r requirements.txt
```

macOS tray support via `pystray` is limited; app works without it. Windows tray works out of the box.

---

## Usage

### GUI

```bash
python shuffle.py
```

1. **Sandbox** for 100 test files (≈10% duplicates), or **Browse** for your folder
2. Optionally **Rules** to customize what goes where
3. **Execute Sort** (or `Ctrl+Enter`) — preview dialog shows breakdown first
4. After completion, dialog offers to open the folder

### TUI

```bash
python shuffle.py --tty
```

| Key | Action | Key | Action |
|---|---|---|---|
| `B` | Enter path | `S` | Start sort |
| `G` | Generate sandbox | `U` | Undo |
| `C` | Command entry | `L` | Language |
| `R` | Recursive | `Q` | Quit |
| `D` | Dedupe | `P` | Dry-run |

### Command console

The bottom input in GUI is a mini shell. `:` prefix optional.

- `Tab` completes commands, paths, categories
- `↑`/`↓` walks history
- `Ctrl+Shift+P` opens palette (fuzzy search)
- `Ctrl+R` opens searchable history
- `&&` / `||` chain commands

Example:

```
:cd ~/Downloads
:plan
:sort --dry --yes
:sort --only Images,Documents --yes
:stats -r
:undo
```

---

## Command reference

### Sorting

| Command | Description |
|---|---|
| `sort` | Sort current directory (confirm dialog) |
| `sort --yes` | Skip confirmation |
| `sort --dry` | Preview only |
| `sort --recursive` | Include subfolders |
| `sort --only A,B` | Sort only these categories |
| `sort --skip C` | Exclude these categories |
| `sort --strategy ext\|date\|size\|alpha` | Override strategy |
| `sort --dedupe` / `--no-dedupe` | Override dedupe |
| `plan` | Show sort tree without running |
| `cancel` | Abort running sort |

### Navigation

| Command | Description |
|---|---|
| `cd <path>` | Change directory |
| `cd` | Print current directory |
| `ls [path]` | List files with sizes |
| `open` | Open current directory |

### Rules

| Command | Description |
|---|---|
| `rules` / `rules list` | Table of categories |
| `rules show Images` | Full extension list |
| `rules add Images .raw .cr3` | Add extensions |
| `rules remove Images .jpe` | Remove extensions |
| `rules new Custom` | Create empty category |
| `rules del Custom` | Delete category |
| `rules reset` | Restore defaults |
| `rules tpl Developer` | Load template |
| `match .foo` | Which category does `.foo` map to? |

### Info & undo

| Command | Description |
|---|---|
| `stats` | File count, size, breakdown, top 5 largest |
| `stats -r` | Recursive stats |
| `history` | Operation history |
| `history clear` | Delete rollback log |
| `undo` / `undo 3` | Undo last N operations |
| `config` | Print path to config file |

### Preferences

| Command | Description |
|---|---|
| `lang en` / `lang ru` | Change language |
| `strategy <name>` | Persistent default strategy |
| `ignore add <glob>` | Add ignore pattern |
| `ignore rm <glob>` | Remove pattern |
| `ignore list` / `ignore clear` | List / clear |
| `watch on` / `watch off` | Start / stop watching |
| `fav add <n> <p>` | Save named path |
| `fav go <n>` | Jump to it |
| `fav list` / `fav rm <n>` | List / remove |
| `profile save <n>` | Snapshot rules + options |
| `profile load <n>` | Restore them |
| `profile list` / `profile delete <n>` | List / delete |
| `help` / `?` | Show shortcuts and all commands |
| `clear` | Clear the output panel |
| `export` | Save log to file |
| `hide` | Hide to tray |
| `quit` / `exit` | Exit |

---

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl+O` | Browse for folder |
| `Ctrl+Enter` | Execute sort |
| `Ctrl+Z` | Undo last sort |
| `Ctrl+.` | Cancel running sort |
| `Ctrl+L` | Focus command entry |
| `Ctrl+Shift+P` | Command palette |
| `Ctrl+R` | Searchable command history |
| `F1` | Help |
| `Tab` | Autocomplete |
| `↑` / `↓` | Command history |
| `Esc` | Close dialog / clear entry |

---

## Configuration

Stored at `~/.shuffle_config.json`. Delete to reset.

```json
{
  "language": "en",
  "last_directory": "/home/user/Downloads",
  "strategy": "ext",
  "categories": {
    "Images": [".jpg", ".png"],
    "Custom": [".foo"]
  },
  "options": {
    "recursive": false,
    "dedupe": true,
    "dry": false
  },
  "ignore_patterns": ["node_modules", "*.tmp"],
  "favorites": { "work": "/home/user/Work" },
  "profiles": { "dev": { "categories": {}, "options": {} } },
  "recent_dirs": ["/home/user/Downloads"]
}
```

Command history is in `~/.shuffle_cmd_history`. The rollback log lives
*inside each sorted directory* as `.sorter_history.json` — undos are
per-folder and portable.

---

## How it works

1. **Scan** — `os.scandir` (one syscall per entry). Hidden files skipped, ignore globs applied.
2. **Dedupe** — group by size first; hash only same-size candidates with SHA-256 in a 4-worker pool.
3. **Move** — sequential `os.replace` per file (atomic within a filesystem). `get_unique_path` appends `_1`, `_2` when names collide.
4. **History** — every sort appended to `.sorter_history.json` (v2). Legacy v1 files migrate transparently.
5. **Undo** — replays `os.replace` in reverse for the last N operations. Empty folders are removed.
6. **Watch** — pins the directory at `watch on`, snapshots, diffs every 2 s. Token guard cancels stale timers.
7. **Tray** — explicitly tries `appindicator` → `gtk` → `xorg` backends. Falls back with a log warning + optional `pkexec` install prompt.

---

## Project layout

Single file, ~3400 lines, section-delimited by `═════` banners.

```
shuffle.py
├── Imports + optional deps        pystray, PIL, curses, customtkinter
├── DEFAULTS                        DEFAULT_CATEGORIES, RULE_TEMPLATES
├── TRANSLATIONS                    T dict: "en" and "ru"
├── COMMAND_CATALOG                 palette entries
├── detect_lang / _t                i18n helpers
├── Config                          load_config, get_categories, …
├── Tray helpers                    create_tray_icon, install helpers
├── Core                            scan_files, sort_directory,
│                                   undo_directory, compute_stats
├── Tween                           cubic ease-out animation
├── GUI (if customtkinter)
│   ├── Dialog / Prompt             in-window modals
│   ├── RulesEditor                 category editor + templates
│   ├── Tooltip                     hover hints
│   ├── TrayManager                 pystray wrapper
│   ├── CommandPalette              fuzzy-search launcher
│   └── FileSorterApp               main GUI
├── TUI (if curses)
│   └── TuiApp                      curses interface
└── main()                          --tty routing
```

---

## Troubleshooting

### Tray icon appears but clicking does nothing

Check the log line after clicking **Hide**:

```
[tray] started with backend: xorg        ← broken
[tray] started with backend: gtk         ← good
[tray] started with backend: appindicator  ← best
```

Fix:

```bash
# Arch
sudo pacman -S python-gobject libappindicator-gtk3 gtk3
# Debian
sudo apt install python3-gi gir1.2-appindicator3-0.1 gtk3
# Fedora
sudo dnf install python3-gobject libappindicator-gtk3 gtk3
```

Then **log out and back in** so GTK typelibs reload. Verify:

```bash
python3 -c "
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk
print('gtk ok')
gi.require_version('AppIndicator3','0.1')
from gi.repository import AppIndicator3
print('appindicator ok')
"
```

### `ModuleNotFoundError: No module named 'gi'` in venv

Venv can't see system packages. Either recreate with `--system-site-packages`, or edit `.venv/pyvenv.cfg`:

```
include-system-site-packages = true
```

### Tray tooltip crashes with `'latin-1' codec can't encode character`

You're on xorg backend. Install the packages above, or ignore — the code
auto-falls back to ASCII-safe strings, so it doesn't crash.

### Tray icon doesn't appear at all (Wayland)

Wayland compositors need a tray host:

- **Sway**: `bar { tray_output primary }`
- **Waybar**: add `"tray"` to `modules-right`
- **GNOME**: install the AppIndicator extension
- **KDE / XFCE / Cinnamon**: built-in, should just work

### GUI doesn't start, "customtkinter not found"

```bash
pip install customtkinter
```

Or use `python shuffle.py --tty`.

### Sort is slow on huge directories

- `--no-dedupe` — hashing is the slow part
- `--only Images` — filter to one category
- `ignore add node_modules` — skip junk

### `pkexec` password prompt doesn't appear

No polkit agent running. Install one:

- KDE: `polkit-kde-agent`
- GNOME: `polkit-gnome`
- LXQt: `lxqt-policykit`

On i3, add to config: `exec --no-startup-id /usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1`

---

## Known limitations

| Area | Limitation |
|---|---|
| macOS tray | `pystray` support limited; app works without it |
| Wayland | Needs a tray host for icon to appear |
| GNOME | No native tray; needs AppIndicator extension |
| Windows | Untested but should work |
| Watch mode | Non-recursive, ignores dedupe/history/strategy |
| TUI | Command palette is GUI-only; TUI has `C` entry |
| TUI tray | None — foreground process |
| Undo | No redo — once undone, gone from log |
| Rules conflicts | First match in insertion order wins |

---

## Contributing

PRs welcome. Keep the single-file structure.

When adding features:

- Add translations to **both** `T["en"]` and `T["ru"]` — missing keys show as raw key names during testing
- Add commands to `COMMAND_CATALOG` for palette visibility
- Update `help_commands` in both languages
- Mention the platform you tested on in the PR

---

## License

MIT — see [LICENSE](LICENSE).