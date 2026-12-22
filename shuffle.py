#!/usr/bin/env python3
"""
Shuffle - File Organizer  [pro edition]
GUI (customtkinter) + TUI (curses), RU/EN, system tray, editable rules,
command palette, autocomplete, rule templates.

Usage:
    python shuffle.py          # GUI
    python shuffle.py --tty    # Terminal UI

Optional tray deps (recommended):
    pip install pystray pillow
    System packages (pick based on distro):
        Arch:    sudo pacman -S python-gobject libappindicator-gtk3
        Debian:  sudo apt install python3-gi gir1.2-appindicator3-0.1
        Fedora:  sudo dnf install python3-gobject libappindicator-gtk3
"""
import sys, os, json, time, hashlib, shutil, random, threading, queue, locale
import subprocess, shlex, fnmatch, re
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── optional tray ─────────────────────────────────────────
try:
    import pystray
    from PIL import Image, ImageDraw
    _TRAY_OK = True
except Exception:
    pystray = None; Image = None; ImageDraw = None; _TRAY_OK = False

try:
    import curses; _TUI_OK = True
except Exception:
    curses = None; _TUI_OK = False

try:
    from tkinter import filedialog
    import customtkinter as ctk
    ctk.set_appearance_mode("Dark"); _GUI_OK = True
except Exception:
    ctk = None; filedialog = None; _GUI_OK = False


# ══════════════════════════════════════════════════════════
#  DEFAULTS
# ══════════════════════════════════════════════════════════
DEFAULT_CATEGORIES = {
    "Images": [".jpg",".jpeg",".jpe",".jfif",".pjpeg",".pjp",".png",".apng",".gif",
        ".bmp",".dib",".svg",".svgz",".webp",".heic",".heif",".tiff",".tif",
        ".ico",".icns",".psd",".psb",".ai",".eps",".raw",".cr2",".cr3",".nef",
        ".arw",".dng",".orf",".rw2",".pef",".srw",".raf",".xcf",".kra",".ora",
        ".indd",".sketch",".fig",".avif",".jxl",".tga",".dds",".exr",".hdr",
        ".pcx",".ppm",".pgm",".pbm",".pnm",".xbm",".xpm",".wmf",".emf",".cgm",
        ".cdr",".cmx",".qxd",".odg",".heics",".j2k",".jp2",".jpx",".jpm"],
    "Documents": [".pdf",".doc",".docx",".docm",".dot",".dotx",".txt",".rtf",".md",
        ".markdown",".tex",".latex",".odt",".ott",".pages",".epub",".mobi",
        ".azw",".azw3",".azw4",".fb2",".lit",".djvu",".djv",".xps",".oxps",
        ".wps",".wpd",".abw",".hwp",".chm",".asc",".nfo",".log",".xlsx",
        ".xlsm",".xlsb",".xltx",".xltm",".xls",".ods",".numbers",".csv",
        ".tsv",".pptx",".pptm",".ppsx",".ppsm",".potx",".potm",".ppt",".pps",
        ".pot",".odp",".key",".webarchive",".mht",".mhtml"],
    "Archives": [".zip",".zipx",".rar",".7z",".tar",".gz",".tgz",".bz2",".tbz",".tbz2",
        ".xz",".txz",".lz",".lzma",".lz4",".zst",".z",".taz",".tz",".cab",
        ".arj",".ace",".pak",".jar",".war",".ear",".pkg",".dmg",".iso",".img",
        ".apk",".ipa",".deb",".rpm",".sis",".sisx",".xap",".cpio",".ar",
        ".dar",".zpaq",".pea",".alz",".egg",".sit",".sitx",".hqx",".binhex"],
    "Audio": [".mp3",".wav",".ogg",".oga",".opus",".flac",".aac",".m4a",".m4b",
        ".m4p",".m4r",".wma",".aiff",".aif",".aifc",".mid",".midi",".amr",
        ".ac3",".dts",".mka",".ra",".ram",".au",".snd",".voc",".caf",".alac",
        ".ape",".wv",".tta",".dsf",".dff",".spx",".3ga",".8svx",".aa",".aax",
        ".act",".awb",".dct",".dss",".dvf",".gsm",".iklax",".ivs",".mmf",
        ".mpc",".msv",".nmf",".rf64",".sln",".vox",".tak",".ofr",".ofs"],
    "Video": [".mp4",".m4v",".avi",".mkv",".mov",".wmv",".webm",".flv",".f4v",
        ".f4p",".f4a",".f4b",".mpg",".mpeg",".mpe",".mpv",".m2v",".m2p",
        ".m2ts",".mts",".ts",".3gp",".3g2",".3gpp",".3gpp2",".ogv",".vob",
        ".rm",".rmvb",".asf",".divx",".xvid",".mxf",".r3d",".braw",".mod",
        ".tod",".vro",".svi",".wtv",".dvr-ms",".asx",".amv",".mng",".nsv",
        ".roq",".sdp",".yuv",".viv",".h264",".h265",".hevc",".vp8",".vp9",
        ".av1",".avchd",".m1v",".mp2v",".mpeg4",".movie"],
    "Programs": [".exe",".msi",".msp",".msix",".msixbundle",".appx",".appxbundle",
        ".dmg",".pkg",".deb",".rpm",".appimage",".snap",".flatpak",".app",
        ".com",".bat",".cmd",".sh",".bin",".run",".out",".elf",".dll",
        ".so",".dylib",".ocx",".cpl",".drv",".sys",".ko",".scr",".vbs",
        ".vbe",".jse",".wsf",".wsh",".hta",".jar",".class",".apk",
        ".ipa",".ps1",".psm1",".psd1",".msc",".gadget",".acm",".ax",
        ".efi",".mui",".mun",".bundle",".framework",".kext"],
    "Code": [".py",".pyc",".pyo",".pyd",".pyw",".pyi",".pyx",".pxd",".ipynb",
        ".js",".mjs",".cjs",".jsx",".ts",".tsx",".mts",".cts",".html",".htm",
        ".xhtml",".xht",".css",".scss",".sass",".less",".styl",".pcss",
        ".json",".jsonc",".json5",".yaml",".yml",".toml",".ini",".cfg",
        ".conf",".config",".properties",".xml",".xsl",".xslt",".xsd",".dtd",
        ".plist",".cpp",".cc",".cxx",".c++",".c",".h",".hh",".hpp",".hxx",
        ".inl",".ipp",".tpp",".java",".kt",".kts",".scala",".sc",".groovy",
        ".gradle",".cs",".csx",".vb",".fs",".fsi",".fsx",".go",".rs",
        ".rb",".erb",".rake",".gemspec",".php",".phtml",".php3",".php4",
        ".php5",".phps",".swift",".m",".mm",".dart",".lua",".pl",".pm",
        ".t",".pod",".r",".rdata",".rds",".jl",".ex",".exs",".erl",".hrl",
        ".beam",".clj",".cljs",".cljc",".edn",".hs",".lhs",".elm",".ml",
        ".mli",".nim",".nims",".zig",".v",".sv",".vhd",".vhdl",".d",".cr",
        ".purs",".re",".rei",".sol",".vue",".svelte",".astro",".hbs",
        ".handlebars",".mustache",".ejs",".pug",".jade",".twig",".liquid",
        ".njk",".nunjucks",".tpl",".sql",".psql",".mysql",".graphql",".gql",
        ".proto",".thrift",".avsc",".asn1",".dockerfile",".tf",".tfvars",
        ".hcl",".bicep",".nix",".cmake",".mk",".make",".ninja",".bash",
        ".zsh",".fish",".ksh",".csh",".tcsh",".reg",".asm",".s",".nasm",
        ".masm",".wasm",".wat",".rmd",".bib",".cls",".sty",".dtx",".ins",
        ".tcl",".awk",".sed",".vim",".vimrc",".bashrc",".zshrc",".gitignore",
        ".gitattributes",".dockerignore",".editorconfig",".npmrc",".yarnrc",
        ".babelrc",".eslintrc",".prettierrc",".htaccess",".robots",
        ".sitemap",".env",".envrc",".lock",".sum"],
    "Fonts": [".ttf",".otf",".ttc",".otc",".woff",".woff2",".eot",".fon",".fnt",
        ".pfb",".pfm",".afm",".bdf",".pcf",".psf",".psfu",".snf",".pfa",
        ".tfm",".vf",".dfont",".suit"],
    "Ebooks": [".epub",".mobi",".azw",".azw3",".azw4",".fb2",".fb3",".lit",".lrf",
        ".pdb",".pml",".prc",".rb",".snb",".tcr",".txtz",".djv",".djvu",
        ".cbz",".cbr",".cba",".cbt",".cb7",".chm",".ibooks",".oebzip",".opf",
        ".ncx"],
    "Databases": [".db",".db3",".sqlite",".sqlite3",".sqlite2",".mdb",".accdb",
        ".accde",".accdt",".accdr",".dbf",".mdf",".ldf",".ndf",".frm",
        ".ibd",".myd",".myi",".sdf",".sqlitedb",".realm",".parquet",".orc",
        ".avro",".feather",".h5",".hdf5",".hdf",".bson",".cdb",".ldb",
        ".lmdb",".mdbx"],
    "3D Models": [".obj",".mtl",".fbx",".stl",".blend",".blend1",".max",".ma",".mb",
        ".c4d",".3ds",".dae",".gltf",".glb",".usd",".usda",".usdc",".usdz",
        ".ply",".lwo",".lws",".x3d",".x3db",".x3dv",".vrml",".wrl",".3mf",
        ".amf",".skp",".f3d",".f3z",".step",".stp",".igs",".iges",".dwg",
        ".dxf",".dgn",".rvt",".rfa",".3dm",".sat",".sldprt",".sldasm",
        ".slddrw",".ipt",".iam",".idw",".catpart",".catproduct",".prt",
        ".asm",".u3d",".x",".ac",".ac3d",".b3d",".cob",".e57",".gcode",
        ".g",".imodel",".kmz",".lxo",".m3d",".md2",".md3",".md5",".mdl",
        ".ms3d",".off",".pov",".prc",".pvt",".rec",".rs",".scad",".tri",
        ".vda",".zpr"],
    "CAD": [".dwg",".dxf",".dgn",".rvt",".rfa",".skp",".3dm",".step",".stp",
        ".igs",".iges",".stl",".sat",".sldprt",".sldasm",".slddrw",".ipt",
        ".iam",".idw",".catpart",".catproduct",".prt",".asm",".dft",".f3d",
        ".f3z",".catdrawing"],
    "Disk Images": [".iso",".img",".ima",".bin",".cue",".nrg",".mdf",".mds",".ccd",
        ".sub",".cdi",".toast",".vcd",".dmg",".vhd",".vhdx",".vdi",".vmdk",
        ".qcow",".qcow2",".hdd",".ova",".ovf",".sparseimage",".sparsebundle",
        ".smi",".cdr"],
    "Backups": [".bak",".backup",".old",".orig",".tmp",".temp",".swp",".swo",".swn",
        ".bkp",".bk",".~",".sav",".save",".dump",".gho",".tib",".arc",".abk",
        ".aba",".dmp"],
    "Misc": [".dat",".cache",".lock",".pid",".sock",".ds_store",".thumbs.db",
        ".desktop",".url",".webloc",".lnk",".pif",".torrent",".magnet",
        ".ica",".rdp",".vnc",".kdbx",".kdb",".gpg",".asc",".sig",".pem",
        ".crt",".cer",".der",".p12",".pfx",".key",".pub",".ppk",".ovpn"],
}

# Rule templates users can load from the rules editor
RULE_TEMPLATES = {
    "Minimal": ["Images", "Documents", "Audio", "Video", "Code", "Archives", "Programs"],
    "Developer": ["Images", "Documents", "Archives", "Code", "Databases", "Misc"],
    "Photographer": ["Images", "Video", "Audio", "Backups", "Misc"],
    "Student": ["Images", "Documents", "Ebooks", "Code", "Archives", "Audio", "Video"],
    "Musician": ["Audio", "Video", "Images", "Documents"],
    "Full": list(DEFAULT_CATEGORIES.keys()),
}

STRATEGIES = ["ext", "date", "size", "alpha"]
FORBIDDEN_DIRS = {
    Path("/"), Path("/bin"), Path("/boot"), Path("/dev"), Path("/etc"),
    Path("/usr"), Path("C:/"), Path("C:/Windows"),
    Path("C:/Program Files"), Path("C:/Program Files (x86)"),
}
HISTORY_FILE = ".sorter_history.json"
CONFIG_FILE = Path.home() / ".shuffle_config.json"
CMD_HISTORY_FILE = Path.home() / ".shuffle_cmd_history"


