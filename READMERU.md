# Shuffle

> Сортировщик файлов с графическим интерфейсом, терминальным интерфейсом, командной консолью и системным треем.
> Находит дубликаты по SHA-256, сортирует по расширению / дате / размеру / алфавиту
> и позволяет редактировать любое правило сортировки под свои расширения.

**Языки:** English · Русский - определяется автоматически, переключается в приложении.

**Другие языки:** [English](README.md)

---

## Возможности

- **GUI** (customtkinter) - тёмная тема, прогресс-бар с ETA, сводка по категориям, диалоги внутри окна
- **TUI** (`--tty`) - полноценный curses-интерфейс, та же логика
- **Командная консоль** - 30+ команд, автодополнение по Tab, история по ↑/↓, палитра `Ctrl+Shift+P`, цепочки `&&`/`||`
- **Системный трей** - кнопка «Скрыть», меню трея: Показать / Скрыть / Наблюдение / Выход
- **Режим наблюдения** - автосортировка новых файлов (опрос каждые 2 с)
- **Дедупликация** - SHA-256 содержимого → `Duplicates/`
- **Редактор правил** - добавлять/удалять категории, править расширения, 6 встроенных шаблонов
- **800+ расширений** в 15 категориях по умолчанию
- **Стратегии** - `ext`, `date`, `size`, `alpha`
- **Выборочная сортировка** - `--only Images,Code`, `--skip Archives`
- **Шаблоны игнорирования** - glob (`node_modules`, `*.tmp`)
- **Многоуровневый откат** - `.sorter_history.json`, `:undo 3`
- **Профили и избранное** - снимки правил, именованные папки
- **Сохранение состояния** - всё в `~/.shuffle_config.json`

---

## Установка

### Arch Linux

```bash
git clone https://github.com/<you>/shuffle.git
cd shuffle

python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r requirements.txt

# Рекомендуется для рабочего трея
sudo pacman -S python-gobject libappindicator-gtk3 gtk3
```

