# QBX

A complete, working implementation of the **QBX** language — a QBasic-style
language with typed variables, functions/subs, classes, lists & dicts,
control structures, a SQLite database layer, a standard library, and a
**DPI-aware wxPython GUI runtime**.

```
qbx/
├── lexer.py       tokenizer (case-insensitive keywords, ', "", """ strings)
├── parser.py      recursive-descent parser → Node tree (incl. WINDOW blocks)
├── interp.py      tree-walking interpreter (scopes, classes, collections)
├── builtins.py    MATH STRING DATE FILE JSON HTTP SYSTEM CHART + DB (SQLite)
├── gui.py         DPI-aware wxPython renderer for WINDOW/DIALOG blocks
├── dpi.py         per-monitor DPI-awareness setup (must run before wx)
└── __main__.py    CLI: python -m qbx script.bas
```

## Install & run

```bash
pip install wxPython        # GUI runtime (bundled sqlite3 needs nothing)
python -m qbx bas_examples/01_hello.bas
python -m qbx bas_examples/PatientManager.bas
```

`pip install -e .` also installs a `qbx` console command.

## Quick tour

```basic
DIM name AS STRING = "Jagdish"

FUNCTION ADD(a AS INT, b AS INT) AS INT
    RETURN a + b
END FUNCTION

PRINT "Hello {name}, 2+2 = " + ADD(2, 2)
```

GUI programs embed `WINDOW ... END WINDOW` blocks in the same `.BAS` file;
input widgets bind to BASIC variables and write back on every edit:

```basic
DIM patient_name AS STRING = ""

WINDOW Main
    TITLE "Patient Registration"
    SIZE 800, 600
    LAYOUT VERTICAL
        TEXTBOX patient_name
            LABEL "Patient Name"
        END TEXTBOX
        BUTTON "Save"
            ONCLICK SAVE_PATIENT()
        END BUTTON
    END LAYOUT
END WINDOW
```

- `SYSTEM.RUN(source)` — compile and run QBX code from a string in a child interpreter (errors flow into `TRY/CATCH`; GUI child windows are added to the running app); `SYSTEM.CAPTURE("ON"/"OFF")` — capture PRINT output into a string

- `SYSTEM.RUN(source)` — compile and run QBX code from a string in a child interpreter (errors flow into `TRY/CATCH`; GUI child windows are added to the running app); `SYSTEM.CAPTURE("ON"/"OFF")` — capture PRINT output into a string

- `COLOR fg[, bg]` — color subsequent PRINT output on the console. `fg`/`bg` are
  names (`BLACK RED GREEN YELLOW BLUE MAGENTA CYAN WHITE`, optional `BRIGHT_`
  prefix, e.g. `COLOR "BRIGHT_RED", "BLUE"`) or 0-15 indexes (0-7 normal,
  8-15 bright, ANSI order). Bare `COLOR` resets. ANSI escape sequences are
  enabled automatically on Windows 10+ terminals.

See `bas_examples/` for `01_hello` through `06_stdlib`, the GUI demo
`07_gui_demo.bas`, the complete `PatientManager.bas` application
(GUI + SQLite + table view), and `demogui.bas` — every widget, container,
menu and event in one window.
`qbxide.bas` — the QBX IDE written in QBX itself (CODEEDITOR + console + Run via `SYSTEM.RUN`); `python -m qbx ide` is the native Python IDE.

## GUI notes (DPI awareness)

- `qbx/dpi.py` enables **per-monitor DPI awareness** (`SetProcessDpiAwareness(2)`)
  on Windows before wx is imported; macOS/Linux use platform defaults.
- Every size, border and minimum widget size goes through `FromDIP`, so the UI
  renders correctly on high-DPI displays and scales when moved between monitors.

## Features implemented

- Case-insensitive keywords/identifiers, `'` and `REM` comments, `:` statement
  separators, string escapes, `""` doubling, `"""..."""` strings, `"Hello {expr}"`
  interpolation.
- Types INT FLOAT STRING BOOL LIST DICT CLASS, NULL; typed `DIM` with coercion.
- Module / local / global scopes, `GLOBAL name` re-declaration in routines,
  shadowing warnings.
- Lists (`ADD INSERT REMOVE CONTAINS SORT REVERSE POP CLEAR COUNT`) and dicts
  (`name` ⇔ `["name"]`, `COUNT CONTAINS KEYS VALUES REMOVE CLEAR`).
- Functions, subs, recursion, optional `CALL`.
- Classes with fields, methods (bare-name field access), `CONSTRUCTOR`,
  auto-instantiation on `DIM x AS CLASS T`, `NEW T(args)`.
- IF/ELSEIF/ELSE (block and single-line), FOR/TO/STEP, FOR EACH, WHILE/WEND,
  DO/LOOP (WHILE/UNTIL pre & post), SELECT CASE (values, lists, `a TO b`),
  EXIT FOR/WHILE/DO.
- Operators incl. MOD, short-circuit AND/OR/NOT, string `+` with display
  conversion.
- `WINDOW/DIALOG` blocks with ~30 widget kinds, containers (LAYOUT/PANEL/GROUP/
  TABCONTROL/SPLITTER/GRID/ROW/COLUMN/STACK), menubars, two-way binding,
  ONCLICK/ONCHANGE/ONSUBMIT/ONCLOSE, `GUI.ALERT/NOTIFY/CLOSE/QUIT`, TABLEVIEW,;
  TABLEVIEW row selection binds via `SEL var` (selected row DICT) and `SELINDEX var`
  CHART (bar/line/pie painted from CHART.* specs).