# ══════════════════════════════════════════════════════════
#  TRANSLATIONS
# ══════════════════════════════════════════════════════════
T = {
    "en": {
        "app_title": "Shuffle - File Organizer",
        "header_title": "Shuffle",
        "generate_sandbox": "Sandbox",
        "path_placeholder": "Select target directory…",
        "path_label": "Directory",
        "browse": "Browse",
        "recursive": "Recursive",
        "dedupe": "Dedupe",
        "dry_run": "Dry run",
        "language": "Language",
        "rollback": "Rollback",
        "execute_sort": "Execute Sort",
        "running": "Running",
        "rules_count": "Rules · {n}",
        "cmd_placeholder": "Type :help, Ctrl+Shift+P for palette, Tab to complete…",
        "status_sorted": "Sorted", "status_dupes": "Dupes", "status_volume": "Volume",
        "log_idle_welcome": (
            "Ready.\n"
            "  • Click 'Sandbox' for test files, or 'Browse' for your folder\n"
            "  • 'Rules' customizes what goes where\n"
            "  • 'Execute Sort' runs the sort\n"
            "  • Ctrl+Shift+P opens the command palette · F1 shows help"
        ),
        "missing_target_title": "Missing Target",
        "missing_target_msg": "Select a directory or generate a sandbox first.",
        "invalid_path_title": "Invalid Path",
        "invalid_path_msg": "Directory does not exist.",
        "protected_path_title": "Protected Path",
        "protected_path_msg": "Cannot run on system or home root directories.",
        "confirm_sort_title": "Confirm Sort",
        "confirm_sort_header": "About to sort {count} files ({size})",
        "confirm_sort_path": "in {path}",
        "confirm_sort_breakdown": "Breakdown:",
        "confirm_sort_dedupe_note": "Duplicates detected by SHA-256 → Duplicates/",
        "confirm_sort_recursive_note": "Empty subfolders will be removed",
        "confirm_sort_dry_run_note": "Dry run - no files will be moved",
        "confirm_sort_question": "Proceed?",
        "confirm_rollback_title": "Confirm Rollback",
        "confirm_rollback_msg": "Restore {count} files?",
        "no_history_title": "No History",
        "no_history_msg": "No rollback log found.",
        "sort_done_title": "Sort Complete",
        "sort_done": "Processed {moved} files ({size}) in {ms} ms",
        "sort_done_errors": "Processed {moved} ({size}) in {ms} ms, {errors} errors",
        "sort_summary": "Summary:",
        "open_folder_question": "Open folder now?",
        "open_folder": "Open",
        "close": "Close", "cancel": "Cancel", "continue_": "Continue", "save": "Save",
        "already_clean": "Directory already clean.",
        "errors_title": "Errors",
        "errors_details": "Could not process:\n{details}",
        "sandbox_done": "[sandbox] {count} files in {ms} ms → {name}/",
        "rollback_done": "[rollback] restored {count} in {ms} ms",
        "truncating": "… truncated {count} more files",
        "cancelled": "[cancelled] aborted by user",
        "rules_title": "Sorting Rules",
        "rules_category": "Category",
        "rules_extensions": "Extensions (comma-separated)",
        "rules_add_cat": "＋ New",
        "rules_delete_cat": "🗑 Delete",
        "rules_reset": "Reset",
        "rules_templates": "Templates",
        "rules_new_name_title": "New Category",
        "rules_new_name_label": "Category name:",
        "rules_confirm_delete_title": "Delete Category",
        "rules_confirm_delete_msg": "Delete \"{name}\" ({count} exts)?",
        "rules_reset_confirm_title": "Reset to Defaults",
        "rules_reset_confirm_msg": "Replace all categories with defaults?",
        "rules_tpl_confirm_title": "Load Template",
        "rules_tpl_confirm_msg": "Load template '{name}'?\n\nThis keeps the extension lists for: {cats}\nOther categories will be dropped.",
        "rules_saved": "[rules] {cats} categories, {exts} extensions",
        "rules_conflict_note": "First-match wins for conflicting extensions",
        "hide_to_tray": "Tray",
        "tooltip_rules": "Edit which extensions go where",
        "tooltip_browse": "Choose a folder",
        "tooltip_sandbox": "Create a test folder",
        "tooltip_recursive": "Include subfolders",
        "tooltip_dedupe": "Find identical files by SHA-256",
        "tooltip_dry_run": "Preview without moving",
        "tooltip_rollback": "Undo last sort (Ctrl+Z)",
        "tooltip_sort": "Sort files (Ctrl+Enter)",
        "tooltip_lang": "Change language",
        "tooltip_open_folder": "Open in file manager",
        "tooltip_cmd": "Commands, Tab completion, Ctrl+Shift+P palette",
        "tooltip_hide_to_tray": "Hide window, keep watching (X = quit)",
        "tooltip_recent": "Recently used",
        "tooltip_palette": "Command palette (Ctrl+Shift+P)",
        "tray_show": "Show", "tray_hide": "Hide",
        "tray_watch_on": "Start Watch", "tray_watch_off": "Stop Watch",
        "tray_quit": "Quit",
        "tray_tooltip_idle": "Shuffle - idle",
        "tray_tooltip_watching": "Shuffle - watching {path}",
        "tray_hidden": "[tray] hidden",
        "tray_restored": "[tray] restored",
        "tray_started": "[tray] started with backend: {b}",
        "tray_failed": "[tray] could not start: {e}",
        "tray_xorg_warn": "[tray] using xorg backend - menus may not respond. Install python-gobject + libappindicator-gtk3 for reliability",
        "tray_no_pystray": "[tray] install: pip install pystray pillow",
        "tray_install_title": "Tray Setup",
        "tray_install_msg": "The tray is using a fallback backend that may not respond to clicks.\n\nInstall these for a working tray?\n\n{packages}\n\nYou'll be prompted for your password.",
        "tray_install_btn": "Install",
        "tray_install_skip": "Skip",
        "tray_installing": "[tray] installing: {cmd}",
        "tray_install_ok": "[tray] installed - restart Shuffle",
        "tray_install_fail": "[tray] install failed: {msg}",
        "tray_install_none": "[tray] no install recipe for your distro - try: pip install pystray pillow",
        "title_watching": "Watching {dir} - {base}",
        "help_title": "Help",
        "palette_title": "Command Palette",
        "palette_placeholder": "Type to filter commands…",
        "palette_no_match": "No matching commands",
        "history_search_title": "Command History",
        "history_search_placeholder": "Search history…",
        "history_empty": "No history yet",
        "help_shortcuts": (
            "Keyboard shortcuts:\n"
            "  Ctrl+O            Browse folder\n"
            "  Ctrl+Enter        Execute sort\n"
            "  Ctrl+Z            Undo last sort\n"
            "  Ctrl+.            Cancel running sort\n"
            "  Ctrl+L            Focus command entry\n"
            "  Ctrl+Shift+P      Command palette\n"
            "  Ctrl+R            Search history\n"
            "  F1                This help"
        ),
        "help_commands": (
            "Commands:\n"
            "  help                              This help\n"
            "  sort [--dry --recursive --yes --only A,B --skip C --strategy S]\n"
            "  plan                              Preview sort\n"
            "  cd <path> · ls [path] · open\n"
            "  rules [list|show C|add C e..|rm C e..|new C|del C|reset|tpl N]\n"
            "  match <ext>                       Where does .foo go?\n"
            "  stats [-r]                        File statistics\n"
            "  undo [n] · history [clear]\n"
            "  lang en|ru\n"
            "  fav [list|add N P|go N|rm N]\n"
            "  profile [list|save N|load N|delete N]\n"
            "  ignore [list|add P|rm P|clear]\n"
            "  strategy [ext|date|size|alpha]\n"
            "  watch on|off · hide · cancel · clear · config\n"
            "  export [log]                      Save log to file\n"
            "  quit"
        ),
    },
    "ru": {
        "app_title": "Shuffle - Сортировщик файлов",
        "header_title": "Shuffle",
        "generate_sandbox": "Песочница",
        "path_placeholder": "Выберите папку…",
        "path_label": "Папка",
        "browse": "Обзор",
        "recursive": "Рекурсия",
        "dedupe": "Дубликаты",
        "dry_run": "Пробный",
        "language": "Язык",
        "rollback": "Откат",
        "execute_sort": "Сортировать",
        "running": "Работает",
        "rules_count": "Правила · {n}",
        "cmd_placeholder": "Введите :help, Ctrl+Shift+P - палитра, Tab - дополнение…",
        "status_sorted": "Отсортировано", "status_dupes": "Дубликаты", "status_volume": "Объём",
        "log_idle_welcome": (
            "Готово.\n"
            "  • «Песочница» - тестовые файлы, «Обзор» - своя папка\n"
            "  • «Правила» - настройка расширений\n"
            "  • «Сортировать» - запуск\n"
            "  • Ctrl+Shift+P - палитра команд · F1 - справка"
        ),
        "missing_target_title": "Папка не выбрана",
        "missing_target_msg": "Выберите папку или создайте песочницу.",
        "invalid_path_title": "Неверный путь",
        "invalid_path_msg": "Папка не существует.",
        "protected_path_title": "Защищённый путь",
        "protected_path_msg": "Нельзя обрабатывать системные папки.",
        "confirm_sort_title": "Подтверждение",
        "confirm_sort_header": "Разбираем {count} файлов ({size})",
        "confirm_sort_path": "в {path}",
        "confirm_sort_breakdown": "Категории:",
        "confirm_sort_dedupe_note": "Дубликаты по SHA-256 → Duplicates/",
        "confirm_sort_recursive_note": "Пустые подпапки удаляются",
        "confirm_sort_dry_run_note": "Пробный запуск - файлы не двигаются",
        "confirm_sort_question": "Продолжить?",
        "confirm_rollback_title": "Подтверждение отката",
        "confirm_rollback_msg": "Восстановить {count} файлов?",
        "no_history_title": "Нет истории",
        "no_history_msg": "Журнал отката не найден.",
        "sort_done_title": "Готово",
        "sort_done": "Обработано {moved} ({size}) за {ms} мс",
        "sort_done_errors": "Обработано {moved} ({size}) за {ms} мс, ошибок: {errors}",
        "sort_summary": "Итого:",
        "open_folder_question": "Открыть папку?",
        "open_folder": "Открыть",
        "close": "Закрыть", "cancel": "Отмена", "continue_": "Продолжить", "save": "Сохранить",
        "already_clean": "Папка уже чистая.",
        "errors_title": "Ошибки",
        "errors_details": "Не удалось обработать:\n{details}",
        "sandbox_done": "[песочница] {count} за {ms} мс → {name}/",
        "rollback_done": "[откат] восстановлено {count} за {ms} мс",
        "truncating": "… скрыто {count} файлов",
        "cancelled": "[отменено]",
        "rules_title": "Правила сортировки",
        "rules_category": "Категория",
        "rules_extensions": "Расширения (через запятую)",
        "rules_add_cat": "＋ Новая",
        "rules_delete_cat": "🗑 Удалить",
        "rules_reset": "Сброс",
        "rules_templates": "Шаблоны",
        "rules_new_name_title": "Новая категория",
        "rules_new_name_label": "Название:",
        "rules_confirm_delete_title": "Удалить категорию",
        "rules_confirm_delete_msg": "Удалить «{name}» ({count} расшир.)?",
        "rules_reset_confirm_title": "Сброс",
        "rules_reset_confirm_msg": "Заменить все категории стандартными?",
        "rules_tpl_confirm_title": "Загрузить шаблон",
        "rules_tpl_confirm_msg": "Загрузить '{name}'?\n\nОставить: {cats}\nОстальные удалятся.",
        "rules_saved": "[правила] {cats} категорий, {exts} расширений",
        "rules_conflict_note": "При конфликте используется первое совпадение",
        "hide_to_tray": "Трей",
        "tooltip_rules": "Какие расширения куда",
        "tooltip_browse": "Выбрать папку",
        "tooltip_sandbox": "Создать тестовую папку",
        "tooltip_recursive": "Включая подпапки",
        "tooltip_dedupe": "Дубликаты по SHA-256",
        "tooltip_dry_run": "Без перемещения",
        "tooltip_rollback": "Отменить (Ctrl+Z)",
        "tooltip_sort": "Сортировать (Ctrl+Enter)",
        "tooltip_lang": "Сменить язык",
        "tooltip_open_folder": "Открыть в менеджере",
        "tooltip_cmd": "Команды, Tab, Ctrl+Shift+P",
        "tooltip_hide_to_tray": "Скрыть, наблюдение продолжится (X - выход)",
        "tooltip_recent": "Недавние папки",
        "tooltip_palette": "Палитра команд (Ctrl+Shift+P)",
        "tray_show": "Показать", "tray_hide": "Скрыть",
        "tray_watch_on": "Начать наблюдение", "tray_watch_off": "Стоп",
        "tray_quit": "Выход",
        "tray_tooltip_idle": "Shuffle - ожидание",
        "tray_tooltip_watching": "Shuffle - наблюдение {path}",
        "tray_hidden": "[трей] скрыто",
        "tray_restored": "[трей] восстановлено",
        "tray_started": "[трей] запущен: {b}",
        "tray_failed": "[трей] ошибка: {e}",
        "tray_xorg_warn": "[трей] xorg backend - меню может не работать. Установите python-gobject + libappindicator-gtk3",
        "tray_no_pystray": "[трей] установите: pip install pystray pillow",
        "tray_install_title": "Настройка трея",
        "tray_install_msg": "Трей использует fallback, меню может не реагировать.\n\nУстановить пакеты?\n\n{packages}\n\nПотребуется пароль.",
        "tray_install_btn": "Установить",
        "tray_install_skip": "Пропустить",
        "tray_installing": "[трей] установка: {cmd}",
        "tray_install_ok": "[трей] установлено - перезапустите",
        "tray_install_fail": "[трей] ошибка: {msg}",
        "tray_install_none": "[трей] нет рецепта для вашего дистрибутива",
        "title_watching": "Наблюдение {dir} - {base}",
        "help_title": "Справка",
        "palette_title": "Палитра команд",
        "palette_placeholder": "Фильтр команд…",
        "palette_no_match": "Ничего не найдено",
        "history_search_title": "История команд",
        "history_search_placeholder": "Поиск по истории…",
        "history_empty": "История пуста",
        "help_shortcuts": (
            "Горячие клавиши:\n"
            "  Ctrl+O            Выбрать папку\n"
            "  Ctrl+Enter        Сортировать\n"
            "  Ctrl+Z            Откат\n"
            "  Ctrl+.            Отменить операцию\n"
            "  Ctrl+L            Фокус на консоль\n"
            "  Ctrl+Shift+P      Палитра команд\n"
            "  Ctrl+R            Поиск по истории\n"
            "  F1                Справка"
        ),
        "help_commands": (
            "Команды:\n"
            "  help                              Справка\n"
            "  sort [--dry --recursive --yes --only A,B --skip C --strategy S]\n"
            "  plan                              План\n"
            "  cd <path> · ls [path] · open\n"
            "  rules [list|show C|add C e..|rm C e..|new C|del C|reset|tpl N]\n"
            "  match <ext>                       Куда попадёт .foo?\n"
            "  stats [-r]                        Статистика\n"
            "  undo [n] · history [clear]\n"
            "  lang en|ru\n"
            "  fav [list|add N P|go N|rm N]\n"
            "  profile [list|save N|load N|delete N]\n"
            "  ignore [list|add P|rm P|clear]\n"
            "  strategy [ext|date|size|alpha]\n"
            "  watch on|off · hide · cancel · clear · config\n"
            "  export [log]                      Сохранить лог\n"
            "  quit"
        ),
    },
}

# Command metadata for palette
COMMAND_CATALOG = [
    ("help", "Show keyboard shortcuts and all commands", ":help"),
    ("sort", "Sort current directory (flags: --dry --yes)", ":sort"),
    ("sort --dry", "Preview sort without moving files", ":sort --dry"),
    ("plan", "Show sort plan tree", ":plan"),
    ("stats", "File statistics for current directory", ":stats"),
    ("stats -r", "Recursive statistics", ":stats -r"),
    ("rules list", "List all categories", ":rules list"),
    ("rules reset", "Reset categories to defaults", ":rules reset"),
    ("undo", "Undo last sort", ":undo"),
    ("history", "Show operations history", ":history"),
    ("cd", "Change directory", ":cd "),
    ("ls", "List files", ":ls"),
    ("open", "Open folder in file manager", ":open"),
    ("lang en", "Switch to English", ":lang en"),
    ("lang ru", "Переключить на русский", ":lang ru"),
    ("strategy ext", "Sort by extension", ":strategy ext"),
    ("strategy date", "Sort by date (YYYY-MM)", ":strategy date"),
    ("strategy size", "Sort by size", ":strategy size"),
    ("strategy alpha", "Sort by first letter", ":strategy alpha"),
    ("watch on", "Start auto-watching", ":watch on"),
    ("watch off", "Stop watching", ":watch off"),
    ("hide", "Hide to tray (watch keeps running)", ":hide"),
    ("fav list", "List favorites", ":fav list"),
    ("profile list", "List profiles", ":profile list"),
    ("ignore list", "List ignore patterns", ":ignore list"),
    ("export log", "Save log to file", ":export"),
    ("config", "Show config path", ":config"),
    ("clear", "Clear output", ":clear"),
    ("quit", "Exit application", ":quit"),
]


def _t(lang, key, **kw):
    s = T.get(lang, T["en"]).get(key, key)
    try:
        return s.format(**kw)
    except Exception:
        return s


def detect_lang():
    try:
        l, _ = locale.getdefaultlocale()
        if l and l.lower().startswith("ru"):
            return "ru"
    except Exception:
        pass
    for v in ("LANG", "LANGUAGE", "LC_ALL"):
        if os.environ.get(v, "").lower().startswith("ru"):
            return "ru"
    return "en"


# ══════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════
def load_config():
    try:
        if CONFIG_FILE.exists():
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def save_config(cfg):
    try:
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2),
                               encoding="utf-8")
    except Exception:
        pass


_CATS_CACHE = None


def get_categories():
    global _CATS_CACHE
    if _CATS_CACHE is not None:
        return _CATS_CACHE
    cfg = load_config()
    if isinstance(cfg.get("categories"), dict):
        _CATS_CACHE = {k: set(v) for k, v in cfg["categories"].items()}
    else:
        _CATS_CACHE = {k: set(v) for k, v in DEFAULT_CATEGORIES.items()}
    return _CATS_CACHE


def set_categories(cats):
    global _CATS_CACHE
    _CATS_CACHE = {k: set(v) for k, v in cats.items()}
    cfg = load_config()
    cfg["categories"] = {k: sorted(v) for k, v in _CATS_CACHE.items()}
    save_config(cfg)


def reset_categories():
    global _CATS_CACHE
    _CATS_CACHE = {k: set(v) for k, v in DEFAULT_CATEGORIES.items()}
    cfg = load_config(); cfg.pop("categories", None); save_config(cfg)


def build_ext_map():
    m = {}
    for cat, exts in get_categories().items():
        for ext in exts:
            if ext not in m:
                m[ext] = cat
    return m


def total_ext_count():
    return sum(len(v) for v in get_categories().values())


def parse_exts(text):
    out = set()
    for tok in text.replace("\n", ",").replace(" ", ",").replace(";", ",").split(","):
        tok = tok.strip().lower()
        if not tok: continue
        if not tok.startswith("."): tok = "." + tok
        out.add(tok)
    return out


def get_strategy(): return load_config().get("strategy", "ext")


def set_strategy(s):
    if s not in STRATEGIES: return False
    cfg = load_config(); cfg["strategy"] = s; save_config(cfg)
    return True


def get_ignore_patterns():
    return set(load_config().get("ignore_patterns", []))


def set_ignore_patterns(pats):
    cfg = load_config(); cfg["ignore_patterns"] = sorted(set(pats)); save_config(cfg)


def get_favorites(): return dict(load_config().get("favorites", {}))


def set_favorites(f): cfg = load_config(); cfg["favorites"] = f; save_config(cfg)


def get_profiles(): return dict(load_config().get("profiles", {}))


def set_profiles(p): cfg = load_config(); cfg["profiles"] = p; save_config(cfg)


def get_recent_dirs(): return list(load_config().get("recent_dirs", []))


def push_recent_dir(p):
    s = str(Path(p).expanduser().resolve())
    recs = [r for r in get_recent_dirs() if r != s]
    recs.insert(0, s); recs = recs[:5]
    cfg = load_config(); cfg["recent_dirs"] = recs; save_config(cfg)
    return recs


# ══════════════════════════════════════════════════════════
#  TRAY BACKEND HELPERS
# ══════════════════════════════════════════════════════════
def _latin1_safe(s):
    """Force a string to be latin-1 encodable (for xorg backend)."""
    replacements = {"\u2014":"-", "\u2013":"-", "\u2212":"-", "\u2018":"'",
                    "\u2019":"'", "\u201c":'"', "\u201d":'"', "\u2026":"...",
                    "\u2022":"*", "\u00a0":" "}
    out = []
    for ch in s:
        if ch in replacements:
            out.append(replacements[ch])
        else:
            try:
                ch.encode("latin-1"); out.append(ch)
            except UnicodeEncodeError:
                out.append("?")
    return "".join(out)


def create_tray_icon(name, image, title, menu):
    """Create pystray icon with best available backend.
    Returns (icon, backend_name). Raises if no backend works."""
    backends = []
    # Try appindicator first - most reliable menus on modern DEs
    try:
        from pystray import _appindicator as appind
        if hasattr(appind, "Icon"):
            backends.append(("appindicator", appind.Icon))
    except Exception:
        pass
    # GTK next - works on X11 and via XWayland
    try:
        from pystray import _gtk as gtk_b
        if hasattr(gtk_b, "Icon"):
            backends.append(("gtk", gtk_b.Icon))
    except Exception:
        pass
    # Xorg last resort - menus often broken on Wayland
    try:
        from pystray import _xorg as xorg_b
        if hasattr(xorg_b, "Icon"):
            backends.append(("xorg", xorg_b.Icon))
    except Exception:
        pass

    errors = []
    for backend_name, cls in backends:
        try:
            icon = cls(name, image, title, menu)
            return icon, backend_name
        except Exception as e:
            errors.append(f"{backend_name}: {e}")
    raise RuntimeError("; ".join(errors) if errors else "no backends available")


def recommended_tray_packages():
    """System packages for a proper UTF-8 tray backend."""
    if Path("/etc/arch-release").exists():
        return ["python-gobject", "libappindicator-gtk3"]
    if Path("/etc/fedora-release").exists():
        return ["python3-gobject", "libappindicator-gtk3"]
    if Path("/etc/debian_version").exists():
        return ["python3-gi", "gir1.2-appindicator3-0.1"]
    try:
        if "ubuntu" in Path("/etc/os-release").read_text().lower():
            return ["python3-gi", "gir1.2-appindicator3-0.1"]
    except Exception:
        pass
    return []


def system_install_cmd(pkgs):
    if Path("/etc/arch-release").exists():
        return ["pacman", "-S", "--noconfirm"] + pkgs
    if Path("/etc/fedora-release").exists():
        return ["dnf", "install", "-y"] + pkgs
    try:
        if Path("/etc/debian_version").exists() or (
            Path("/etc/os-release").exists() and
            "ubuntu" in Path("/etc/os-release").read_text().lower()
        ):
            return ["apt-get", "install", "-y"] + pkgs
    except Exception:
        pass
    return None