Флаг `--system-site-packages` важен - `gi` (PyGObject) нельзя установить через pip.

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
source .venv/bin/activate    # или: .venv\Scripts\activate
pip install -r requirements.txt
```

На macOS поддержка трея через `pystray` ограничена; приложение работает и без неё.
На Windows трей работает из коробки.

---

## Использование

### GUI

```bash
python shuffle.py
```

1. **Песочница** - 100 тестовых файлов (~10% дубликатов), или **Обзор** - своя папка
2. При необходимости **Правила** - настроить, что куда
3. **Сортировать** (или `Ctrl+Enter`) - сначала диалог-предпросмотр с разбивкой
4. После завершения - предложит открыть папку

### TUI

```bash
python shuffle.py --tty
```

| Клавиша | Действие | Клавиша | Действие |
|---|---|---|---|
| `B` | Ввести путь | `S` | Запустить сортировку |
| `G` | Создать песочницу | `U` | Откат |
| `C` | Командная строка | `L` | Язык |
| `R` | Рекурсия | `Q` | Выход |
| `D` | Дубликаты | `P` | Пробный запуск |

### Командная консоль

Нижнее поле ввода в GUI - мини-шелл. Префикс `:` необязателен.

- `Tab` - дополнение команд, путей, категорий
- `↑`/`↓` - история команд
- `Ctrl+Shift+P` - палитра команд (нечёткий поиск)
- `Ctrl+R` - поиск по истории
- `&&` / `||` - цепочки команд

Пример:

```
:cd ~/Downloads
:plan
:sort --dry --yes
:sort --only Images,Documents --yes
:stats -r
:undo
```

---

## Справочник команд

### Сортировка

| Команда | Описание |
|---|---|
| `sort` | Сортировать текущую папку (диалог подтверждения) |
| `sort --yes` | Без подтверждения |
| `sort --dry` | Только предпросмотр |
| `sort --recursive` | С подпапками |
| `sort --only A,B` | Только эти категории |
| `sort --skip C` | Исключить категории |
| `sort --strategy ext\|date\|size\|alpha` | Переопределить стратегию |
| `sort --dedupe` / `--no-dedupe` | Переопределить дедупликацию |
| `plan` | Показать дерево без запуска |
| `cancel` | Прервать текущую сортировку |

### Навигация

| Команда | Описание |
|---|---|
| `cd <path>` | Сменить папку |
| `cd` | Показать текущую папку |
| `ls [path]` | Список файлов с размерами |
| `open` | Открыть текущую папку |

### Правила

| Команда | Описание |
|---|---|
| `rules` / `rules list` | Таблица категорий |
| `rules show Images` | Полный список расширений |
| `rules add Images .raw .cr3` | Добавить расширения |
| `rules remove Images .jpe` | Удалить расширения |
| `rules new Custom` | Создать пустую категорию |
| `rules del Custom` | Удалить категорию |
| `rules reset` | Восстановить по умолчанию |
| `rules tpl Developer` | Загрузить шаблон |
| `match .foo` | Куда попадёт `.foo`? |

### Информация и откат

| Команда | Описание |
|---|---|
| `stats` | Количество, размер, разбивка, топ-5 крупных |
| `stats -r` | Рекурсивная статистика |
| `history` | История операций |
| `history clear` | Удалить журнал отката |
| `undo` / `undo 3` | Откатить последние N операций |
| `config` | Путь к файлу конфигурации |

### Настройки

| Команда | Описание |
|---|---|
| `lang en` / `lang ru` | Сменить язык |
| `strategy <name>` | Стратегия по умолчанию |
| `ignore add <glob>` | Добавить шаблон игнора |
| `ignore rm <glob>` | Удалить шаблон |
| `ignore list` / `ignore clear` | Список / очистить |
| `watch on` / `watch off` | Включить / выключить наблюдение |
| `fav add <n> <p>` | Сохранить именованный путь |
| `fav go <n>` | Перейти |
| `fav list` / `fav rm <n>` | Список / удалить |
| `profile save <n>` | Снимок правил + опций |
| `profile load <n>` | Загрузить |
| `profile list` / `profile delete <n>` | Список / удалить |
| `help` / `?` | Справка и все команды |
| `clear` | Очистить вывод |
| `export` | Сохранить лог в файл |
| `hide` | Скрыть в трей |
| `quit` / `exit` | Выход |

---

## Горячие клавиши

| Клавиши | Действие |
|---|---|
| `Ctrl+O` | Выбрать папку |
| `Ctrl+Enter` | Запустить сортировку |
| `Ctrl+Z` | Отменить последнюю |
| `Ctrl+.` | Прервать текущую |
| `Ctrl+L` | Фокус на консоль |
| `Ctrl+Shift+P` | Палитра команд |
| `Ctrl+R` | Поиск по истории |
| `F1` | Справка |
| `Tab` | Автодополнение |
| `↑` / `↓` | История команд |
| `Esc` | Закрыть диалог / очистить ввод |

---

## Конфигурация

Хранится в `~/.shuffle_config.json`. Удалите файл для сброса.

```json
{
  "language": "ru",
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

История команд - в `~/.shuffle_cmd_history`. Журнал отката лежит
**внутри каждой отсортированной папки** как `.sorter_history.json` -
откаты привязаны к папке и переносимы вместе с ней.

---

## Как это работает

1. **Сканирование** - `os.scandir` (один системный вызов на элемент). Скрытые файлы пропускаются, шаблоны игнора применяются.
2. **Дедупликация** - сначала группировка по размеру; SHA-256 считается только для кандидатов одинакового размера в пуле из 4 потоков.
3. **Перемещение** - последовательный `os.replace` для каждого файла (атомарно в пределах ФС). `get_unique_path` добавляет `_1`, `_2` при конфликте имён.
4. **История** - каждая сортировка добавляется в `.sorter_history.json` (v2). Файлы v1 мигрируются прозрачно.
5. **Откат** - обратный `os.replace` для последних N операций. Опустевшие папки удаляются.
6. **Наблюдение** - фиксирует папку на момент `watch on`, делает снимок, каждые 2 с вычисляет разницу. Токен-сторож отменяет устаревшие таймеры.
7. **Трей** - явно пробует `appindicator` → `gtk` → `xorg`. При отсутствии хорошего backend пишет предупреждение в лог и предлагает установку через `pkexec`.

---

## Структура проекта

Один файл, ~3400 строк, разделён баннерами `═════`.

```
shuffle.py
├── Импорты и опциональные зависимости   pystray, PIL, curses, customtkinter
├── DEFAULTS                              DEFAULT_CATEGORIES, RULE_TEMPLATES
├── TRANSLATIONS                          словарь T: "en" и "ru"
├── COMMAND_CATALOG                       записи палитры команд
├── detect_lang / _t                      хелперы i18n
├── Config                                load_config, get_categories, …
├── Хелперы трея                          create_tray_icon, установка
├── Ядро                                  scan_files, sort_directory,
│                                         undo_directory, compute_stats
├── Tween                                 cubic ease-out анимация
├── GUI (если customtkinter)
│   ├── Dialog / Prompt                   модальные диалоги внутри окна
│   ├── RulesEditor                       редактор категорий + шаблоны
│   ├── Tooltip                           подсказки при наведении
│   ├── TrayManager                       обёртка pystray
│   ├── CommandPalette                    поиск команд
│   └── FileSorterApp                     главное окно
├── TUI (если curses)
│   └── TuiApp                            curses-интерфейс
└── main()                                маршрутизация --tty
```

---

## Решение проблем

### Иконка в трее есть, но клики не работают

Смотрите строку в логе после нажатия «Скрыть»:

```
[tray] started with backend: xorg          ← сломан
[tray] started with backend: gtk           ← хорошо
[tray] started with backend: appindicator  ← лучше всего
```

Исправление:

```bash
# Arch
sudo pacman -S python-gobject libappindicator-gtk3 gtk3
# Debian
sudo apt install python3-gi gir1.2-appindicator3-0.1 gtk3
# Fedora
sudo dnf install python3-gobject libappindicator-gtk3 gtk3
```

Затем **перезайдите в сессию** - GTK-тиблибы должны перезагрузиться. Проверка:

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

### `ModuleNotFoundError: No module named 'gi'` в venv

Venv не видит системные пакеты. Либо пересоздайте с `--system-site-packages`, либо
отредактируйте `.venv/pyvenv.cfg`:

```
include-system-site-packages = true
```

### Tooltip трея падает с `'latin-1' codec can't encode character`

Вы на xorg-backend. Установите пакеты выше или не обращайте внимания -
код автоматически подставляет ASCII-безопасные строки, падения нет.

### Иконка трея вообще не появляется (Wayland)

Wayland-композиторам нужен tray host:

- **Sway**: `bar { tray_output primary }`
- **Waybar**: добавьте `"tray"` в `modules-right`
- **GNOME**: установите расширение AppIndicator
- **KDE / XFCE / Cinnamon**: есть встроенный, должно работать

### GUI не запускается, "customtkinter not found"

```bash
pip install customtkinter
```

Или запустите `python shuffle.py --tty`.

### Сортировка медленная на больших папках

- `--no-dedupe` - хеширование - самая медленная часть
- `--only Images` - ограничить одной категорией
- `ignore add node_modules` - пропустить мусор

### Промпт пароля от `pkexec` не появляется

Нет polkit-агента. Установите:

- KDE: `polkit-kde-agent`
- GNOME: `polkit-gnome`
- LXQt: `lxqt-policykit`

На i3 добавьте в конфиг: `exec --no-startup-id /usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1`

---

## Известные ограничения

| Область | Ограничение |
|---|---|
| Трей на macOS | Поддержка `pystray` ограничена; работает и без трея |
| Wayland | Нужен tray host для отображения иконки |
| GNOME | Нет нативного трея; нужно расширение AppIndicator |
| Windows | Не тестировалось, но должно работать |
| Режим наблюдения | Не рекурсивный, игнорирует дедупликацию/историю/стратегию |
| TUI | Палитра команд только в GUI; в TUI есть `C` |
| Трей в TUI | Отсутствует - процесс на переднем плане |
| Откат | Без повтора - после отката операция исчезает из журнала |
| Конфликты правил | Побеждает первое совпадение в порядке добавления |

---

## Содействие

PR приветствуются. Сохраняйте однофайловую структуру.

При добавлении возможностей:

- Добавьте переводы в **оба** словаря `T["en"]` и `T["ru"]` - при отсутствии ключа показывается его имя, это заметно при тестировании
- Добавьте команду в `COMMAND_CATALOG` для видимости в палитре
- Обновите `help_commands` на обоих языках
- Укажите платформу, на которой тестировали, в описании PR

---

## Лицензия

MIT - см. [LICENSE](LICENSE).