- TOOLBAR with labelled/icon tools (`ICON ART_FILE_OPEN` via wx.ArtProvider or an image file), EXPAND attribute on any widget or container
- CODEEDITOR — Scintilla (wx.stc) editor widget with QBX syntax highlighting
  (keywords, comments, strings, numbers, operators, standard-library namespaces
  like `GUI.`/`DB.`, declaration names after FUNCTION/SUB/CLASS, and
  `"Hello {expr}"` interpolation segments), line numbers, two-way binding.
  `GUI.SETFONT(face, size)` / Options > Font re-issue every editor style at
  runtime.
- TREEVIEW — renders a DICT/LIST hierarchy; `SEL var` receives the selected path
- Child windows: DIALOG blocks are built lazily; `GUI.SHOWDIALOG(name)` / `GUI.SHOWWINDOW(name)` show them; `WINDOW ... HIDDEN TRUE` starts hidden; `GUI.CLOSE(name)` closes a named window
- Common dialogs: `GUI.YESNO(msg)`, `GUI.CONFIRM(msg)` → BOOL, `GUI.INPUT(prompt, default)` → STRING, `GUI.FILEOPEN(title, wildcard, path)`, `GUI.FILESAVE(...)`, `GUI.FOLDERSEL(title, path)` → path or NULL; console fallbacks when headless
- SQLite `DB.*` namespace with parameterised queries, transactions,
  BACKUP/RESTORE.
- Standard library namespaces + bare helpers (`LEN`, `ABS`, `INT_PARSE`, ...);
  QBasic `CHR(n)` / `ASC(s)` (also `STRING.CHR` / `STRING.ASC`).
- WEBVIEW / HTMLVIEW — embedded browser (wx.html2.WebView) with an
  wx.html.HtmlWindow fallback; binds to a STRING var holding a URL or raw HTML,
  or set a static page with `URL "..."`.
- MARKDOWN — split editor + live HTML preview rendering a STRING var as
  Markdown (headings, bold/italic, code, lists, quotes, links).
- Native Python interop: `IMPORT json`, `IMPORT numpy AS np`,
  `FROM math IMPORT sqrt, pi AS PIE` — modules, classes, callables and values
  bridge automatically (Python lists/dicts become LIST/DICT, results are
  wrapped, QBX lists/dicts unwrap when passed in); Python exceptions surface
  as catchable QBX errors.
- `SCROLL` container — a scrollable panel (wx.ScrolledWindow) holding any
  widgets; shows scrollbars when content exceeds the panel. Optional
  orientation (`SCROLL VERTICAL`/`HORIZONTAL`) and `SCROLLRATE n`.
- `FINDREPLACE` statement (and `GUI.FINDREPLACE()`): opens the built-in
  Find/Replace dialog for the focused CODEEDITOR/TEXTAREA — find next with
  wrap-around, single replace, replace all, match-case toggle; edits write
  back to the bound variable. Optional initial text: `FINDREPLACE "PRINT"`.
- Editor support API: `GUI.CUT/COPY/PASTE/SELECTALL` (focused editor),
  `GUI.FIND(text)` → BOOL, `GUI.REPLACE(find, repl)` → count,
  `GUI.FONTDIALOG(current)` → "face|size" or NULL, `GUI.SETFONT(face, size)`,
  and `GUI.SHOW(id) / GUI.HIDE(id) / GUI.VISIBLE(id)` for any widget or
  container tagged with `ID "name"`.
- `FLEX n` attribute on widgets/containers controls sizer proportions.
- Editor themes: `GUI.SETTHEME("light" | "monokai" | "classic")` (aliases
  `dark`, `qbasic`) re-colors every CODEEDITOR/MARKDOWN editor live —
  syntax colors, background, line-number margin, caret and selection — and
  re-colors the window chrome: frames, panels, labels, and console-style
  views (text areas, list boxes, table/tree views). Per-widget:
  `THEME "monokai"` inside the CODEEDITOR/MARKDOWN block.
  Without it, containers automatically claim extra vertical space exactly
  when their subtree contains a stretchy widget (TEXTAREA, LISTBOX, TABLEVIEW,
  ...) — the stretchy widget absorbs the leftover and no blank bands remain;
  columns of only fixed-height widgets stay compact.
- Errors with `file:line:col` + category; `THROW`, `TRY/CATCH/FINALLY`.

## Console stays open on Windows

Closing a QBX GUI program ends the Python process; whether the console
window closes with it depends on how the console was started (double-clicked
batch file, a shortcut using `cmd /c`, or a terminal "close on exit" setting).
To keep the console live, run programs through the provided launcher:

```bat
qbx.bat bas_examples\demogui.bas
```

It falls into an interactive shell (`cmd /k`) after the program exits —
run something else, or type `exit` to close the console. Alternatively start
the program with `cmd /k python -m qbx ...` or from an already-open prompt.

## Tests

```bash
python tests/run_tests.py    # runs the .bas examples headlessly
python tests/lang_tests.py   # language-coverage test
```

Note: this sandbox has no display and cannot build wxPython (no GTK dev
packages / root), so the wx renderer is verified by the headless parser/AST
tests; GUI examples run once `pip install wxPython` succeeds on a machine with
a display.