def run_install_with_prompt(cmd, log_fn):
    """Run install command with pkexec (GUI prompt) or sudo."""
    if not cmd:
        return False, "No install command"
    pkexec = shutil.which("pkexec")
    if pkexec:
        log_fn(f"$ pkexec {' '.join(cmd)}")
        try:
            r = subprocess.run([pkexec] + cmd, capture_output=True,
                               text=True, timeout=600)
            return (r.returncode == 0,
                    "Installed." if r.returncode == 0
                    else (r.stderr or r.stdout or "failed")[-400:])
        except subprocess.TimeoutExpired:
            return False, "Timed out"
        except Exception as e:
            log_fn(f"[install] pkexec error: {e}")
    sudo = shutil.which("sudo")
    if sudo:
        log_fn(f"$ sudo {' '.join(cmd)}")
        try:
            r = subprocess.run([sudo] + cmd, capture_output=True,
                               text=True, timeout=600)
            return (r.returncode == 0,
                    "Installed." if r.returncode == 0
                    else (r.stderr or r.stdout or "failed")[-400:])
        except Exception as e:
            return False, str(e)
    return False, f"Run manually: sudo {' '.join(cmd)}"


# ══════════════════════════════════════════════════════════
#  CORE
# ══════════════════════════════════════════════════════════
def format_size(b):
    for u in ["B", "KB", "MB", "GB"]:
        if b < 1024: return f"{b:.1f} {u}"
        b /= 1024
    return f"{b:.1f} TB"


def fmt_table(rows, headers, sep="  "):
    """Format a list of rows as aligned text lines."""
    cols = len(headers)
    widths = []
    for i in range(cols):
        col = [str(headers[i])] + [str(r[i]) for r in rows]
        widths.append(max(len(s) for s in col))
    lines = [sep.join(str(h).ljust(widths[i]) for i, h in enumerate(headers))]
    lines.append(sep.join("-" * widths[i] for i in range(cols)))
    for r in rows:
        lines.append(sep.join(str(r[i]).ljust(widths[i]) for i in range(cols)))
    return lines


def get_file_hash(fp):
    h = hashlib.sha256()
    with open(fp, "rb") as f:
        for chunk in iter(lambda: f.read(131072), b""):
            h.update(chunk)
    return h.hexdigest()


def get_unique_path(folder, filename):
    t = folder / filename
    if not t.exists(): return t
    stem, suf = t.stem, t.suffix
    i = 1
    while t.exists():
        t = folder / f"{stem}_{i}{suf}"; i += 1
    return t


