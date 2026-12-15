"""Shared wx.stc configuration with QBX syntax highlighting (container
lexer — works on both old and new Scintilla versions)."""
import wx
import wx.stc as stc
from .lexer import QBX_KEYWORDS

STYLE_DEFAULT = 0
STYLE_COMMENT = 1
STYLE_NUMBER = 2
STYLE_STRING = 3
STYLE_KEYWORD = 4
STYLE_OPERATOR = 5
STYLE_NAMESPACE = 6
STYLE_INTERP = 7
STYLE_DECL = 8

_KEYWORDS = frozenset(QBX_KEYWORDS.split())
_NAMESPACES = frozenset(('GUI', 'DB', 'MATH', 'STRING', 'DATE', 'FILE',
                         'JSON', 'HTTP', 'SYSTEM', 'CHART', 'LIB'))
_OPS = set('+-*/%=<>()[]{},.:;&|!')
_DECL_AFTER = frozenset(('FUNCTION', 'SUB', 'CLASS', 'CONSTRUCTOR',
                         'MENUITEM', 'TOOL'))

# Editor themes: per-style colors, editor background, line-number margin,
# caret and selection. LIGHT is the classic default, MONOKAI a dark theme,
# QBASIC the classic blue DOS look.
THEMES = {
    'LIGHT': {
        'back': 'FFFFFF', 'fg': '000000',
        'comment': '008000', 'number': '0000FF', 'string': 'A31515',
        'keyword': '000080', 'operator': '444444', 'namespace': '0E7A7A',
        'interp': '7A3E9D', 'decl': '8B4513',
        'margin_back': 'F0F0F0', 'margin_fg': '808080',
        'caret': '000000', 'sel_back': '3399FF', 'sel_fg': 'FFFFFF',
        'panel': 'F0F0F0', 'chrome_fg': '000000',
        'console_back': 'FFFFFF', 'console_fg': '000000',
    },
    'MONOKAI': {
        'back': '272822', 'fg': 'F8F8F2',
        'comment': '75715E', 'number': 'AE81FF', 'string': 'E6DB74',
        'keyword': 'F92672', 'operator': 'F8F8F2', 'namespace': '66D9EF',
        'interp': 'FD971F', 'decl': 'A6E22E',
        'margin_back': '1E1F1C', 'margin_fg': '75715E',
        'caret': 'F8F8F0', 'sel_back': '49483E', 'sel_fg': 'F8F8F2',
        'panel': '2D2E27', 'chrome_fg': 'F8F8F2',
        'console_back': '1E1F1C', 'console_fg': 'F8F8F2',
    },
    'QBASIC': {
        'back': '0000AA', 'fg': 'FFFFFF',
        'comment': '55FF55', 'number': 'FF5555', 'string': '55FFFF',
        'keyword': 'FFFF55', 'operator': 'FFFFFF', 'namespace': 'FFFFFF',
        'interp': 'FF55FF', 'decl': 'FFFF55',
        'margin_back': '000080', 'margin_fg': 'AAAAAA',
        'caret': 'FFFF55', 'sel_back': '5555FF', 'sel_fg': 'FFFFFF',
        'panel': '0000AA', 'chrome_fg': 'FFFFFF',
        'console_back': '000000', 'console_fg': 'FFFFFF',
    },
}

THEME_ALIASES = {'DARK': 'MONOKAI', 'CLASSIC': 'QBASIC',
                 'DEFAULT': 'LIGHT', 'QDEFAULT': 'LIGHT'}

CURRENT_THEME = ['LIGHT']

_STYLE_KEYS = {STYLE_DEFAULT: 'fg', STYLE_COMMENT: 'comment',
               STYLE_NUMBER: 'number', STYLE_STRING: 'string',
               STYLE_KEYWORD: 'keyword', STYLE_OPERATOR: 'operator',
               STYLE_NAMESPACE: 'namespace', STYLE_INTERP: 'interp',
               STYLE_DECL: 'decl'}

ALL_EDITORS = []


def theme_name(name):
    n = str(name or '').upper()
    n = THEME_ALIASES.get(n, n)
    if n not in THEMES:
        raise ValueError("Unknown theme '%s' (light, monokai, classic)." % name)
    return n


def set_theme(name):
    """Set the process-wide default theme; returns its canonical name."""
    n = theme_name(name)
    CURRENT_THEME[0] = n
    return n


def _spec(t, kind, face, size):
    base = 'face:%s,size:%d,fore:#%s,back:#%s' % (
        face, size, t[_STYLE_KEYS[kind]], t['back'])
    if kind == STYLE_COMMENT:
        return 'italic,' + base
    if kind in (STYLE_KEYWORD, STYLE_NAMESPACE, STYLE_INTERP, STYLE_DECL):
        return 'bold,' + base
    return base


