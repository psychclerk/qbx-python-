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

_KEYWORDS = frozenset(QBX_KEYWORDS.split())
_OPS = set('+-*/%=<>()[]{},.:;&|!')


def configure_qbx_stc(ctrl, readonly=False):
    """Set up a StyledTextCtrl as a QBX code editor."""
    ctrl.SetLexer(stc.STC_LEX_CONTAINER)
    ctrl.Bind(stc.EVT_STC_STYLENEEDED, _on_style_needed)
    face, size = default_face()
    ctrl.StyleSetSpec(STYLE_DEFAULT, 'fore:#000000,face:%s,size:%d' % (face, size))
    ctrl.StyleSetSpec(STYLE_COMMENT, 'fore:#008000,italic,face:%s,size:%d' % (face, size))
    ctrl.StyleSetSpec(STYLE_NUMBER, 'fore:#0000FF,face:%s,size:%d' % (face, size))
    ctrl.StyleSetSpec(STYLE_STRING, 'fore:#A31515,face:%s,size:%d' % (face, size))
    ctrl.StyleSetSpec(STYLE_KEYWORD, 'fore:#000080,bold,face:%s,size:%d' % (face, size))
    ctrl.StyleSetSpec(STYLE_OPERATOR, 'fore:#444444,face:%s,size:%d' % (face, size))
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


def default_face():
    candidates = ['Consolas', 'Menlo', 'DejaVu Sans Mono', 'Courier New']
    for face in candidates:
        f = wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL,
                    wx.FONTWEIGHT_NORMAL, False, face)
        if f.IsOk() and f.GetFaceName().lower() == face.lower():
            return face, 10
    return 'Courier New', 10


def _on_style_needed(event):
    """Container lexer: tokenize the document and style runs."""
    ctrl = event.GetEventObject()
    text = ctrl.GetText()
    n = len(text)
    runs = []
    i = 0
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
            j = i
            while j < n and (text[j].isalnum() or text[j] == '_'):
                j += 1
            if text[i:j].upper() == 'REM':
                k = text.find('\n', i)
                k = n if k == -1 else k
                runs.append((i, k, STYLE_COMMENT))
                i = k
            else:
                if text[i:j].upper() in _KEYWORDS:
                    runs.append((i, j, STYLE_KEYWORD))
                i = j
        elif c in _OPS:
            runs.append((i, i + 1, STYLE_OPERATOR))
            i += 1
        else:
            i += 1
    ctrl.StartStyling(0)
    prev = 0
    for s, e, kind in runs:
        if s > prev:
            ctrl.SetStyling(s - prev, STYLE_DEFAULT)
        ctrl.SetStyling(e - s, kind)
        prev = e
    if prev < n:
        ctrl.SetStyling(n - prev, STYLE_DEFAULT)
    event.Skip()