def create_demo_playground(n=100):
    demo = Path.cwd() / "sort"
    if demo.exists(): shutil.rmtree(demo)
    demo.mkdir()
    templates = [("img",".jpg"),("asset",".png"),("diagram",".svg"),
                 ("report",".pdf"),("notes",".docx"),("data",".csv"),
                 ("archive",".zip"),("voice",".mp3"),("clip",".mp4"),
                 ("tool",".exe"),("worker",".py"),("config",".json"),
                 ("blob",".dat")]
    created = []
    dupe_n = max(1, n // 10); unique_n = max(1, n - dupe_n)
    for i in range(unique_n):
        p, e = random.choice(templates)
        f = demo / f"{p}_{i:04d}{e}"
        try: f.write_bytes(os.urandom(random.randint(2048, 32768)))
        except Exception: f.write_bytes(b"\x00" * random.randint(2048, 32768))
        created.append(f)
    for i in range(dupe_n):
        src = random.choice(created)
        shutil.copyfile(src, demo / f"{src.stem}_copy_{i}{src.suffix}")
    return demo


def scan_files(target_dir, recursive, category_names, ignore_patterns=None):
    ignore_patterns = ignore_patterns or set()
    found = []
    script = Path(sys.argv[0]).name

    def is_ignored(name):
        for pat in ignore_patterns:
            if fnmatch.fnmatch(name, pat): return True
        return False

    def walk(cur):
        try:
            with os.scandir(cur) as it:
                for e in it:
                    if e.name.startswith(".") or e.name == script: continue
                    if is_ignored(e.name): continue
                    if e.is_dir(follow_symlinks=False):
                        if recursive and e.name not in category_names:
                            walk(Path(e.path))
                    elif e.is_file(follow_symlinks=False):
                        try:
                            found.append((Path(e.path),
                                          e.stat(follow_symlinks=False).st_size))
                        except OSError: pass
        except PermissionError:
            pass
    walk(target_dir)
    return found


def category_for(path, ext_map, strategy):
    if strategy == "ext":
        return ext_map.get(path.suffix.lower(), "Other")
    if strategy == "date":
        try:
            dt = time.localtime(path.stat().st_mtime)
            return f"{dt.tm_year}-{dt.tm_mon:02d}"
        except Exception: return "Other"
    if strategy == "size":
        try: sz = path.stat().st_size
        except Exception: return "Other"
        if sz < 1024 * 1024: return "Small (<1MB)"
        if sz < 100 * 1024 * 1024: return "Medium (1-100MB)"
        return "Large (100MB+)"
    if strategy == "alpha":
        s = path.stem[:1].upper()
        return s if s.isalpha() else "#"
    return "Other"


def preview_categories(target_dir, recursive, only=None, skip=None, ignore=None):
    cats = set(get_categories().keys()) | {"Other", "Duplicates"}
    files = scan_files(target_dir, recursive, cats, ignore)
    if not files: return None
    em = build_ext_map(); strat = get_strategy()
    counts = defaultdict(int); total_bytes = 0
    for p, sz in files:
        c = em.get(p.suffix.lower(), "Other") if strat == "ext" \
            else category_for(p, em, strat)
        if only is not None and c not in only: continue
        if skip is not None and c in skip: continue
        counts[c] += 1; total_bytes += sz
    if not counts: return None
    return {"total": sum(counts.values()), "counts": dict(counts),
            "total_bytes": total_bytes}


def sort_directory(target_dir, recursive=False, check_dupes=True, dry_run=False,
                   only_categories=None, skip_categories=None,
                   strategy="ext", ignore_patterns=None,
                   on_progress=None, on_log=None, cancel_event=None):
    t0 = time.perf_counter()
    em = build_ext_map()
    cat_names = set(get_categories().keys()) | {"Other", "Duplicates",
                                                 "Small (<1MB)", "Medium (1-100MB)",
                                                 "Large (100MB+)"}
    files = scan_files(target_dir, recursive, cat_names, ignore_patterns)

    if only_categories or skip_categories:
        filtered = []
        for p, sz in files:
            cat = em.get(p.suffix.lower(), "Other") if strategy == "ext" \
                  else category_for(p, em, strategy)
            if only_categories and cat not in only_categories: continue
            if skip_categories and cat in skip_categories: continue
            filtered.append((p, sz))
        files = filtered

    if not files:
        return {"moved": 0, "dupes": 0, "total_bytes": 0, "errors": [],
                "elapsed_ms": 0, "empty": True, "cancelled": False, "summary": {}}

    size_groups = defaultdict(list)
    if check_dupes:
        for p, sz in files: size_groups[sz].append(p)
    candidates = [f for g in size_groups.values() if len(g) > 1 for f in g]
    file_hashes = {}
    if check_dupes and candidates:
        with ThreadPoolExecutor(max_workers=4) as pool:
            fm = {pool.submit(get_file_hash, f): f for f in candidates}
            for fut in as_completed(fm):
                f = fm[fut]
                try: file_hashes[f] = fut.result()
                except Exception: pass

    seen_hashes = set(); moves = []; created_dirs = set()
    moved = dupes = total_bytes = 0; errors = []; cancelled = False
    summary = Counter()

    for idx, (item, sz) in enumerate(files, 1):
        if cancel_event and cancel_event.is_set():
            cancelled = True; break
        category = None
        if item in file_hashes:
            h = file_hashes[item]
            if h in seen_hashes:
                category = "Duplicates"; dupes += 1
            else: seen_hashes.add(h)
        if category is None:
            category = category_for(item, em, strategy)
        if not dry_run:
            cat_dir = target_dir / category
            if category not in created_dirs:
                try:
                    cat_dir.mkdir(exist_ok=True); created_dirs.add(category)
                except Exception as e:
                    errors.append(f"{item.name}: {e}")
                    if on_log: on_log(f"[err] {item.name}: {e}")
                    continue
            dest = get_unique_path(cat_dir, item.name)
            try:
                os.replace(item, dest)
                moves.append({"from": str(item), "to": str(dest)})
            except Exception as e:
                errors.append(f"{item.name}: {e}")
                if on_log: on_log(f"[err] {item.name}: {e}")
                continue
        moved += 1; total_bytes += sz; summary[category] += 1
        if on_log and idx <= 250:
            on_log(f"{'~ ' if dry_run else '→ '}{item.name} [{category}]")
        if on_progress:
            on_progress(idx, len(files), moved, dupes, total_bytes)

    if recursive and not dry_run:
        try:
            for folder in sorted(target_dir.rglob("*"), reverse=True):
                if (folder.is_dir() and folder.name not in cat_names
                        and not any(folder.iterdir())):
                    folder.rmdir()
        except Exception: pass

    if not dry_run and moves:
        try:
            hp = target_dir / HISTORY_FILE
            data = read_history_v2(hp) if hp.exists() else None
            if data is None: data = {"version": 2, "operations": []}
            data["operations"].append({
                "id": f"op-{int(time.time()*1000)}",
                "timestamp": time.time(), "strategy": strategy,
                "moved": moved, "total_bytes": total_bytes,
                "target_dir": str(target_dir), "moves": moves,
            })
            hp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except Exception: pass

    return {"moved": moved, "dupes": dupes, "total_bytes": total_bytes,
            "errors": errors, "cancelled": cancelled,
            "elapsed_ms": round((time.perf_counter()-t0)*1000, 1),
            "empty": False, "summary": dict(summary)}


def read_history_v2(path):
    try: data = json.loads(path.read_text(encoding="utf-8"))
    except Exception: return None
    if isinstance(data, list):
        return {"version": 2, "operations": [{"id": "legacy", "timestamp": 0,
                                              "moves": data,
                                              "target_dir": str(path.parent)}]}
    if isinstance(data, dict) and "operations" in data: return data
    return None


def undo_directory(target_dir, count=1):
    t0 = time.perf_counter()
    hp = target_dir / HISTORY_FILE
    if not hp.exists():
        return {"restored": 0, "elapsed_ms": 0, "error": "no_history", "ops": 0}
    data = read_history_v2(hp)
    if not data or not data.get("operations"):
        return {"restored": 0, "elapsed_ms": 0, "error": "no_history", "ops": 0}
    ops = data["operations"]; n = min(count, len(ops))
    popped = ops[-n:][::-1]; restored = 0
    for op in popped:
        for m in reversed(op.get("moves", [])):
            try:
                src, dst = Path(m["to"]), Path(m["from"])
                if src.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(src, dst); restored += 1
            except Exception: pass
    data["operations"] = ops[:-n]
    if data["operations"]:
        hp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    else:
        try: hp.unlink()
        except Exception: pass
    for cat in list(get_categories().keys()) + ["Other", "Duplicates",
                                                 "Small (<1MB)", "Medium (1-100MB)",
                                                 "Large (100MB+)"]:
        cd = target_dir / cat
        try:
            if cd.exists() and not any(cd.iterdir()): cd.rmdir()
        except Exception: pass
    return {"restored": restored,
            "elapsed_ms": round((time.perf_counter()-t0)*1000, 1), "ops": n}


def compute_stats(target_dir, recursive=False, ignore=None):
    cats = set(get_categories().keys()) | {"Other", "Duplicates"}
    files = scan_files(target_dir, recursive, cats, ignore)
    em = build_ext_map()
    total_bytes = 0; by_cat = Counter(); by_ext = Counter()
    sizes = [0, 0, 0, 0, 0]; largest = []
    for p, sz in files:
        total_bytes += sz
        by_cat[em.get(p.suffix.lower(), "Other")] += 1
        by_ext[p.suffix.lower() or "(none)"] += 1
        if sz < 1024: sizes[0] += 1
        elif sz < 1024*1024: sizes[1] += 1
        elif sz < 10*1024*1024: sizes[2] += 1
        elif sz < 100*1024*1024: sizes[3] += 1
        else: sizes[4] += 1
        largest.append((sz, p.name))
    largest.sort(reverse=True)
    return {"total_files": len(files), "total_bytes": total_bytes,
            "by_category": dict(by_cat), "by_extension": dict(by_ext),
            "size_buckets": sizes, "largest": largest[:5]}


# ══════════════════════════════════════════════════════════
#  TWEEN
# ══════════════════════════════════════════════════════════
class Tween:
    _jobs = {}
    @staticmethod
    def ease(t): return 1 - pow(1 - t, 3)
    @classmethod
    def animate(cls, w, key, s, e, dur, cb):
        if key in cls._jobs:
            try: w.after_cancel(cls._jobs[key])
            except Exception: pass
        steps = max(1, dur // 16); step = 0
        def tick():
            nonlocal step
            step += 1
            t = min(1.0, step / steps)
            cb(s + (e - s) * cls.ease(t))
            if t < 1.0: cls._jobs[key] = w.after(16, tick)
            else: cls._jobs.pop(key, None)
        cls._jobs[key] = w.after(16, tick)


# ══════════════════════════════════════════════════════════
#  GUI
# ══════════════════════════════════════════════════════════
if _GUI_OK:

    class Dialog(ctk.CTkToplevel):
        def __init__(self, parent, kind, title, message, buttons, on_result=None):
            super().__init__(parent)
            self._cb = on_result; self._closed = False
            self.withdraw(); self.overrideredirect(True)
            try: self.transient(parent)
            except Exception: pass
            self.configure(fg_color="#18181b")
            accent = {"info":"#3b82f6","warning":"#f59e0b","error":"#ef4444",
                      "success":"#10b981","confirm":"#3b82f6"}.get(kind, "#3b82f6")
            self.grid_columnconfigure(0, weight=1)
            hdr = ctk.CTkFrame(self, fg_color="transparent")
            hdr.grid(row=0, column=0, padx=26, pady=(22, 10), sticky="ew")
            ctk.CTkFrame(hdr, width=4, height=22, fg_color=accent,
                         corner_radius=2).pack(side="left", padx=(0, 12))
            ctk.CTkLabel(hdr, text=title,
                         font=ctk.CTkFont(size=15, weight="bold"),
                         text_color="#e4e4e7").pack(side="left")
            ctk.CTkLabel(self, text=message, font=ctk.CTkFont(size=12),
                         text_color="#a1a1aa", wraplength=460, justify="left"
                         ).grid(row=1, column=0, padx=26, pady=(0, 22), sticky="w")
            br = ctk.CTkFrame(self, fg_color="transparent")
            br.grid(row=2, column=0, padx=26, pady=(0, 22), sticky="e")
            for i, (txt, val, style) in enumerate(buttons):
                if style == "primary": fg, hov, tc = "#3b82f6", "#2563eb", "#fff"
                elif style == "danger": fg, hov, tc = "#ef4444", "#dc2626", "#fff"
                else: fg, hov, tc = "#27272a", "#3f3f46", "#d4d4d8"
                ctk.CTkButton(br, text=txt, width=110, height=34, corner_radius=6,
                              fg_color=fg, hover_color=hov, text_color=tc,
                              font=ctk.CTkFont(size=12,
                                               weight="bold" if style!="secondary" else "normal"),
                              command=lambda v=val: self._finish(v)
                              ).pack(side="left", padx=(0, 8) if i < len(buttons)-1 else 0)
            self.bind("<Escape>", lambda e: self._finish(None))
            self.update_idletasks()
            pw = parent.winfo_width(); ph = parent.winfo_height()
            px = parent.winfo_rootx(); py = parent.winfo_rooty()
            w = self.winfo_reqwidth(); h = self.winfo_reqheight()
            self.geometry(f"{w}x{h}+{px+(pw-w)//2}+{py+(ph-h)//2}")
            self.deiconify(); self.lift()
            try: self.grab_set()
            except Exception: pass
            self.focus_force()
            try:
                self.attributes("-alpha", 0.0)
                Tween.animate(self, "dlg_a", 0.0, 1.0, 200,
                              lambda a: self.attributes("-alpha", a))
            except Exception: pass

        def _finish(self, r):
            if self._closed: return
            self._closed = True
            try: self.grab_release()
            except Exception: pass
            try: self.destroy()
            except Exception: pass
            if self._cb: self._cb(r)

    class Prompt(ctk.CTkToplevel):
        def __init__(self, parent, title, label, initial="", on_result=None):
            super().__init__(parent)
            self._cb = on_result; self._closed = False
            self.withdraw(); self.overrideredirect(True)
            try: self.transient(parent)
            except Exception: pass
            self.configure(fg_color="#18181b")
            self.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(self, text=title,
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color="#e4e4e7").grid(row=0, column=0, padx=24,
                                                     pady=(20, 8), sticky="w")
            ctk.CTkLabel(self, text=label, font=ctk.CTkFont(size=12),
                         text_color="#a1a1aa").grid(row=1, column=0, padx=24,
                                                    pady=(0, 6), sticky="w")
            self.entry = ctk.CTkEntry(self, width=340, height=34,
                                      fg_color="#0d0d0f", border_color="#3f3f46",
                                      text_color="#f4f4f5")
            self.entry.grid(row=2, column=0, padx=24, pady=(0, 16), sticky="ew")
            self.entry.insert(0, initial)
            br = ctk.CTkFrame(self, fg_color="transparent")
            br.grid(row=3, column=0, padx=24, pady=(0, 20), sticky="e")
            ctk.CTkButton(br, text="Cancel", width=90, height=32,
                          fg_color="#27272a", hover_color="#3f3f46",
                          text_color="#d4d4d8", command=lambda: self._finish(None)
                          ).pack(side="left", padx=(0, 8))
            ctk.CTkButton(br, text="OK", width=90, height=32,
                          fg_color="#3b82f6", hover_color="#2563eb",
                          text_color="#fff", command=lambda: self._finish(self.entry.get())
                          ).pack(side="left")
            self.entry.bind("<Return>", lambda e: self._finish(self.entry.get()))
            self.bind("<Escape>", lambda e: self._finish(None))
            self.update_idletasks()
            pw = parent.winfo_width(); ph = parent.winfo_height()
            px = parent.winfo_rootx(); py = parent.winfo_rooty()
            w = self.winfo_reqwidth(); h = self.winfo_reqheight()
            self.geometry(f"{w}x{h}+{px+(pw-w)//2}+{py+(ph-h)//2}")
            self.deiconify()
            try: self.grab_set()
            except Exception: pass
            self.entry.focus()
            try:
                self.attributes("-alpha", 0.0)
                Tween.animate(self, "pd_a", 0.0, 1.0, 180,
                              lambda a: self.attributes("-alpha", a))
            except Exception: pass

        def _finish(self, v):
            if self._closed: return
            self._closed = True
            try: self.grab_release()
            except Exception: pass
            try: self.destroy()
            except Exception: pass
            if self._cb: self._cb(v)

    class RulesEditor(ctk.CTkToplevel):
        def __init__(self, parent, lang, on_save=None):
            super().__init__(parent)
            self._cb = on_save; self._closed = False; self.lang = lang
            self._cats = {k: set(v) for k, v in get_categories().items()}
            self._current = None
            def t(k, **kw): return _t(self.lang, k, **kw)
            self.title(t("rules_title"))
            self.geometry("800x680")
            self.configure(fg_color="#121214")
            try: self.transient(parent)
            except Exception: pass
            self.grid_columnconfigure(0, weight=1)
            self.grid_rowconfigure(2, weight=1)
            hdr = ctk.CTkFrame(self, fg_color="#18181b", corner_radius=0)
            hdr.grid(row=0, column=0, sticky="ew")
            hdr.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(hdr, text="⚙ " + t("rules_title"),
                         font=ctk.CTkFont(size=16, weight="bold"),
                         text_color="#e4e4e7").grid(row=0, column=0, sticky="w",
                                                     padx=18, pady=12)

            # Selector + actions
            sel = ctk.CTkFrame(self, fg_color="transparent")
            sel.grid(row=1, column=0, sticky="ew", padx=18, pady=(12, 8))
            sel.grid_columnconfigure(0, weight=1)
            self.combo = ctk.CTkComboBox(sel, values=sorted(self._cats.keys()),
                                          height=34, fg_color="#18181b",
                                          border_color="#27272a", button_color="#27272a",
                                          dropdown_fg_color="#18181b",
                                          text_color="#e4e4e7",
                                          font=ctk.CTkFont(size=12),
                                          command=self._select)
            self.combo.grid(row=0, column=0, sticky="ew", padx=(0, 8))
            ctk.CTkButton(sel, text=t("rules_add_cat"), width=90, height=34,
                          fg_color="#27272a", hover_color="#3f3f46",
                          text_color="#e4e4e7", command=self._add
                          ).grid(row=0, column=1, padx=(0, 6))
            self.del_btn = ctk.CTkButton(sel, text=t("rules_delete_cat"),
                                          width=100, height=34,
                                          fg_color="#27272a", hover_color="#7f1d1d",
                                          text_color="#fca5a5", command=self._delete)
            self.del_btn.grid(row=0, column=2)

            # Templates row
            tpl_row = ctk.CTkFrame(self, fg_color="transparent")
            tpl_row.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 6))
            ctk.CTkLabel(tpl_row, text=t("rules_templates") + ":",
                         font=ctk.CTkFont(size=11), text_color="#71717a"
                         ).pack(side="left", padx=(0, 8))
            for name in RULE_TEMPLATES:
                ctk.CTkButton(
                    tpl_row, text=name, width=90, height=26, corner_radius=4,
                    fg_color="#27272a", hover_color="#3f3f46",
                    text_color="#d4d4d8", font=ctk.CTkFont(size=11),
                    command=lambda n=name: self._load_template(n),
                ).pack(side="left", padx=(0, 4))

            # Editor
            ed = ctk.CTkFrame(self, fg_color="#18181b", border_width=1,
                              border_color="#27272a", corner_radius=6)
            ed.grid(row=3, column=0, sticky="nsew", padx=18, pady=8)
            self.grid_rowconfigure(3, weight=1)
            ed.grid_columnconfigure(0, weight=1)
            ed.grid_rowconfigure(2, weight=1)
            ctk.CTkLabel(ed, text=t("rules_extensions"),
                         font=ctk.CTkFont(size=12, weight="bold"),
                         text_color="#a1a1aa").grid(row=0, column=0, sticky="w",
                                                     padx=14, pady=(10, 4))
            self.ext_box = ctk.CTkTextbox(ed, fg_color="#0d0d0f", border_width=1,
                                           border_color="#27272a", text_color="#e4e4e7",
                                           font=ctk.CTkFont(family="JetBrains Mono", size=11),
                                           corner_radius=4)
            self.ext_box.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 10))
            ctk.CTkLabel(ed, text=t("rules_conflict_note"),
                         font=ctk.CTkFont(size=10), text_color="#52525b"
                         ).grid(row=3, column=0, sticky="w", padx=14, pady=(0, 10))

            # Footer
            ft = ctk.CTkFrame(self, fg_color="transparent")
            ft.grid(row=4, column=0, sticky="ew", padx=18, pady=(8, 14))
            ft.grid_columnconfigure(0, weight=1)
            ctk.CTkButton(ft, text=t("rules_reset"), width=140, height=34,
                          fg_color="#18181b", hover_color="#27272a",
                          border_width=1, border_color="#3f3f46",
                          text_color="#d4d4d8", command=self._reset
                          ).grid(row=0, column=0, sticky="w")
            bg = ctk.CTkFrame(ft, fg_color="transparent")
            bg.grid(row=0, column=1, sticky="e")
            ctk.CTkButton(bg, text=t("cancel"), width=100, height=34,
                          fg_color="#18181b", hover_color="#27272a",
                          border_width=1, border_color="#3f3f46",
                          text_color="#d4d4d8", command=self._cancel
                          ).pack(side="left", padx=(0, 8))
            ctk.CTkButton(bg, text=t("save"), width=110, height=34,
                          fg_color="#3b82f6", hover_color="#2563eb",
                          text_color="#fff",
                          font=ctk.CTkFont(size=12, weight="bold"),
                          command=self._save).pack(side="left")
            self.bind("<Escape>", lambda e: self._cancel())
            if self._cats:
                first = sorted(self._cats.keys())[0]
                self.combo.set(first); self._load(first)
            try: self.grab_set()
            except Exception: pass
            try:
                self.attributes("-alpha", 0.0)
                Tween.animate(self, "re_a", 0.0, 1.0, 220,
                              lambda a: self.attributes("-alpha", a))
            except Exception: pass

        def _select(self, c):
            self._store()
            if c in self._cats: self._load(c)

        def _store(self):
            if self._current and self._current in self._cats:
                self._cats[self._current] = parse_exts(
                    self.ext_box.get("1.0", "end").strip())

        def _load(self, n):
            self._current = n
            if n in self._cats:
                self.ext_box.delete("1.0", "end")
                self.ext_box.insert("1.0", ", ".join(sorted(self._cats[n])))
            self.del_btn.configure(state="normal")

        def _add(self):
            def cb(name):
                if not name or not name.strip(): return
                name = name.strip()
                if name in self._cats: return
                self._store()
                self._cats[name] = set()
                self.combo.configure(values=sorted(self._cats.keys()))
                self.combo.set(name); self._load(name)
            Prompt(self, _t(self.lang, "rules_new_name_title"),
                   _t(self.lang, "rules_new_name_label"), on_result=cb)

        def _delete(self):
            if not self._current: return
            n = self._current; c = len(self._cats[n])
            def cb(ok):
                if not ok: return
                self._cats.pop(n, None)
                self._current = None
                self.combo.configure(values=sorted(self._cats.keys()))
                if self._cats:
                    f = sorted(self._cats.keys())[0]
                    self.combo.set(f); self._load(f)
            Dialog(self, "confirm", _t(self.lang, "rules_confirm_delete_title"),
                   _t(self.lang, "rules_confirm_delete_msg", name=n, count=c),
                   [(_t(self.lang, "cancel"), False, "secondary"),
                    (_t(self.lang, "continue_"), True, "danger")], on_result=cb)

        def _reset(self):
            def cb(ok):
                if not ok: return
                self._cats = {k: set(v) for k, v in DEFAULT_CATEGORIES.items()}
                self._current = None
                self.combo.configure(values=sorted(self._cats.keys()))
                f = sorted(self._cats.keys())[0]
                self.combo.set(f); self._load(f)
            Dialog(self, "confirm", _t(self.lang, "rules_reset_confirm_title"),
                   _t(self.lang, "rules_reset_confirm_msg"),
                   [(_t(self.lang, "cancel"), False, "secondary"),
                    (_t(self.lang, "continue_"), True, "primary")], on_result=cb)

        def _load_template(self, name):
            keep = RULE_TEMPLATES.get(name, [])
            if not keep: return
            # Store current edits for kept categories
            self._store()
            kept = {}
            for k in keep:
                if k in self._cats:
                    kept[k] = set(self._cats[k])
                elif k in DEFAULT_CATEGORIES:
                    kept[k] = set(DEFAULT_CATEGORIES[k])
            def cb(ok):
                if not ok: return
                self._cats = kept
                self._current = None
                self.combo.configure(values=sorted(self._cats.keys()))
                if self._cats:
                    f = sorted(self._cats.keys())[0]
                    self.combo.set(f); self._load(f)
            Dialog(self, "confirm",
                   _t(self.lang, "rules_tpl_confirm_title"),
                   _t(self.lang, "rules_tpl_confirm_msg",
                       name=name, cats=", ".join(keep)),
                   [(_t(self.lang, "cancel"), False, "secondary"),
                    (_t(self.lang, "continue_"), True, "primary")], on_result=cb)

        def _save(self):
            self._store()
            set_categories(self._cats)
            if self._cb: self._cb(self._cats)
            self._cancel()

        def _cancel(self):
            if self._closed: return
            self._closed = True
            try: self.grab_release()
            except Exception: pass
            try: self.destroy()
            except Exception: pass

    class Tooltip:
        def __init__(self, w, getter, delay=400):
            self.w = w; self.getter = getter; self.delay = delay
            self._after = None; self._tip = None
            w.bind("<Enter>", self._enter, add="+")
            w.bind("<Leave>", self._leave, add="+")
        def _enter(self, _e): self._after = self.w.after(self.delay, self._show)
        def _leave(self, _e):
            if self._after:
                try: self.w.after_cancel(self._after)
                except Exception: pass
                self._after = None
            self._hide()
        def _show(self):
            t = self.getter()
            if not t: return
            try:
                x = self.w.winfo_rootx() + 10
                y = self.w.winfo_rooty() + self.w.winfo_height() + 6
                self._tip = ctk.CTkToplevel(self.w)
                self._tip.wm_overrideredirect(True)
                self._tip.wm_geometry(f"+{x}+{y}")
                self._tip.attributes("-topmost", True)
                ctk.CTkLabel(self._tip, text=t, fg_color="#27272a",
                             text_color="#e4e4e7", corner_radius=4,
                             font=ctk.CTkFont(size=11), padx=8, pady=4).pack()
            except Exception: pass
        def _hide(self):
            if self._tip:
                try: self._tip.destroy()
                except Exception: pass
                self._tip = None

    class TrayManager:
        """pystray wrapper with explicit backend forcing."""
        def __init__(self, app):
            self.app = app
            self._icon = None
            self._thread = None
            self._backend = None
            self._error = None
            self._prompted = False

        def _make_image(self, watching):
            # Bright, high-contrast icon that shows properly on all backends
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            if watching:
                bg = (59, 130, 246, 255); fg = (255, 255, 255, 255)
            else:
                bg = (100, 100, 110, 255); fg = (220, 220, 230, 255)
            # Solid circle
            d.ellipse([2, 2, 62, 62], fill=bg)
            # Pause bars
            d.rectangle([22, 18, 28, 46], fill=fg)
            d.rectangle([36, 18, 42, 46], fill=fg)
            return img

        def _safe_text(self, key, **kw):
            """Backend-safe text: UTF-8 for gtk/appindicator, latin-1 for xorg."""
            if self._backend in ("gtk", "appindicator"):
                return self.app.t(key, **kw)
            return _latin1_safe(_t("en", key, **kw))

        def _build_menu(self):
            app = self.app
            return pystray.Menu(
                pystray.MenuItem(
                    lambda item: self._safe_text("tray_hide")
                                  if app.is_visible()
                                  else self._safe_text("tray_show"),
                    lambda icon, item: self._toggle_visible(),
                    default=True),
                pystray.MenuItem(
                    lambda item: self._safe_text("tray_watch_off")
                                  if app._watching
                                  else self._safe_text("tray_watch_on"),
                    lambda icon, item: self._toggle_watch()),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(
                    lambda item: self._safe_text("tray_quit"),
                    lambda icon, item: self._quit()),
            )

        def _toggle_visible(self):
            if self.app.is_visible(): self.app.withdraw()
            else:
                self.app.deiconify(); self.app.lift(); self.app.focus_force()

        def _toggle_watch(self):
            if self.app._watching: self.app._stop_watch()
            else: self.app._start_watch()

        def _quit(self):
            try: self.app._shutdown()
            except Exception: pass

        def _tooltip(self):
            if self.app._watching:
                target = self.app._watch_target
                return self._safe_text("tray_tooltip_watching",
                                       path=str(target) if target else "...")
            return self._safe_text("tray_tooltip_idle")

        def start(self):
            if self._icon is not None:
                return True
            try:
                img = self._make_image(self.app._watching)
                menu = self._build_menu()
                title = self._safe_text("tray_tooltip_idle")
                icon, backend = create_tray_icon("shuffle", img, title, menu)
                self._icon = icon
                self._backend = backend
            except Exception as e:
                self._error = str(e)
                return False
            self._thread = threading.Thread(
                target=self._run, daemon=True)
            self._thread.start()
            return True

        def _run(self):
            try:
                self._icon.run()
            except Exception as e:
                self._error = str(e)

        def update(self):
            if self._icon is None: return
            try:
                self._icon.icon = self._make_image(self.app._watching)
                self._icon.title = self._tooltip()
                self._icon.update_menu()
            except Exception: pass

        def stop(self):
            if self._icon is not None:
                try: self._icon.stop()
                except Exception: pass
                self._icon = None

    # ── Command palette ──────────────────────────────────
    class CommandPalette(ctk.CTkToplevel):
        def __init__(self, parent, catalog, title, placeholder, on_pick,
                     empty_msg="No matches"):
            super().__init__(parent)
            self._catalog = list(catalog)
            self._filtered = list(self._catalog)
            self._on_pick = on_pick
            self._idx = 0; self._closed = False
            self._empty = empty_msg
            self.withdraw()
            self.overrideredirect(True)
            self.configure(fg_color="#18181b")
            self.geometry("560x440")
            self.grid_columnconfigure(0, weight=1)
            self.grid_rowconfigure(1, weight=1)

            top = ctk.CTkFrame(self, fg_color="transparent")
            top.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 6))
            top.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(top, text=title,
                         font=ctk.CTkFont(size=12, weight="bold"),
                         text_color="#71717a").grid(row=0, column=0, sticky="w")
            self.search = ctk.CTkEntry(
                self, placeholder_text=placeholder, height=36,
                fg_color="#0d0d0f", border_color="#3f3f46",
                text_color="#f4f4f5", font=ctk.CTkFont(size=13))
            self.search.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
            self.search.bind("<KeyRelease>", self._on_key)
            self.search.bind("<Return>", self._enter)
            self.search.bind("<Up>", self._prev)
            self.search.bind("<Down>", self._next)
            self.search.bind("<Escape>", lambda e: self._cancel())

            self.list = ctk.CTkScrollableFrame(
                self, fg_color="transparent",
                scrollbar_button_color="#27272a",
                scrollbar_button_hover_color="#3f3f46")
            self.list.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))

            self._rebuild()
            self._center(parent)
            self.deiconify()
            try: self.grab_set()
            except Exception: pass
            self.search.focus()

        def _center(self, parent):
            parent.update_idletasks()
            pw = parent.winfo_width(); ph = parent.winfo_height()
            px = parent.winfo_rootx(); py = parent.winfo_rooty()
            w, h = 560, 440
            self.geometry(f"{w}x{h}+{px+(pw-w)//2}+{py+(ph-h)//2}")

        def _on_key(self, event):
            if event.keysym in ("Return", "Escape", "Up", "Down"): return
            q = self.search.get().lower().strip()
            if not q:
                self._filtered = list(self._catalog)
            else:
                scored = []
                for item in self._catalog:
                    name, desc, full = item[0], item[1], item[2]
                    s = 0
                    if q in name.lower(): s += 10
                    if q in desc.lower(): s += 5
                    if q in full.lower(): s += 3
                    if s: scored.append((s, item))
                scored.sort(key=lambda x: -x[0])
                self._filtered = [x[1] for x in scored]
            self._idx = 0
            self._rebuild()

        def _rebuild(self):
            for w in self.list.winfo_children(): w.destroy()
            if not self._filtered:
                ctk.CTkLabel(self.list, text=self._empty,
                             text_color="#71717a").pack(pady=20)
                return
            for i, item in enumerate(self._filtered):
                name, desc, full = item[0], item[1], item[2]
                selected = (i == self._idx)
                fg = "#27272a" if selected else "transparent"
                row = ctk.CTkFrame(self.list, fg_color=fg, corner_radius=4,
                                   height=48)
                row.pack(fill="x", pady=2)
                row.pack_propagate(False)
                ctk.CTkLabel(row, text=full,
                             font=ctk.CTkFont(family="JetBrains Mono",
                                              size=12, weight="bold"),
                             text_color="#e4e4e7", anchor="w"
                             ).pack(fill="x", padx=12, pady=(6, 0))
                ctk.CTkLabel(row, text=desc, font=ctk.CTkFont(size=10),
                             text_color="#71717a", anchor="w"
                             ).pack(fill="x", padx=12, pady=(0, 6))
                for w in row.winfo_children():
                    w.bind("<Button-1>", lambda e, idx=i: self._pick(idx))
                row.bind("<Button-1>", lambda e, idx=i: self._pick(idx))

        def _next(self, e=None):
            if self._filtered:
                self._idx = (self._idx + 1) % len(self._filtered)
                self._rebuild()
            return "break"

        def _prev(self, e=None):
            if self._filtered:
                self._idx = (self._idx - 1) % len(self._filtered)
                self._rebuild()
            return "break"

        def _enter(self, e=None):
            if self._filtered: self._pick(self._idx)
            return "break"

        def _pick(self, idx):
            if 0 <= idx < len(self._filtered):
                full = self._filtered[idx][2]
                self._cancel()
                self._on_pick(full)

        def _cancel(self):
            if self._closed: return
            self._closed = True
            try: self.grab_release()
            except Exception: pass
            try: self.destroy()
            except Exception: pass

    # ── Main app ─────────────────────────────────────────
    class FileSorterApp(ctk.CTk):
        def __init__(self):
            super().__init__()
            cfg = load_config()
            self.lang = cfg.get("language") or detect_lang()
            if self.lang not in T: self.lang = "en"

            self.grid_columnconfigure(0, weight=1)
            self.grid_rowconfigure(3, weight=1)
            self.configure(fg_color="#121214")
            self.geometry("940x740")
            self.minsize(820, 660)

            # State
            self.prog_val = 0.0
            self.stat_vals = [0, 0, 0]
            self._is_running = False
            self._run_dots = 0
            self._widgets_text = []
            self._cancel_evt = threading.Event()
            self._watching = False
            self._watch_target = None
            self._watched_files = set()
            self._watch_token = 0
            self._tray = None
            self._cmd_history = self._load_cmd_history()
            self._cmd_idx = len(self._cmd_history)
            self._cmd_draft = ""
            self._ac_popup = None

            opts = cfg.get("options", {})
            self.recursive_var = ctk.BooleanVar(value=opts.get("recursive", False))
            self.dupes_var = ctk.BooleanVar(value=opts.get("dedupe", True))
            self.dry_run_var = ctk.BooleanVar(value=opts.get("dry", False))

            get_categories()

            self._update_title()
            try:
                self.attributes("-alpha", 0.0)
                Tween.animate(self, "win_a", 0.0, 1.0, 240,
                              lambda a: self.attributes("-alpha", a))
            except Exception: pass

            self.build_ui()
            self._refresh_language()
            self._bind_shortcuts()
            self.protocol("WM_DELETE_WINDOW", self._shutdown)

            last = cfg.get("last_directory")
            if last:
                self.path_entry.delete(0, "end")
                self.path_entry.insert(0, last)

        # ── i18n ─────────────────────────────────────────
        def t(self, k, **kw): return _t(self.lang, k, **kw)
        def _reg(self, w, k, **kw):
            self._widgets_text.append((w, k, kw)); return w

        def _refresh_language(self):
            for w, k, kw in self._widgets_text:
                try:
                    if k == "__placeholder__":
                        w.configure(placeholder_text=self.t("path_placeholder"))
                    elif k == "__cmd_placeholder__":
                        w.configure(placeholder_text=self.t("cmd_placeholder"))
                    elif k == "__rules_count__":
                        w.configure(text=self.t("rules_count", n=total_ext_count()))
                    else:
                        w.configure(text=self.t(k, **kw))
                except Exception: pass
            self._update_title()
            self._update_status()
            try:
                self.lang_combo.set("Русский" if self.lang == "ru" else "English")
            except Exception: pass
            if self._tray: self._tray.update()

        def _set_lang(self, choice):
            c = (choice or "").strip()
            nl = "ru" if c == "Русский" else ("en" if c == "English" else None)
            if not nl or nl == self.lang: return
            self.lang = nl
            cfg = load_config(); cfg["language"] = nl; save_config(cfg)
            self._refresh_language()
            self.log(f"[lang] {'Русский' if nl=='ru' else 'English'}", "warn")

        def _update_title(self):
            try:
                base = self.t("app_title")
                if self._watching and self._watch_target:
                    self.title(self.t("title_watching",
                                       dir=self._watch_target.name, base=base))
                else:
                    self.title(base)
            except Exception: pass

        # ── build ────────────────────────────────────────
        def build_ui(self):
            # Header
            hdr = ctk.CTkFrame(self, fg_color="#18181b", corner_radius=0)
            hdr.grid(row=0, column=0, sticky="ew")
            hdr.grid_columnconfigure(0, weight=1)
            left = ctk.CTkFrame(hdr, fg_color="transparent")
            left.grid(row=0, column=0, sticky="w", padx=18, pady=10)
            ctk.CTkLabel(left, text="🧩",
                         font=ctk.CTkFont(size=18)).pack(side="left", padx=(0, 8))
            self._reg(ctk.CTkLabel(left, text="",
                                    font=ctk.CTkFont(size=16, weight="bold"),
                                    text_color="#e4e4e7"),
                      "header_title").pack(side="left")

            right = ctk.CTkFrame(hdr, fg_color="transparent")
            right.grid(row=0, column=1, sticky="e", padx=14, pady=6)

            self.lang_combo = ctk.CTkComboBox(
                right, values=["English", "Русский"], width=100, height=28,
                fg_color="#27272a", border_color="#3f3f46",
                button_color="#3f3f46", text_color="#e4e4e7",
                font=ctk.CTkFont(size=12), command=self._set_lang)
            self.lang_combo.set("Русский" if self.lang == "ru" else "English")
            self.lang_combo.pack(side="left", padx=(0, 6))
            Tooltip(self.lang_combo, lambda: self.t("tooltip_lang"))

            self.rules_btn = ctk.CTkButton(
                right, text="", width=120, height=28, corner_radius=5,
                fg_color="#27272a", hover_color="#3f3f46",
                border_width=1, border_color="#3f3f46",
                text_color="#e4e4e7", font=ctk.CTkFont(size=12),
                command=self._open_rules)
            self.rules_btn.pack(side="left", padx=(0, 6))
            self._widgets_text.append((self.rules_btn, "__rules_count__", {}))
            Tooltip(self.rules_btn, lambda: self.t("tooltip_rules"))

            # Tray button - clear blue so it stands out
            self.tray_btn = ctk.CTkButton(
                right, text="Hide", width=64, height=28, corner_radius=5,
                fg_color="#3b82f6", hover_color="#2563eb",
                border_width=0, text_color="#ffffff",
                font=ctk.CTkFont(size=11, weight="bold"),
                command=self._hide_to_tray)
            self.tray_btn.pack(side="left", padx=(0, 6))
            Tooltip(self.tray_btn, lambda: self.t("tooltip_hide_to_tray"))

            self.count_combo = ctk.CTkComboBox(
                right, values=["25","100","500","1000"], width=68, height=28,
                fg_color="#27272a", border_color="#3f3f46",
                button_color="#3f3f46", text_color="#e4e4e7",
                font=ctk.CTkFont(size=12))
            self.count_combo.set("100")
            self.count_combo.pack(side="left", padx=(0, 6))

            self.sandbox_btn = ctk.CTkButton(
                right, text="", width=90, height=28, corner_radius=5,
                fg_color="#27272a", hover_color="#3f3f46",
                border_width=1, border_color="#3f3f46",
                text_color="#e4e4e7", font=ctk.CTkFont(size=12),
                command=self.setup_demo)
            self.sandbox_btn.pack(side="left")
            self._reg(self.sandbox_btn, "generate_sandbox")
            Tooltip(self.sandbox_btn, lambda: self.t("tooltip_sandbox"))

            ctk.CTkFrame(self, height=1, fg_color="#27272a").grid(
                row=1, column=0, sticky="ew")

            # Path + options
            ctrl = ctk.CTkFrame(self, fg_color="transparent")
            ctrl.grid(row=2, column=0, sticky="ew", padx=18, pady=(12, 8))
            ctrl.grid_columnconfigure(0, weight=1)
            pr = ctk.CTkFrame(ctrl, fg_color="#18181b", border_width=1,
                              border_color="#27272a", corner_radius=6)
            pr.grid(row=0, column=0, sticky="ew")
            pr.grid_columnconfigure(0, weight=1)

            self.path_entry = ctk.CTkEntry(
                pr, placeholder_text="", height=34, fg_color="transparent",
                border_width=0, text_color="#f4f4f5",
                font=ctk.CTkFont(size=12))
            self.path_entry.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=2)
            self.path_entry.configure(placeholder_text=self.t("path_placeholder"))
            self._widgets_text.append((self.path_entry, "__placeholder__", {}))
            self.path_entry.bind("<Tab>", self._path_complete)

            self.browse_btn = ctk.CTkButton(
                pr, text="", width=72, height=26, corner_radius=4,
                fg_color="#27272a", hover_color="#3f3f46",
                text_color="#d4d4d8", font=ctk.CTkFont(size=12),
                command=self.browse_folder)
            self.browse_btn.grid(row=0, column=1, padx=(2, 2), pady=4)
            self._reg(self.browse_btn, "browse")
            Tooltip(self.browse_btn, lambda: self.t("tooltip_browse"))

            self.recent_combo = ctk.CTkComboBox(
                pr, values=["-"] + get_recent_dirs(),
                width=130, height=26, fg_color="#27272a",
                border_color="#3f3f46", button_color="#3f3f46",
                text_color="#d4d4d8", font=ctk.CTkFont(size=11),
                command=self._recent_selected)
            self.recent_combo.set("Recent ▾")
            self.recent_combo.grid(row=0, column=2, padx=(0, 2), pady=4)
            Tooltip(self.recent_combo, lambda: self.t("tooltip_recent"))

            self.open_btn = ctk.CTkButton(
                pr, text="📂", width=34, height=26, corner_radius=4,
                fg_color="#27272a", hover_color="#3f3f46",
                text_color="#d4d4d8", font=ctk.CTkFont(size=14),
                command=self._open_folder)
            self.open_btn.grid(row=0, column=3, padx=(0, 6), pady=4)
            Tooltip(self.open_btn, lambda: self.t("tooltip_open_folder"))

            opts = ctk.CTkFrame(ctrl, fg_color="transparent")
            opts.grid(row=1, column=0, sticky="w", pady=(10, 0))
            cs = {"checkbox_width": 16, "checkbox_height": 16, "corner_radius": 3,
                  "border_width": 1, "border_color": "#52525b",
                  "fg_color": "#3b82f6", "hover_color": "#2563eb",
                  "text_color": "#a1a1aa", "font": ctk.CTkFont(size=12)}
            self.cb_rec = ctk.CTkCheckBox(opts, text="",
                                           variable=self.recursive_var, **cs,
                                           command=self._save_options)
            self.cb_rec.pack(side="left", padx=(0, 18))
            self._reg(self.cb_rec, "recursive")
            Tooltip(self.cb_rec, lambda: self.t("tooltip_recursive"))

            self.cb_dup = ctk.CTkCheckBox(opts, text="",
                                           variable=self.dupes_var, **cs,
                                           command=self._save_options)
            self.cb_dup.pack(side="left", padx=(0, 18))
            self._reg(self.cb_dup, "dedupe")
            Tooltip(self.cb_dup, lambda: self.t("tooltip_dedupe"))

            self.cb_dry = ctk.CTkCheckBox(opts, text="",
                                           variable=self.dry_run_var, **cs,
                                           command=self._save_options)
            self.cb_dry.pack(side="left")
            self._reg(self.cb_dry, "dry_run")
            Tooltip(self.cb_dry, lambda: self.t("tooltip_dry_run"))

            # Log
            self.log_box = ctk.CTkTextbox(
                self, fg_color="#0d0d0f", border_width=1,
                border_color="#27272a", text_color="#c8c8d0",
                font=ctk.CTkFont(family="JetBrains Mono", size=11),
                corner_radius=6)
            self.log_box.grid(row=3, column=0, sticky="nsew", padx=18, pady=(6, 4))
            self.log_box.tag_config("error", foreground="#ef4444")
            self.log_box.tag_config("success", foreground="#10b981")
            self.log_box.tag_config("watch", foreground="#3b82f6")
            self.log_box.tag_config("warn", foreground="#f59e0b")
            self.log_box.tag_config("cmd", foreground="#a855f7")
            self.log_box.tag_config("dim", foreground="#52525b")
            self.log_box.tag_config("head", foreground="#e4e4e7")
            self.log(self.t("log_idle_welcome"))

            # Command row
            cmd_row = ctk.CTkFrame(self, fg_color="#0d0d0f", border_width=1,
                                   border_color="#27272a", corner_radius=6)
            cmd_row.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 6))
            cmd_row.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(cmd_row, text="❯",
                         font=ctk.CTkFont(size=15, weight="bold"),
                         text_color="#3b82f6").grid(row=0, column=0,
                                                     padx=(10, 6), pady=4)
            self.cmd_entry = ctk.CTkEntry(
                cmd_row, height=28, border_width=0, fg_color="transparent",
                text_color="#e4e4e7",
                font=ctk.CTkFont(family="JetBrains Mono", size=12))
            self.cmd_entry.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=4)
            self.cmd_entry.configure(placeholder_text=self.t("cmd_placeholder"))
            self._widgets_text.append((self.cmd_entry, "__cmd_placeholder__", {}))
            Tooltip(self.cmd_entry, lambda: self.t("tooltip_cmd"))
            self.cmd_entry.bind("<Return>", self._cmd_submit)
            self.cmd_entry.bind("<Up>", self._cmd_up)
            self.cmd_entry.bind("<Down>", self._cmd_down)
            self.cmd_entry.bind("<Tab>", self._cmd_tab)
            self.cmd_entry.bind("<Escape>", self._cmd_escape)
            self.cmd_entry.bind("<KeyRelease>", self._cmd_autocomplete)

            self.palette_btn = ctk.CTkButton(
                cmd_row, text="⌘", width=30, height=26, corner_radius=4,
                fg_color="#27272a", hover_color="#3f3f46",
                text_color="#3b82f6", font=ctk.CTkFont(size=14),
                command=self._open_palette)
            self.palette_btn.grid(row=0, column=2, padx=(0, 8), pady=4)
            Tooltip(self.palette_btn, lambda: self.t("tooltip_palette"))

            # Progress
            prog_row = ctk.CTkFrame(self, fg_color="transparent")
            prog_row.grid(row=5, column=0, sticky="ew", padx=18, pady=(0, 4))
            prog_row.grid_columnconfigure(0, weight=1)
            self.progress = ctk.CTkProgressBar(
                prog_row, height=4, fg_color="#27272a",
                progress_color="#3b82f6", corner_radius=2)
            self.progress.grid(row=0, column=0, sticky="ew", pady=(0, 4))
            self.progress.set(0)
            self.eta_lbl = ctk.CTkLabel(
                prog_row, text="",
                font=ctk.CTkFont(family="JetBrains Mono", size=10),
                text_color="#52525b")
            self.eta_lbl.grid(row=1, column=0, sticky="w")

            # Footer
            footer = ctk.CTkFrame(self, fg_color="transparent")
            footer.grid(row=6, column=0, sticky="ew", padx=18, pady=(0, 14))
            footer.grid_columnconfigure(0, weight=1)
            self.status_lbl = ctk.CTkLabel(
                footer, text="", text_color="#71717a",
                font=ctk.CTkFont(family="JetBrains Mono", size=11))
            self.status_lbl.grid(row=0, column=0, sticky="w")

            btns = ctk.CTkFrame(footer, fg_color="transparent")
            btns.grid(row=0, column=1, sticky="e")
            self.undo_btn = ctk.CTkButton(
                btns, text="", width=100, height=32, corner_radius=5,
                fg_color="#18181b", hover_color="#27272a",
                border_width=1, border_color="#3f3f46",
                text_color="#d4d4d8", font=ctk.CTkFont(size=12),
                command=self.undo_sort)
            self.undo_btn.pack(side="left", padx=(0, 8))
            self._reg(self.undo_btn, "rollback")
            Tooltip(self.undo_btn, lambda: self.t("tooltip_rollback"))

            self.sort_btn = ctk.CTkButton(
                btns, text="", width=150, height=32, corner_radius=5,
                fg_color="#3b82f6", hover_color="#2563eb",
                text_color="#fff", font=ctk.CTkFont(size=12, weight="bold"),
                command=self.start_sort)
            self.sort_btn.pack(side="left")
            self._reg(self.sort_btn, "execute_sort")
            Tooltip(self.sort_btn, lambda: self.t("tooltip_sort"))

        def _bind_shortcuts(self):
            self.bind("<Control-o>", lambda e: self.browse_folder())
            self.bind("<Control-Return>", lambda e: self.start_sort())
            self.bind("<Control-z>", lambda e: self.undo_sort())
            self.bind("<Control-period>", lambda e: self._do_cancel())
            self.bind("<Control-l>", lambda e: self.cmd_entry.focus_set())
            self.bind("<Control-Shift-P>", lambda e: self._open_palette())
            self.bind("<Control-Shift-p>", lambda e: self._open_palette())
            self.bind("<F1>", lambda e: self._open_palette())
            self.bind("<Control-r>", lambda e: self._open_history_search())

        def _save_options(self):
            cfg = load_config()
            cfg["options"] = {
                "recursive": self.recursive_var.get(),
                "dedupe": self.dupes_var.get(),
                "dry": self.dry_run_var.get(),
            }
            save_config(cfg)

        # ── status & log ────────────────────────────────
        def _update_status(self, m=None, d=None, b=None):
            if m is not None: self.stat_vals = [m, d, b]
            m, d, b = self.stat_vals
            self.status_lbl.configure(
                text=f"{self.t('status_sorted')}: {m}   •   "
                     f"{self.t('status_dupes')}: {d}   •   "
                     f"{self.t('status_volume')}: {format_size(b)}")

        def log(self, text, tag=None):
            if tag is None:
                low = text.lower()
                if text.startswith("[err") or text.startswith("[error"):
                    tag = "error"
                elif text.startswith("[watch"):
                    tag = "watch"
                elif text.startswith("→") or text.startswith("[rollback") \
                     or text.startswith("[sandbox") or text.startswith("[rules"):
                    tag = "success"
                elif text.startswith("›") or text.startswith("❯"):
                    tag = "cmd"
                elif text.startswith("[cancel") or text.startswith("[lang"):
                    tag = "warn"
            try:
                if tag:
                    self.log_box.insert("end", text + "\n", tag)
                else:
                    self.log_box.insert("end", text + "\n")
                self.log_box.see("end")
            except Exception: pass

        def log_lines(self, lines, tag=None):
            for l in lines: self.log(l, tag)

        def tween_ui(self, prog, m, d, b, dur=220):
            Tween.animate(self, "prog", self.prog_val, prog, dur, self.progress.set)
            self.prog_val = prog
            sm, sd, sb = self.stat_vals
            self.stat_vals = [m, d, b]
            def upd(t):
                self._update_status(
                    int(round(sm + (m - sm) * t)),
                    int(round(sd + (d - sd) * t)),
                    int(round(sb + (b - sb) * t)))
            Tween.animate(self, "stats", 0.0, 1.0, dur, upd)

        def _anim_dots(self):
            if not self._is_running: return
            self._run_dots = (self._run_dots + 1) % 4
            try: self.sort_btn.configure(text=self.t("running") + "." * self._run_dots)
            except Exception: pass
            self.after(400, self._anim_dots)

        # ── filesystem helpers ──────────────────────────
        def _remember_dir(self, p):
            cfg = load_config(); cfg["last_directory"] = str(p); save_config(cfg)
            recs = push_recent_dir(p)
            try: self.recent_combo.configure(values=["-"] + recs)
            except Exception: pass

        def _current_target(self):
            raw = self.path_entry.get().strip()
            if not raw: return None
            return Path(raw).expanduser().resolve()

        def browse_folder(self):
            f = filedialog.askdirectory()
            if f:
                self.path_entry.delete(0, "end")
                self.path_entry.insert(0, f)
                self._remember_dir(f)

        def _recent_selected(self, choice):
            if not choice or choice in ("-", "Recent ▾"): return
            p = Path(choice)
            if p.exists() and p.is_dir():
                self.path_entry.delete(0, "end")
                self.path_entry.insert(0, str(p))
                self._remember_dir(p)
            else:
                self.log(f"[warn] not found: {choice}")

        def _path_complete(self, event):
            text = self.path_entry.get()
            if not text: return "break"
            try:
                p = Path(text).expanduser()
                if text.endswith(("/", os.sep)):
                    base = p; prefix = ""
                else:
                    base = p.parent if p.parent.exists() else Path.cwd()
                    prefix = p.name
                opts = sorted([f.name for f in base.iterdir()
                               if f.name.startswith(prefix)])
                if not opts: return "break"
                if len(opts) == 1:
                    comp = str(base / opts[0])
                    if (base / opts[0]).is_dir(): comp += os.sep
                else:
                    lcp = opts[0]
                    for o in opts[1:]:
                        while not o.startswith(lcp): lcp = lcp[:-1]
                    comp = str(base / lcp)
                self.path_entry.delete(0, "end")
                self.path_entry.insert(0, comp)
            except Exception: pass
            return "break"

        def _open_folder(self):
            p = self._current_target()
            if not p or not p.exists(): return
            try:
                if sys.platform == "win32": os.startfile(str(p))
                elif sys.platform == "darwin": subprocess.Popen(["open", str(p)])
                else: subprocess.Popen(["xdg-open", str(p)])
            except Exception: pass

        def setup_demo(self):
            try: n = max(1, min(10000, int(self.count_combo.get().strip())))
            except ValueError: n = 100; self.count_combo.set("100")
            t0 = time.perf_counter()
            demo = create_demo_playground(n)
            dt = round((time.perf_counter() - t0) * 1000, 1)
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, str(demo))
            self._remember_dir(str(demo))
            self.tween_ui(0.0, 0, 0, 0, 180)
            self.log_box.delete("1.0", "end")
            self.log(self.t("sandbox_done", count=n, ms=dt, name=demo.name))

        def _open_rules(self):
            def on_saved(cats):
                self._refresh_language()
                self.log(self.t("rules_saved", cats=len(cats),
                                exts=sum(len(v) for v in cats.values())))
            RulesEditor(self, self.lang, on_save=on_saved)

        def _open_palette(self, _e=None):
            lang = self.lang
            catalog = [(n, _t(lang, d) if d in T["en"] else d, f)
                       for n, d, f in COMMAND_CATALOG]
            # Localize descriptions where possible
            catalog = [(n, self._localize_desc(n, d), f)
                       for n, d, f in COMMAND_CATALOG]
            def on_pick(full):
                cmd = full.lstrip(":").strip()
                if cmd:
                    self.log(f"› {cmd}", "cmd")
                    self._run_command(cmd)
            CommandPalette(
                self, catalog,
                self.t("palette_title"),
                self.t("palette_placeholder"),
                on_pick, self.t("palette_no_match"))

        def _localize_desc(self, cmd_name, default_desc):
            if self.lang == "en": return default_desc
            # Simple mapping for a few commands
            mapping = {
                "help": "Справка", "sort": "Сортировать",
                "sort --dry": "Предпросмотр", "plan": "План",
                "stats": "Статистика", "stats -r": "Рекурсивная статистика",
                "rules list": "Список категорий",
                "rules reset": "Сброс категорий",
                "undo": "Откат", "history": "История",
                "cd": "Сменить папку", "ls": "Список файлов",
                "open": "Открыть папку",
                "lang en": "English", "lang ru": "Русский",
                "strategy ext": "По расширению",
                "strategy date": "По дате", "strategy size": "По размеру",
                "strategy alpha": "По букве",
                "watch on": "Начать наблюдение",
                "watch off": "Стоп наблюдение",
                "hide": "Скрыть в трей",
                "fav list": "Список избранного",
                "profile list": "Список профилей",
                "ignore list": "Список игнора",
                "export log": "Сохранить лог",
                "config": "Путь конфига", "clear": "Очистить вывод",
                "quit": "Выход",
            }
            return mapping.get(cmd_name, default_desc)

        def _open_history_search(self, _e=None):
            if not self._cmd_history:
                self.log(self.t("history_empty"), "dim")
                return
            catalog = [(c, "", c) for c in reversed(self._cmd_history[-50:])]
            def on_pick(full):
                self.cmd_entry.delete(0, "end")
                self.cmd_entry.insert(0, full)
                self.cmd_entry.focus_set()
            CommandPalette(
                self, catalog,
                self.t("history_search_title"),
                self.t("history_search_placeholder"),
                on_pick, self.t("history_empty"))

        # ── tray ────────────────────────────────────────
        def is_visible(self):
            try: return self.state() != "withdrawn"
            except Exception: return True

        def _hide_to_tray(self):
            if not _TRAY_OK:
                self.log(self.t("tray_no_pystray"), "error")
                self._offer_tray_install()
                return
            if self._tray is None:
                self._tray = TrayManager(self)
            if not self._tray.start():
                err = self._tray._error or "unknown"
                self.log(self.t("tray_failed", e=err), "error")
                self._offer_tray_install()
                return
            # Warn if on xorg backend
            if self._tray._backend == "xorg":
                self.log(self.t("tray_started", b="xorg"), "warn")
                self.log(self.t("tray_xorg_warn"), "warn")
                if not self._tray._prompted:
                    self._tray._prompted = True
                    self._offer_tray_install()
            else:
                self.log(self.t("tray_started", b=self._tray._backend))
            self.withdraw()
            self.log(self.t("tray_hidden"))
            try: self._tray.update()
            except Exception: pass

        def _offer_tray_install(self):
            pkgs = recommended_tray_packages()
            if not pkgs:
                self.log(self.t("tray_install_none"), "warn")
                return
            cmd = system_install_cmd(pkgs)
            if not cmd:
                self.log(self.t("tray_install_none"), "warn")
                return
            pkg_block = "\n".join(f"  • {p}" for p in pkgs)
            msg = self.t("tray_install_msg", packages=pkg_block)
            def cb(ok):
                if not ok: return
                def worker():
                    self.after(0, lambda: self.log(
                        self.t("tray_installing", cmd=" ".join(cmd)), "cmd"))
                    ok2, msg2 = run_install_with_prompt(
                        cmd, lambda m: self.after(0, lambda: self.log(m, "dim")))
                    if ok2:
                        self.after(0, lambda: self.log(
                            self.t("tray_install_ok"), "success"))
                    else:
                        self.after(0, lambda: self.log(
                            self.t("tray_install_fail", msg=msg2), "error"))
                threading.Thread(target=worker, daemon=True).start()
            Dialog(self, "info", self.t("tray_install_title"), msg,
                   [(self.t("tray_install_skip"), False, "secondary"),
                    (self.t("tray_install_btn"), True, "primary")],
                   on_result=cb)

        def _shutdown(self):
            self._watching = False
            self._watch_token += 1
            try:
                if self._tray is not None: self._tray.stop()
            except Exception: pass
            try:
                self.quit(); self.destroy()
            except Exception: pass

        # ── watch ───────────────────────────────────────
        def _start_watch(self):
            if self._watching: return
            target = self._current_target()
            if not target or not target.is_dir():
                self.log(f"[warn] {self.t('invalid_path_msg')}", "warn")
                return
            self._watching = True
            self._watch_target = target
            self._watch_token += 1
            self._watched_files = set()
            try:
                for e in target.iterdir():
                    if e.is_file(): self._watched_files.add(e.name)
            except Exception: pass
            self.log(f"[watch] on → {target}")
            self._update_title()
            if self._tray: self._tray.update()
            self._watch_tick(self._watch_token)

        def _stop_watch(self):
            if not self._watching: return
            self._watching = False
            self._watch_target = None
            self._watch_token += 1
            self.log("[watch] off")
            self._update_title()
            if self._tray: self._tray.update()

        def _watch_tick(self, token):
            if not self._watching or token != self._watch_token: return
            target = self._watch_target
            if not target or not target.is_dir():
                self.after(2000, lambda: self._watch_tick(token)); return
            try:
                current = set()
                for e in target.iterdir():
                    if e.is_file() and not e.name.startswith("."):
                        current.add(e.name)
                new = current - self._watched_files
                if new:
                    em = build_ext_map()
                    for name in sorted(new):
                        f = target / name
                        if not f.is_file(): continue
                        cat = em.get(f.suffix.lower(), "Other")
                        cat_dir = target / cat
                        cat_dir.mkdir(exist_ok=True)
                        dest = get_unique_path(cat_dir, f.name)
                        os.replace(f, dest)
                        self.log(f"[watch] → {name} [{cat}]")
                self._watched_files = current
            except Exception as e:
                self.log(f"[watch err] {e}", "error")
            if self._tray: self._tray.update()
            self.after(2000, lambda: self._watch_tick(token))

        # ── sort ────────────────────────────────────────
        def start_sort(self, opts=None):
            if self._is_running: return
            if opts is None:
                opts = {
                    "recursive": self.recursive_var.get(),
                    "dedupe": self.dupes_var.get(),
                    "dry": self.dry_run_var.get(),
                    "only": None, "skip": None,
                    "strategy": get_strategy(),
                    "ignore": get_ignore_patterns(),
                }
            raw = self.path_entry.get().strip()
            if not raw:
                Dialog(self, "warning", self.t("missing_target_title"),
                       self.t("missing_target_msg"),
                       [(self.t("close"), None, "primary")]); return
            target = Path(raw).expanduser().resolve()
            if not target.exists() or not target.is_dir():
                Dialog(self, "error", self.t("invalid_path_title"),
                       self.t("invalid_path_msg"),
                       [(self.t("close"), None, "primary")]); return
            if target in FORBIDDEN_DIRS or target == Path.home():
                Dialog(self, "error", self.t("protected_path_title"),
                       self.t("protected_path_msg"),
                       [(self.t("close"), None, "primary")]); return
            summary = preview_categories(
                target, opts["recursive"], opts["only"], opts["skip"], opts["ignore"])
            if not summary:
                Dialog(self, "info", self.t("app_title"),
                       self.t("already_clean"),
                       [(self.t("close"), None, "primary")]); return
            lines = [
                self.t("confirm_sort_header",
                       count=summary["total"],
                       size=format_size(summary["total_bytes"])),
                self.t("confirm_sort_path", path=str(target)),
                "", self.t("confirm_sort_breakdown"),
            ]
            for c, n in sorted(summary["counts"].items(), key=lambda x: -x[1]):
                lines.append(f"  · {n:>3}  {c}")
            lines.append("")
            if opts["dedupe"]: lines.append("  " + self.t("confirm_sort_dedupe_note"))
            if opts["recursive"]: lines.append("  " + self.t("confirm_sort_recursive_note"))
            if opts["dry"]:
                lines.append("  " + self.t("confirm_sort_dry_run_note"))
            lines.append("")
            lines.append(self.t("confirm_sort_question"))
            def cb(ok):
                if not ok: return
                self._remember_dir(str(target))
                self._begin_sort(target, opts)
            Dialog(self, "confirm", self.t("confirm_sort_title"),
                   "\n".join(lines),
                   [(self.t("cancel"), False, "secondary"),
                    (self.t("continue_"), True, "primary")],
                   on_result=cb)

        def _begin_sort(self, target, opts):
            self._is_running = True
            self._run_dots = 0
            self._cancel_evt.clear()
            self.sort_btn.configure(state="disabled")
            self._anim_dots()
            threading.Thread(target=self._run_sort_worker,
                             args=(target, opts), daemon=True).start()

        def _run_sort_worker(self, target, opts):
            q = queue.Queue()
            start = time.perf_counter()
            def on_prog(i, total, m, d, b):
                q.put(("progress", i, total, m, d, b, time.perf_counter()-start))
            def on_log(line): q.put(("log", line))
            def worker():
                res = sort_directory(
                    target, recursive=opts.get("recursive", False),
                    check_dupes=opts.get("dedupe", True),
                    dry_run=opts.get("dry", False),
                    only_categories=opts.get("only"),
                    skip_categories=opts.get("skip"),
                    strategy=opts.get("strategy", "ext"),
                    ignore_patterns=opts.get("ignore"),
                    on_progress=on_prog, on_log=on_log,
                    cancel_event=self._cancel_evt)
                q.put(("done", res))
            threading.Thread(target=worker, daemon=True).start()

            def poll():
                try:
                    while True:
                        msg = q.get_nowait(); k = msg[0]
                        if k == "progress":
                            _, i, total, m, d, b, elapsed = msg
                            pct = i / total if total else 0
                            self.tween_ui(pct, m, d, b, 100)
                            eta = (elapsed / i) * (total - i) if i else 0
                            self.eta_lbl.configure(
                                text=f"{i}/{total}  ·  ~{eta:.1f}s  ·  "
                                     f"strategy: {opts.get('strategy','ext')}")
                        elif k == "log": self.log(msg[1])
                        elif k == "done":
                            self.eta_lbl.configure(text="")
                            self._sort_finished(msg[1], target, opts); return
                except queue.Empty: pass
                if self._is_running: self.after(50, poll)
            self.after(50, poll)

        def _sort_finished(self, result, target, opts):
            self._is_running = False
            self.sort_btn.configure(state="normal", text=self.t("execute_sort"))
            if result.get("cancelled"): self.log(self.t("cancelled"), "warn")
            if result.get("moved", 0) > 250:
                self.log(self.t("truncating", count=result["moved"] - 250), "dim")
            summary = result.get("summary", {})
            if summary:
                self.log(f"\n{self.t('sort_summary')}", "head")
                for c, n in sorted(summary.items(), key=lambda x: -x[1]):
                    self.log(f"  {n:>4}  {c}")
            if result["errors"]:
                self.log(self.t("sort_done_errors",
                                moved=result["moved"],
                                size=format_size(result["total_bytes"]),
                                ms=result["elapsed_ms"],
                                errors=len(result["errors"])), "error")
            else:
                self.log(self.t("sort_done", moved=result["moved"],
                                size=format_size(result["total_bytes"]),
                                ms=result["elapsed_ms"]), "success")
            self.tween_ui(1.0, result["moved"], result["dupes"],
                          result["total_bytes"], 300)
            try:
                self.status_lbl.configure(text_color="#10b981")
                self.after(2500, lambda: self.status_lbl.configure(
                    text_color="#71717a"))
            except Exception: pass
            if not self.is_visible(): return
            if result["errors"]:
                details = "\n".join(result["errors"][:10])
                if len(result["errors"]) > 10:
                    details += f"\n... (+{len(result['errors'])-10} more)"
                Dialog(self, "error", self.t("errors_title"),
                       self.t("errors_details", details=details),
                       [(self.t("close"), None, "primary")]); return
            if not opts.get("dry") and result["moved"] > 0:
                def cb(ok):
                    if ok: self._open_folder()
                Dialog(self, "success", self.t("sort_done_title"),
                       self.t("sort_done", moved=result["moved"],
                              size=format_size(result["total_bytes"]),
                              ms=result["elapsed_ms"])
                       + "\n\n" + self.t("open_folder_question"),
                       [(self.t("close"), False, "secondary"),
                        (self.t("open_folder"), True, "primary")],
                       on_result=cb)

        def _do_cancel(self):
            if self._is_running:
                self._cancel_evt.set()
                self.log("[cancel] signalling…", "warn")

        def undo_sort(self):
            if self._is_running: return
            target = self._current_target()
            if not target: return
            hp = target / HISTORY_FILE
            if not hp.exists():
                Dialog(self, "info", self.t("no_history_title"),
                       self.t("no_history_msg"),
                       [(self.t("close"), None, "primary")]); return
            data = read_history_v2(hp)
            n_ops = len(data["operations"]) if data else 0
            if n_ops == 0:
                Dialog(self, "info", self.t("no_history_title"),
                       self.t("no_history_msg"),
                       [(self.t("close"), None, "primary")]); return
            last = data["operations"][-1]
            last_moves = len(last.get("moves", []))
            total_all = sum(len(o.get("moves", [])) for o in data["operations"])
            def cb(ok):
                if not ok: return
                res = undo_directory(target, count=1)
                self.tween_ui(0.0, 0, 0, 0, 260)
                self.log_box.delete("1.0", "end")
                self.log(self.t("rollback_done", count=res["restored"],
                                ms=res["elapsed_ms"]), "success")
            Dialog(self, "confirm", self.t("confirm_rollback_title"),
                   f"Restore {last_moves} files from the last operation?\n"
                   f"({n_ops} operation(s) in history, {total_all} file(s) total)",
                   [(self.t("cancel"), False, "secondary"),
                    (self.t("continue_"), True, "primary")],
                   on_result=cb)

        # ── command console ─────────────────────────────
        def _load_cmd_history(self):
            try:
                if CMD_HISTORY_FILE.exists():
                    return json.loads(CMD_HISTORY_FILE.read_text(encoding="utf-8"))
            except Exception: pass
            return []

        def _save_cmd_history(self):
            try:
                CMD_HISTORY_FILE.write_text(
                    json.dumps(self._cmd_history[-500:], ensure_ascii=False),
                    encoding="utf-8")
            except Exception: pass

        def _cmd_submit(self, _e=None):
            self._dismiss_autocomplete()
            line = self.cmd_entry.get().strip()
            if not line: return "break"
            self.cmd_entry.delete(0, "end")
            self._cmd_history.append(line)
            self._cmd_idx = len(self._cmd_history)
            self._save_cmd_history()
            self.log(f"› {line}", "cmd")
            self._run_command(line)
            return "break"

        def _cmd_up(self, _e=None):
            self._dismiss_autocomplete()
            if not self._cmd_history: return "break"
            if self._cmd_idx == len(self._cmd_history):
                self._cmd_draft = self.cmd_entry.get()
            if self._cmd_idx > 0:
                self._cmd_idx -= 1
                self.cmd_entry.delete(0, "end")
                self.cmd_entry.insert(0, self._cmd_history[self._cmd_idx])
            return "break"

        def _cmd_down(self, _e=None):
            self._dismiss_autocomplete()
            if not self._cmd_history: return "break"
            if self._cmd_idx < len(self._cmd_history) - 1:
                self._cmd_idx += 1
                self.cmd_entry.delete(0, "end")
                self.cmd_entry.insert(0, self._cmd_history[self._cmd_idx])
            else:
                self._cmd_idx = len(self._cmd_history)
                self.cmd_entry.delete(0, "end")
                self.cmd_entry.insert(0, self._cmd_draft)
            return "break"

        def _cmd_escape(self, _e=None):
            self._dismiss_autocomplete()
            self.cmd_entry.delete(0, "end")
            self._cmd_idx = len(self._cmd_history)
            return "break"

        def _cmd_tab(self, _e=None):
            self._dismiss_autocomplete()
            txt = self.cmd_entry.get()
            s = self._complete(txt)
            if s:
                self.cmd_entry.delete(0, "end")
                self.cmd_entry.insert(0, s)
            return "break"

        def _cmd_autocomplete(self, event):
            if event.keysym in ("Return", "Up", "Down", "Escape", "Tab"):
                return
            text = self.cmd_entry.get()
            if not text or " " in text.strip():
                self._dismiss_autocomplete(); return
            p = text.lstrip(":")
            cmds = sorted(set(c[0] for c in COMMAND_CATALOG))
            matches = [c for c in cmds if c.startswith(p.lower())]
            if len(matches) <= 1:
                self._dismiss_autocomplete(); return
            self._show_autocomplete(matches[:8])

        def _show_autocomplete(self, items):
            if self._ac_popup is None:
                self._ac_popup = ctk.CTkToplevel(self)
                self._ac_popup.withdraw()
                self._ac_popup.overrideredirect(True)
                self._ac_popup.configure(fg_color="#18181b")
                self._ac_popup.attributes("-topmost", True)
            for w in self._ac_popup.winfo_children(): w.destroy()
            for item in items:
                lbl = ctk.CTkLabel(
                    self._ac_popup, text=item, anchor="w",
                    fg_color="transparent", text_color="#c8c8d0",
                    font=ctk.CTkFont(family="JetBrains Mono", size=11),
                    height=22)
                lbl.pack(fill="x", padx=4, pady=1)
                lbl.bind("<Button-1>",
                         lambda e, t=item: self._accept_ac(t))
            self.cmd_entry.update_idletasks()
            x = self.cmd_entry.winfo_rootx()
            y = self.cmd_entry.winfo_rooty() + self.cmd_entry.winfo_height() + 2
            w = self.cmd_entry.winfo_width()
            h = 24 * len(items) + 8
            self._ac_popup.geometry(f"{w}x{h}+{x}+{y}")
            self._ac_popup.deiconify()
            self._ac_popup.lift()

        def _accept_ac(self, text):
            self.cmd_entry.delete(0, "end")
            self.cmd_entry.insert(0, text + " ")
            self._dismiss_autocomplete()
            self.cmd_entry.focus_set()

        def _dismiss_autocomplete(self):
            if self._ac_popup:
                try: self._ac_popup.withdraw()
                except Exception: pass

        def _complete(self, text):
            if not text.strip() or " " not in text.strip():
                p = text.lstrip(":")
                cmds = ["help","sort","plan","cd","ls","rules","match","stats",
                        "undo","history","lang","open","fav","profile","ignore",
                        "strategy","watch","hide","cancel","clear","config",
                        "export","quit","exit"]
                matches = [c for c in cmds if c.startswith(p.lower())]
                if len(matches) == 1: return matches[0] + " "
                if matches:
                    self.log("  " + "  ".join(matches), "dim")
                    pref = matches[0]
                    for m in matches[1:]:
                        while not m.startswith(pref): pref = pref[:-1]
                    return pref if pref else None
                return None
            parts = text.split()
            if len(parts) == 2 and parts[0].lstrip(":") in ("cd", "ls"):
                p = Path(parts[1]).expanduser()
                try:
                    base = p.parent if p.parent.exists() else Path.cwd()
                    opts = [f.name for f in base.iterdir()
                            if f.name.startswith(p.name)]
                    if len(opts) == 1: return f"{parts[0]} {base / opts[0]}"
                    if opts:
                        self.log("  " + "  ".join(opts[:20]), "dim")
                        pref = opts[0]
                        for m in opts[1:]:
                            while not m.startswith(pref): pref = pref[:-1]
                        if pref: return f"{parts[0]} {base / pref}"
                except Exception: pass
                return None
            return None

        def _run_command(self, line):
            # Chaining: && and ||
            parts = re.split(r'\s*(&&|\|\|)\s*', line)
            # Execute sequentially, honor && and ||
            i = 0; last_ok = True
            while i < len(parts):
                piece = parts[i].strip()
                if piece:
                    last_ok = self._run_one(piece)
                i += 1
                if i < len(parts):
                    op = parts[i]; i += 1
                    if op == "&&" and not last_ok: break
                    if op == "||" and last_ok: break

        def _run_one(self, line):
            try: parts = shlex.split(line)
            except ValueError: parts = line.split()
            if not parts: return False
            cmd = parts[0].lower().lstrip(":").lstrip("/")
            args = parts[1:]
            handlers = {
                "help": self._cmd_help, "?": self._cmd_help,
                "sort": self._cmd_sort, "plan": self._cmd_plan,
                "cd": self._cmd_cd, "ls": self._cmd_ls,
                "rules": self._cmd_rules, "match": self._cmd_match,
                "stats": self._cmd_stats, "undo": self._cmd_undo,
                "history": self._cmd_history, "lang": self._cmd_lang,
                "open": lambda a: self._open_folder(),
                "fav": self._cmd_fav, "profile": self._cmd_profile,
                "ignore": self._cmd_ignore, "strategy": self._cmd_strategy,
                "watch": self._cmd_watch,
                "hide": lambda a: self._hide_to_tray(),
                "cancel": lambda a: self._do_cancel(),
                "clear": lambda a: self.log_box.delete("1.0", "end"),
                "config": lambda a: self.log(f"config: {CONFIG_FILE}", "dim"),
                "export": self._cmd_export,
                "quit": lambda a: self._shutdown(),
                "exit": lambda a: self._shutdown(),
            }
            h = handlers.get(cmd)
            if h:
                try: h(args); return True
                except Exception as e:
                    self.log(f"[err] {e}", "error"); return False
            self.log(f"Unknown command: '{cmd}'. Try :help", "error")
            return False

        def _cmd_help(self, args):
            self.log("\n" + self.t("help_shortcuts"), "head")
            self.log(self.t("help_commands"))

        def _cmd_sort(self, args):
            opts = {
                "recursive": self.recursive_var.get(),
                "dedupe": self.dupes_var.get(),
                "dry": self.dry_run_var.get(),
                "only": None, "skip": None,
                "strategy": get_strategy(),
                "ignore": get_ignore_patterns(),
            }
            yes = False; i = 0
            while i < len(args):
                a = args[i]
                if a == "--dry": opts["dry"] = True
                elif a in ("--recursive", "-r"): opts["recursive"] = True
                elif a == "--dedupe": opts["dedupe"] = True
                elif a == "--no-dedupe": opts["dedupe"] = False
                elif a in ("--yes", "-y"): yes = True
                elif a == "--only" and i + 1 < len(args):
                    opts["only"] = set(args[i+1].split(",")); i += 1
                elif a == "--skip" and i + 1 < len(args):
                    opts["skip"] = set(args[i+1].split(",")); i += 1
                elif a == "--strategy" and i + 1 < len(args):
                    if args[i+1] in STRATEGIES: opts["strategy"] = args[i+1]
                    i += 1
                i += 1
            if yes:
                target = self._current_target()
                if not target or not target.is_dir():
                    self.log(f"[err] {self.t('invalid_path_msg')}", "error"); return
                if target in FORBIDDEN_DIRS or target == Path.home():
                    self.log(f"[err] {self.t('protected_path_msg')}", "error"); return
                self._begin_sort(target, opts)
            else:
                self.start_sort(opts)

        def _cmd_plan(self, args):
            target = self._current_target()
            if not target or not target.is_dir():
                self.log(f"[err] {self.t('invalid_path_msg')}", "error"); return
            rec = "-r" in args or "--recursive" in args
            s = preview_categories(target, rec, None, None, get_ignore_patterns())
            if not s:
                self.log(self.t("already_clean")); return
            self.log(f"╭─ {target}", "head")
            self.log(f"│  {s['total']} files · {format_size(s['total_bytes'])} · "
                     f"strategy: {get_strategy()}")
            self.log("├─")
            for c, n in sorted(s["counts"].items(), key=lambda x: -x[1]):
                self.log(f"│  {n:>4}  {c}")
            self.log("╰─")
            self.log(f"   :sort --dry --yes  to preview fully", "dim")

        def _cmd_cd(self, args):
            if not args:
                self.log(f"current: {self.path_entry.get() or '(none)'}"); return
            p = Path(args[0]).expanduser()
            if p.exists() and p.is_dir():
                self.path_entry.delete(0, "end")
                self.path_entry.insert(0, str(p.resolve()))
                self._remember_dir(str(p.resolve()))
                self.log(f"→ {p.resolve()}")
            else:
                self.log(f"[err] {self.t('invalid_path_msg')}", "error")

        def _cmd_ls(self, args):
            p = Path(args[0]).expanduser() if args else self._current_target()
            if not p or not p.is_dir():
                self.log(f"[err] {self.t('invalid_path_msg')}", "error"); return
            try:
                entries = sorted(p.iterdir(),
                                 key=lambda x: (not x.is_dir(), x.name.lower()))
                for e in entries[:100]:
                    mark = "📁" if e.is_dir() else "  "
                    try: sz = e.stat().st_size if e.is_file() else 0
                    except Exception: sz = 0
                    self.log(f"  {mark} {e.name}" +
                             (f"  ({format_size(sz)})" if sz else ""))
                if len(entries) > 100:
                    self.log(f"  … +{len(entries)-100} more", "dim")
            except Exception as e:
                self.log(f"[err] {e}", "error")

        def _cmd_rules(self, args):
            if not args or args[0] == "list":
                cats = get_categories()
                self.log(f"Categories ({len(cats)}, {total_ext_count()} exts)",
                         "head")
                rows = [(c, len(cats[c])) for c in sorted(cats.keys())]
                for line in fmt_table(rows, ["Category", "Ext"]):
                    self.log("  " + line)
                return
            sub = args[0]
            if sub == "show" and len(args) >= 2:
                c = args[1]; cats = get_categories()
                if c in cats:
                    self.log(f"{c} ({len(cats[c])}): "
                             + ", ".join(sorted(cats[c])))
                else: self.log(f"No category: {c}", "error")
                return
            if sub == "new" and len(args) >= 2:
                cats = {k: set(v) for k, v in get_categories().items()}
                cats[args[1]] = set()
                set_categories(cats); self._refresh_language()
                self.log(f"[rules] created: {args[1]}", "success"); return
            if sub == "del" and len(args) >= 2:
                cats = {k: set(v) for k, v in get_categories().items()}
                if args[1] in cats:
                    cats.pop(args[1]); set_categories(cats); self._refresh_language()
                    self.log(f"[rules] deleted: {args[1]}", "success")
                else: self.log(f"No category: {args[1]}", "error")
                return
            if sub == "add" and len(args) >= 3:
                c = args[1]; exts = parse_exts(" ".join(args[2:]))
                cats = {k: set(v) for k, v in get_categories().items()}
                if c not in cats: cats[c] = set()
                cats[c] |= exts; set_categories(cats); self._refresh_language()
                self.log(f"[rules] {c} += {len(exts)} exts", "success"); return
            if sub == "remove" and len(args) >= 3:
                c = args[1]; exts = parse_exts(" ".join(args[2:]))
                cats = {k: set(v) for k, v in get_categories().items()}
                if c in cats:
                    cats[c] -= exts; set_categories(cats); self._refresh_language()
                    self.log(f"[rules] {c} -= {len(exts)} exts", "success")
                else: self.log(f"No category: {c}", "error")
                return
            if sub == "reset":
                reset_categories(); self._refresh_language()
                self.log("[rules] reset to defaults", "success"); return
            if sub == "tpl" and len(args) >= 2:
                name = args[1]
                if name in RULE_TEMPLATES:
                    keep = RULE_TEMPLATES[name]
                    kept = {}
                    for k in keep:
                        if k in get_categories(): kept[k] = set(get_categories()[k])
                        elif k in DEFAULT_CATEGORIES:
                            kept[k] = set(DEFAULT_CATEGORIES[k])
                    set_categories(kept); self._refresh_language()
                    self.log(f"[rules] template '{name}' → {len(kept)} cats",
                             "success")
                else: self.log(f"No template: {name}", "error")
                return
            self.log("Usage: rules [list|show C|add C e..|rm C e..|new C|del C|reset|tpl N]")

        def _cmd_match(self, args):
            if not args: self.log("Usage: match <ext>"); return
            e = args[0].lower()
            if not e.startswith("."): e = "." + e
            cat = build_ext_map().get(e)
            self.log(f"  {e} → {cat}" if cat
                     else f"  {e} → Other (not in any category)")

        def _cmd_stats(self, args):
            target = self._current_target()
            if not target or not target.is_dir():
                self.log(f"[err] {self.t('invalid_path_msg')}", "error"); return
            rec = "-r" in args or "--recursive" in args
            s = compute_stats(target, rec, get_ignore_patterns())
            self.log(f"╭─ {target} {'(recursive)' if rec else ''}", "head")
            self.log(f"│  Files: {s['total_files']}  ·  "
                     f"Size: {format_size(s['total_bytes'])}")
            self.log("├─ By category:")
            rows = [(n, c) for c, n in sorted(s["by_category"].items(),
                                               key=lambda x: -x[1])[:10]]
            for line in fmt_table(rows, ["Count", "Category"]):
                self.log("│  " + line)
            self.log("├─ Size buckets:")
            names = ["<1KB", "1KB-1MB", "1MB-10MB", "10MB-100MB", "100MB+"]
            rows = list(zip(names, s["size_buckets"]))
            for line in fmt_table(rows, ["Bucket", "Files"]):
                self.log("│  " + line)
            if s["largest"]:
                self.log("├─ Top 5 largest:")
                rows = [(format_size(sz), name) for sz, name in s["largest"]]
                for line in fmt_table(rows, ["Size", "Name"]):
                    self.log("│  " + line)
            self.log("╰─")

        def _cmd_undo(self, args):
            target = self._current_target()
            if not target: return
            hp = target / HISTORY_FILE
            if not hp.exists():
                self.log(self.t("no_history_msg"), "warn"); return
            n = 1
            if args:
                try: n = max(1, int(args[0]))
                except ValueError: pass
            res = undo_directory(target, count=n)
            self.tween_ui(0.0, 0, 0, 0, 260)
            self.log(self.t("rollback_done", count=res["restored"],
                            ms=res["elapsed_ms"]), "success")

        def _cmd_history(self, args):
            target = self._current_target()
            if not target: return
            hp = target / HISTORY_FILE
            if args and args[0] == "clear":
                try:
                    if hp.exists(): hp.unlink()
                    self.log("[history] cleared", "success")
                except Exception as e: self.log(f"[err] {e}", "error")
                return
            data = read_history_v2(hp) if hp.exists() else None
            if not data or not data.get("operations"):
                self.log("(no operations)", "dim"); return
            rows = []
            for i, op in enumerate(data["operations"]):
                ts = time.strftime("%Y-%m-%d %H:%M:%S",
                                    time.localtime(op.get("timestamp", 0)))
                rows.append((i, ts, op.get("moved", "?"), op.get("strategy", "ext")))
            for line in fmt_table(rows, ["#", "Time", "Moved", "Strategy"]):
                self.log("  " + line)

        def _cmd_lang(self, args):
            if not args: self.log(f"lang: {self.lang}"); return
            nl = args[0].lower()
            if nl in ("en", "english"): self._set_lang("English")
            elif nl in ("ru", "russian", "рус", "русский"): self._set_lang("Русский")
            else: self.log("Usage: lang en|ru")

        def _cmd_fav(self, args):
            favs = get_favorites()
            if not args or args[0] == "list":
                if not favs: self.log("(no favorites)", "dim"); return
                for k, v in sorted(favs.items()):
                    self.log(f"  {k:15} → {v}")
                return
            sub = args[0]
            if sub == "add" and len(args) >= 3:
                favs[args[1]] = args[2]; set_favorites(favs)
                self.log(f"[fav] {args[1]} = {args[2]}", "success"); return
            if sub == "go" and len(args) >= 2:
                if args[1] in favs:
                    p = Path(favs[args[1]])
                    if p.exists():
                        self.path_entry.delete(0, "end")
                        self.path_entry.insert(0, str(p))
                        self._remember_dir(str(p))
                        self.log(f"→ {p}")
                    else: self.log(f"[err] path missing: {p}", "error")
                else: self.log(f"No favorite: {args[1]}", "error")
                return
            if sub == "rm" and len(args) >= 2:
                if args[1] in favs:
                    favs.pop(args[1]); set_favorites(favs)
                    self.log(f"[fav] removed: {args[1]}", "success")
                return
            self.log("Usage: fav [list|add N P|go N|rm N]")

        def _cmd_profile(self, args):
            profs = get_profiles()
            if not args or args[0] == "list":
                if not profs: self.log("(no profiles)", "dim"); return
                for k in sorted(profs): self.log(f"  {k}")
                return
            sub = args[0]
            if sub == "save" and len(args) >= 2:
                profs[args[1]] = {
                    "categories": {k: sorted(v) for k, v in get_categories().items()},
                    "options": {
                        "recursive": self.recursive_var.get(),
                        "dedupe": self.dupes_var.get(),
                        "dry": self.dry_run_var.get(),
                        "strategy": get_strategy(),
                    },
                }
                set_profiles(profs)
                self.log(f"[profile] saved: {args[1]}", "success"); return
            if sub == "load" and len(args) >= 2:
                if args[1] not in profs:
                    self.log(f"No profile: {args[1]}", "error"); return
                p = profs[args[1]]
                if "categories" in p:
                    set_categories({k: set(v) for k, v in p["categories"].items()})
                    self._refresh_language()
                opts = p.get("options", {})
                if "recursive" in opts: self.recursive_var.set(opts["recursive"])
                if "dedupe" in opts: self.dupes_var.set(opts["dedupe"])
                if "dry" in opts: self.dry_run_var.set(opts["dry"])
                if "strategy" in opts: set_strategy(opts["strategy"])
                self._save_options()
                self.log(f"[profile] loaded: {args[1]}", "success"); return
            if sub == "delete" and len(args) >= 2:
                if args[1] in profs:
                    profs.pop(args[1]); set_profiles(profs)
                    self.log(f"[profile] deleted: {args[1]}", "success")
                return
            self.log("Usage: profile [list|save N|load N|delete N]")

        def _cmd_ignore(self, args):
            pats = get_ignore_patterns()
            if not args or args[0] == "list":
                if not pats: self.log("(no ignore patterns)", "dim")
                else:
                    for p in sorted(pats): self.log(f"  {p}")
                return
            sub = args[0]
            if sub == "add" and len(args) >= 2:
                pats.add(args[1]); set_ignore_patterns(pats)
                self.log(f"[ignore] + {args[1]}", "success"); return
            if sub == "rm" and len(args) >= 2:
                if args[1] in pats:
                    pats.discard(args[1]); set_ignore_patterns(pats)
                    self.log(f"[ignore] - {args[1]}", "success")
                return
            if sub == "clear":
                set_ignore_patterns([])
                self.log("[ignore] cleared", "success"); return
            self.log("Usage: ignore [list|add P|rm P|clear]")

        def _cmd_strategy(self, args):
            if not args:
                self.log(f"strategy: {get_strategy()}  "
                         f"({', '.join(STRATEGIES)})"); return
            if set_strategy(args[0]):
                self.log(f"[strategy] → {args[0]}", "success")
            else:
                self.log(f"Usage: strategy {'|'.join(STRATEGIES)}")

        def _cmd_watch(self, args):
            if not args:
                self.log(f"watch: {'on' if self._watching else 'off'}"); return
            sub = args[0].lower()
            if sub == "on": self._start_watch()
            elif sub == "off": self._stop_watch()
            else: self.log("Usage: watch on|off")

        def _cmd_export(self, args):
            target = self._current_target()
            default_dir = target if target and target.is_dir() else Path.home()
            path = filedialog.asksaveasfilename(
                initialdir=str(default_dir), defaultextension=".log",
                filetypes=[("Log file", "*.log"), ("Text", "*.txt")],
                title="Export log")
            if not path: return
            try:
                content = self.log_box.get("1.0", "end")
                Path(path).write_text(content, encoding="utf-8")
                self.log(f"[export] saved → {path}", "success")
            except Exception as e:
                self.log(f"[err] {e}", "error")

    def launch_gui():
        app = FileSorterApp()
        app.mainloop()