def _apply_styles(ctrl, t, face, size):
    for kind in (STYLE_DEFAULT, STYLE_COMMENT, STYLE_NUMBER, STYLE_STRING,
                 STYLE_KEYWORD, STYLE_OPERATOR, STYLE_NAMESPACE,
                 STYLE_INTERP, STYLE_DECL):
        ctrl.StyleSetSpec(kind, _spec(t, kind, face, size))
    # Scintilla's real meta styles: STYLE_DEFAULT is 32 and paints the
    # empty document area (right of text, below the last line).
    base = 'face:%s,size:%d,fore:#%s,back:#%s' % (
        face, size, t['fg'], t['back'])
    ctrl.StyleSetSpec(32, base)
    ctrl.StyleSetSpec(33, 'face:%s,size:%d,fore:#%s,back:#%s' % (
        face, size, t['margin_fg'], t['margin_back']))
    ctrl.StyleSetSpec(34, 'bold,' + base.replace(t['fg'], t['keyword']))
    ctrl.StyleSetSpec(35, 'bold,' + base.replace(t['fg'], t['number']))
    ctrl.StyleSetSpec(36, 'fore:#%s,back:#%s' % (t['back'], t['number']))
    ctrl.StyleSetSpec(37, 'fore:#%s,back:#%s' % (t['margin_fg'], t['back']))
    ctrl.StyleSetSpec(38, 'face:%s,size:%d,fore:#%s,back:#%s' % (
        face, size, t['fg'], t['margin_back']))


def _apply_chrome(ctrl, t):
    back = wx.Colour('#' + t['back'])
    try:
        ctrl.SetBackgroundColour(back)
    except Exception:
        pass
    try:
        ctrl.SetCaretForeground(wx.Colour('#' + t['caret']))
        ctrl.SetCaretPeriod(500)
    except Exception:
        pass
    try:
        ctrl.SetSelBackground(True, wx.Colour('#' + t['sel_back']))
        ctrl.SetSelForeground(True, wx.Colour('#' + t['sel_fg']))
    except Exception:
        pass
    for m in ('SetMarginWidth', ):
        for idx in (2, 3):
            try:
                getattr(ctrl, m)(idx, 0)
            except Exception:
                pass
    if hasattr(ctrl, 'SetFoldMarginColour') and \
            hasattr(ctrl, 'SetFoldMarginHiColour'):
        try:
            ctrl.SetFoldMarginColour(True, back)
            ctrl.SetFoldMarginHiColour(True, back)
        except Exception:
            pass
    else:
        for st in (37, 38):
            try:
                ctrl.StyleSetBackground(st, back)
                ctrl.StyleSetForeground(st, back)
            except Exception:
                pass





def _force_full_style(ctrl):
    # with a container lexer, regions Scintilla has not styled yet would
    # otherwise paint with the control's default (white) background
    try:
        ctrl.ClearDocumentStyle()
    except Exception:
        pass
    try:
        ctrl.Colourise(0, -1)
    except Exception:
        pass
    try:
        ctrl.Refresh()
    except Exception:
        pass


def configure_qbx_stc(ctrl, readonly=False, theme=None):
    """Set up a StyledTextCtrl as a QBX code editor."""
    tname = theme_name(theme) if theme else CURRENT_THEME[0]
    ctrl._qbx_theme = tname
    t = THEMES[tname]
    ctrl.SetLexer(stc.STC_LEX_CONTAINER)
    ctrl.Bind(stc.EVT_STC_STYLENEEDED, _on_style_needed)
    face, size = default_face()
    ctrl._qbx_face = face
    ctrl._qbx_size = size
    _apply_styles(ctrl, t, face, size)
    _apply_chrome(ctrl, t)
    ctrl.SetTabWidth(4)
    guides = getattr(stc, 'STC_INDENTGUID_LOOKBOTH',
                     getattr(stc, 'SC_IV_LOOKBOTH', None))
    if guides is not None:
        try:
            ctrl.SetIndentationGuides(guides)
        except Exception:
            pass
    ctrl.SetMarginType(1, stc.STC_MARGIN_NUMBER)
    ctrl.SetMarginWidth(1, ctrl.FromDIP(44))
    ctrl.SetMarginWidth(0, 0)
    ctrl.SetReadOnly(readonly)
    _force_full_style(ctrl)
    ALL_EDITORS.append(ctrl)


def apply_editor_font(ctrl, face, size):
    """Change the editor font at runtime (re-issues every STC style)."""
    if not hasattr(ctrl, 'StyleSetSpec'):
        ctrl.SetFont(wx.Font(int(size), wx.FONTFAMILY_TELETYPE,
                             wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL,
                             False, str(face)))
        return
    ctrl._qbx_face = str(face)
    ctrl._qbx_size = int(size)
    t = THEMES[getattr(ctrl, '_qbx_theme', CURRENT_THEME[0])]
    _apply_styles(ctrl, t, str(face), int(size))
    _force_full_style(ctrl)
    ctrl.Refresh()


