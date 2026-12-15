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


def _spec(kind, face, size):
    base = 'face:%s,size:%d' % (face, size)
    if kind == STYLE_COMMENT:
        return 'fore:#008000,italic,' + base
    if kind == STYLE_NUMBER:
        return 'fore:#0000FF,' + base
    if kind == STYLE_STRING:
        return 'fore:#A31515,' + base
    if kind == STYLE_KEYWORD:
        return 'fore:#000080,bold,' + base
    if kind == STYLE_NAMESPACE:
        return 'fore:#0E7A7A,bold,' + base
    if kind == STYLE_INTERP:
        return 'fore:#7A3E9D,bold,' + base
    if kind == STYLE_DECL:
        return 'fore:#8B4513,bold,' + base
    if kind == STYLE_OPERATOR:
        return 'fore:#444444,' + base
    return 'fore:#000000,' + base


def _apply_styles(ctrl, face, size):
    for kind in (STYLE_DEFAULT, STYLE_COMMENT, STYLE_NUMBER, STYLE_STRING,
                 STYLE_KEYWORD, STYLE_OPERATOR, STYLE_NAMESPACE,
                 STYLE_INTERP, STYLE_DECL):
        ctrl.StyleSetSpec(kind, _spec(kind, face, size))


def configure_qbx_stc(ctrl, readonly=False):
    """Set up a StyledTextCtrl as a QBX code editor."""
    ctrl.SetLexer(stc.STC_LEX_CONTAINER)
    ctrl.Bind(stc.EVT_STC_STYLENEEDED, _on_style_needed)
    face, size = default_face()
    ctrl._qbx_face = face
    ctrl._qbx_size = size
    _apply_styles(ctrl, face, size)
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
    ctrl.Colourise(0, -1)


def apply_editor_font(ctrl, face, size):
    """Change the editor font at runtime (re-issues every STC style)."""
    if not hasattr(ctrl, 'StyleSetSpec'):
        ctrl.SetFont(wx.Font(int(size), wx.FONTFAMILY_TELETYPE,
                             wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL,
                             False, str(face)))
        return
    ctrl._qbx_face = str(face)
    ctrl._qbx_size = int(size)
    _apply_styles(ctrl, str(face), int(size))
    ctrl.Colourise(0, -1)
    ctrl.Refresh()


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