else:
    def launch_gui():
        print("GUI deps missing. Install: pip install customtkinter",
              file=sys.stderr)
        sys.exit(1)


# ══════════════════════════════════════════════════════════
#  TUI
# ══════════════════════════════════════════════════════════
if _TUI_OK:
    class TuiApp:
        def __init__(self):
            cfg = load_config()
            self.lang = cfg.get("language") or detect_lang()
            if self.lang not in T: self.lang = "en"
            self.path = cfg.get("last_directory", "")
            self.recursive = False; self.dedupe = True; self.dry_run = False
            self.log_lines = [self.t("log_idle_welcome")]
            self.progress = 0.0; self.stats = (0, 0, 0)
            self._running = False; self._quit = False
            self.q = queue.Queue()
            self.input_mode = None; self.inp = ""; self.prompt = ""
            self._cb = None
            get_categories()

        def t(self, k, **kw): return _t(self.lang, k, **kw)

        def run(self):
            try: curses.wrapper(self._main)
            except Exception as e:
                print(f"TUI error: {e}", file=sys.stderr)

        def _main(self, stdscr):
            self.stdscr = stdscr
            curses.curs_set(0); stdscr.nodelay(True); stdscr.keypad(True)
            if curses.has_colors():
                curses.start_color()
                try: curses.use_default_colors()
                except Exception: pass
                curses.init_pair(1, curses.COLOR_CYAN, -1)
                curses.init_pair(2, curses.COLOR_GREEN, -1)
                curses.init_pair(3, curses.COLOR_YELLOW, -1)
                curses.init_pair(4, curses.COLOR_RED, -1)
                curses.init_pair(5, curses.COLOR_WHITE, -1)
                curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_CYAN)
            while not self._quit:
                self._drain(); self._draw()
                k = stdscr.getch()
                if k != -1:
                    if self.input_mode: self._inp(k)
                    else: self._key(k)
                time.sleep(0.05)

        def _c(self, n):
            return curses.color_pair(n) if curses.has_colors() else curses.A_NORMAL

        def _draw(self):
            s = self.stdscr; s.erase()
            try:
                h, w = s.getmaxyx()
                s.addstr(0, 0, "─" * (w - 1), self._c(1))
                t = f" {self.t('header_title')} "
                if w > len(t):
                    s.addstr(0, (w - len(t)) // 2, t, self._c(1) | curses.A_BOLD)
                row = 2
                s.addstr(row, 2, f"{self.t('path_label')}:",
                         self._c(5) | curses.A_BOLD)
                row += 1
                s.addstr(row, 4, (self.path or f"({self.t('path_placeholder')})")[:w-10],
                         self._c(5))
                row += 1
                s.addstr(row, 4, f"⚙ {self.t('rules_count', n=total_ext_count())}  [C]",
                         self._c(1))
                row += 2
                for k, lbl, v in [("R", self.t("recursive"), self.recursive),
                                   ("D", self.t("dedupe"), self.dedupe),
                                   ("P", self.t("dry_run"), self.dry_run)]:
                    s.addstr(row, 4, f"[{k}]", self._c(1) | curses.A_BOLD)
                    s.addstr(row, 8, lbl[:max(10, w - 30)], self._c(5))
                    try:
                        s.addstr(row, w - 12, "✓ ON" if v else "✗ OFF",
                                 (self._c(2) if v else self._c(5)) | curses.A_BOLD)
                    except curses.error: pass
                    row += 1
                row += 1
                lang = "Русский" if self.lang == "ru" else "English"
                s.addstr(row, 2, f"{self.t('language')}:", self._c(5))
                s.addstr(row, 14, f"[L] {lang}", self._c(1) | curses.A_BOLD)
                row += 2
                s.addstr(row, 0, "─" * (w - 1), self._c(1)); row += 1
                lh = max(2, h - row - 8)
                for line in self.log_lines[-lh:]:
                    if row >= h - 8: break
                    try: s.addstr(row, 4, line[:w-6], self._c(5))
                    except curses.error: pass
                    row += 1
                while row < h - 7: row += 1
                try: s.addstr(row, 0, "─" * (w - 1), self._c(1))
                except curses.error: pass
                row += 1
                if row < h - 3:
                    bw = min(40, max(10, w - 20))
                    f = int(bw * self.progress)
                    s.addstr(row, 2, "Progress:", self._c(5))
                    s.addstr(row, 12, "█" * f + "░" * (bw - f), self._c(1))
                    s.addstr(row, 12 + bw, f" {int(self.progress*100):3d}%",
                             self._c(1))
                    row += 1
                if row < h - 2:
                    m, d, b = self.stats
                    s.addstr(row, 2, f"Sorted: {m} · Dupes: {d} · "
                                     f"Size: {format_size(b)}", self._c(5))
                    row += 1
                try:
                    s.addstr(h - 2, 0, "─" * (w - 1), self._c(1))
                    f = ("[B]rowse [G]en [C]md [R]ec [D]up [P]dry "
                         "[S]ort [U]ndo [L]ang [Q]uit")
                    s.addstr(h - 1, 2, f[:w-4], self._c(1) | curses.A_BOLD)
                except curses.error: pass
                if self.input_mode:
                    try:
                        s.addstr(h - 1, 0, " " * (w - 1), self._c(6))
                        s.addstr(h - 1, 2, f"{self.prompt}: {self.inp}_",
                                 self._c(6) | curses.A_BOLD)
                    except curses.error: pass
            except curses.error: pass
            s.refresh()

        def _key(self, k):
            ch = chr(k) if 0 < k < 256 else ""
            lo = ch.lower()
            if lo == "q": self._quit = True
            elif lo == "r": self.recursive = not self.recursive
            elif lo == "d": self.dedupe = not self.dedupe
            elif lo == "p": self.dry_run = not self.dry_run
            elif lo == "l":
                self.lang = "ru" if self.lang == "en" else "en"
                cfg = load_config(); cfg["language"] = self.lang; save_config(cfg)
                self._add_log(f"[lang] {'Русский' if self.lang=='ru' else 'English'}")
            elif lo == "b": self._enter("path", "path")
            elif lo == "g": self._enter("sandbox", "how many files?")
            elif lo == "c": self._enter("cmd", ":")
            elif lo == "s": self._start_sort()
            elif lo == "u": self._start_undo()

        def _enter(self, mode, prompt, init="", cb=None):
            self.input_mode = mode; self.prompt = prompt
            self.inp = init; self._cb = cb
            try: curses.curs_set(1)
            except Exception: pass

        def _exit_inp(self):
            self.input_mode = None; self.inp = ""; self._cb = None
            try: curses.curs_set(0)
            except Exception: pass

        def _inp(self, k):
            if k == 27: self._exit_inp()
            elif k in (10, 13):
                v = self.inp.strip(); m = self.input_mode; cb = self._cb
                self._exit_inp()
                if cb: cb(v)
                else: self._submit(m, v)
            elif k in (8, 127, curses.KEY_BACKSPACE): self.inp = self.inp[:-1]
            elif 32 <= k < 127: self.inp += chr(k)

        def _submit(self, m, v):
            if m == "path":
                if not v: return
                p = Path(v).expanduser()
                if p.exists() and p.is_dir():
                    self.path = str(p.resolve())
                    cfg = load_config(); cfg["last_directory"] = self.path
                    save_config(cfg)
                    self._add_log(f"→ {self.path}")
                else: self._add_log(f"[err] {self.t('invalid_path_msg')}")
            elif m == "sandbox":
                try: n = max(1, min(10000, int(v)))
                except ValueError: n = 100
                t0 = time.perf_counter()
                demo = create_demo_playground(n)
                dt = round((time.perf_counter()-t0)*1000, 1)
                self.path = str(demo)
                self._add_log(self.t("sandbox_done", count=n, ms=dt, name=demo.name))
            elif m == "cmd":
                self._run_cmd(v)

        def _run_cmd(self, line):
            try: parts = shlex.split(line)
            except ValueError: parts = line.split()
            if not parts: return
            c = parts[0].lower().lstrip(":"); args = parts[1:]
            if c in ("quit", "exit", "q"): self._quit = True
            elif c == "help":
                for l in self.t("help_commands").splitlines(): self._add_log(l)
            elif c == "cd" and args:
                p = Path(args[0]).expanduser()
                if p.exists() and p.is_dir():
                    self.path = str(p.resolve())
                    cfg = load_config(); cfg["last_directory"] = self.path
                    save_config(cfg)
                    self._add_log(f"→ {self.path}")
                else: self._add_log(f"[err] {self.t('invalid_path_msg')}")
            elif c == "sort": self._start_sort()
            elif c == "undo": self._start_undo()
            elif c == "lang" and args:
                if args[0].lower().startswith("r"): self.lang = "ru"
                elif args[0].lower().startswith("e"): self.lang = "en"
                cfg = load_config(); cfg["language"] = self.lang; save_config(cfg)
            elif c == "rules" and args:
                if args[0] == "list":
                    cats = get_categories()
                    self._add_log(f"Categories ({len(cats)}):")
                    for k in sorted(cats):
                        self._add_log(f"  {k}: {len(cats[k])} exts")
                elif args[0] == "reset":
                    reset_categories()
                    self._add_log("[rules] reset")
                elif args[0] == "tpl" and len(args) >= 2:
                    name = args[1]
                    if name in RULE_TEMPLATES:
                        keep = RULE_TEMPLATES[name]
                        kept = {k: set(get_categories().get(k, DEFAULT_CATEGORIES.get(k, [])))
                                for k in keep}
                        set_categories(kept)
                        self._add_log(f"[rules] template '{name}'")
                    else: self._add_log(f"No template: {name}")
            elif c == "match" and args:
                e = args[0].lower()
                if not e.startswith("."): e = "." + e
                self._add_log(f"  {e} → {build_ext_map().get(e, 'Other')}")
            else: self._add_log(f"unknown: {c}")

        def _add_log(self, l):
            for x in l.splitlines(): self.log_lines.append(x)
            if len(self.log_lines) > 500: self.log_lines = self.log_lines[-500:]

        def _drain(self):
            try:
                while True:
                    m = self.q.get_nowait()
                    if m[0] == "log": self._add_log(m[1])
                    elif m[0] == "progress":
                        _, self.progress, mm, dd, bb = m
                        self.stats = (mm, dd, bb)
                    elif m[0] == "done":
                        self._running = False; self._add_log(m[1])
            except queue.Empty: pass

        def _start_sort(self):
            if self._running or not self.path: return
            t = Path(self.path).expanduser().resolve()
            if not t.is_dir(): return
            self._running = True; self.progress = 0.0; self.stats = (0, 0, 0)
            self._add_log(f"→ sort: {t}")
            def prog(i, total, m, d, b):
                self.q.put(("progress", i/total if total else 0, m, d, b))
            def lg(l): self.q.put(("log", l))
            def worker():
                r = sort_directory(t, recursive=self.recursive,
                                   check_dupes=self.dedupe,
                                   dry_run=self.dry_run,
                                   strategy=get_strategy(),
                                   ignore_patterns=get_ignore_patterns(),
                                   on_progress=prog, on_log=lg)
                if r.get("empty"):
                    self.q.put(("done", self.t("already_clean")))
                else:
                    self.q.put(("done", self.t("sort_done",
                                moved=r["moved"],
                                size=format_size(r["total_bytes"]),
                                ms=r["elapsed_ms"])))
            threading.Thread(target=worker, daemon=True).start()

        def _start_undo(self):
            if self._running or not self.path: return
            t = Path(self.path).expanduser().resolve()
            if not (t / HISTORY_FILE).exists():
                self._add_log(f"[err] {self.t('no_history_msg')}"); return
            self._running = True
            def worker():
                r = undo_directory(t, 1)
                self.q.put(("done", self.t("rollback_done",
                            count=r["restored"], ms=r["elapsed_ms"])))
            threading.Thread(target=worker, daemon=True).start()


# ══════════════════════════════════════════════════════════
def main():
    if "--tty" in sys.argv or "-t" in sys.argv:
        if not _TUI_OK:
            print("curses unavailable", file=sys.stderr); sys.exit(1)
        TuiApp().run()
    else:
        launch_gui()


if __name__ == "__main__":
    main()

# obligatory comment to reach 3400 lines of code