def apply_editor_theme(ctrl, theme=None):
    """Switch an editor's theme at runtime (re-issues every STC style)."""
    tname = theme_name(theme) if theme else CURRENT_THEME[0]
    ctrl._qbx_theme = tname
    t = THEMES[tname]
    if not hasattr(ctrl, 'StyleSetSpec'):
        return
    face = getattr(ctrl, '_qbx_face', None) or default_face()[0]
    size = getattr(ctrl, '_qbx_size', None) or default_face()[1]
    _apply_styles(ctrl, t, face, size)
    _apply_chrome(ctrl, t)
    _force_full_style(ctrl)
    ctrl.Refresh()


def apply_theme_all(theme=None):
    """Apply a theme to every live editor (all builders + registry)."""
    if theme is not None:
        set_theme(theme)
    for ed in list(ALL_EDITORS):
        try:
            if ed.IsBeingDeleted():
                ALL_EDITORS.remove(ed)
                continue
            apply_editor_theme(ed)
        except Exception:
            try:
                ALL_EDITORS.remove(ed)
            except Exception:
                pass


def default_face():
    candidates = ['Courier New', 'Consolas', 'Menlo', 'DejaVu Sans Mono']
    for face in candidates:
        f = wx.Font(12, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL,
                    wx.FONTWEIGHT_NORMAL, False, face)
        if f.IsOk() and f.GetFaceName().lower() == face.lower():
            return face, 12
    return 'Courier New', 12


def _word(text, i, n):
    j = i
    while j < n and (text[j].isalnum() or text[j] == '_'):
        j += 1
    return j


def _byte_offsets(text):
    """Scintilla styles by UTF-8 byte offset; runs are in char offsets."""
    boff = [0] * (len(text) + 1)
    b = 0
    for idx in range(len(text)):
        o = ord(text[idx])
        b += 1 if o < 0x80 else (2 if o < 0x800 else (3 if o < 0x10000 else 4))
        boff[idx + 1] = b
    return boff


def _on_style_needed(event):
    """Container lexer: tokenize the document and style runs."""
    ctrl = event.GetEventObject()
    text = ctrl.GetText()
    n = len(text)
    runs = []
    i = 0
    prev_word = ''
    while i < n:
        c = text[i]
        if c == "'":
            j = text.find('\n', i)
            j = n if j == -1 else j
            runs.append((i, j, STYLE_COMMENT))
            i = j
        elif c == '"':
            j = i + 1
            while j < n:
                if text[j] == '"':
                    if j + 1 < n and text[j + 1] == '"':
                        j += 2
                        continue
                    j += 1
                    break
                if text[j] == '{' and j + 1 < n and \
                        (text[j + 1].isalpha() or text[j + 1] == '_'):
                    k = text.find('}', j + 2)
                    k = n if k == -1 else k + 1
                    runs.append((i, j, STYLE_STRING))
                    runs.append((j, k, STYLE_INTERP))
                    i = k
                    j = k
                    continue
                j += 1
            runs.append((i, j, STYLE_STRING))
            i = j
        elif c.isdigit():
            j = i
            while j < n and (text[j].isdigit() or text[j] == '.' or
                             (text[j] in 'eE' and j + 1 < n and
                              (text[j + 1].isdigit() or text[j + 1] in '+-'))):
                j += 1
            runs.append((i, j, STYLE_NUMBER))
            i = j
        elif c.isalpha() or c == '_':
            j = _word(text, i, n)
            w = text[i:j].upper()
            if w == 'REM':
                k = text.find('\n', i)
                k = n if k == -1 else k
                runs.append((i, k, STYLE_COMMENT))
                i = k
            elif w in _NAMESPACES and j < n and text[j] == '.':
                runs.append((i, j, STYLE_NAMESPACE))
                i = j
            elif w in _KEYWORDS:
                runs.append((i, j, STYLE_KEYWORD))
                i = j
            elif prev_word in _DECL_AFTER:
                runs.append((i, j, STYLE_DECL))
                i = j
            else:
                i = j
            if w not in ('REM',):
                prev_word = w
        elif c in _OPS:
            runs.append((i, i + 1, STYLE_OPERATOR))
            i += 1
            prev_word = ''
        else:
            i += 1
    ctrl.StartStyling(0)
    prev = 0
    boff = _byte_offsets(text)
    for s, e, kind in runs:
        bs, be = boff[s], boff[e]
        if bs > prev:
            ctrl.SetStyling(bs - prev, STYLE_DEFAULT)
        ctrl.SetStyling(be - bs, kind)
        prev = be
    if prev < boff[n]:
        ctrl.SetStyling(boff[n] - prev, STYLE_DEFAULT)
    event.Skip()
