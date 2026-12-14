"""Shared wx.stc configuration with QBX syntax highlighting."""
import wx
import wx.stc as stc
from .lexer import QBX_KEYWORDS


def configure_qbx_stc(ctrl, readonly=False):
    """Set up a StyledTextCtrl as a QBX code editor (BASIC lexer)."""
    ctrl.SetLexer(stc.STC_LEX_BASIC)
    ctrl.SetKeyWords(0, QBX_KEYWORDS)
    ctrl.StyleSetSpec(stc.STC_B_DEFAULT,
                      'fore:#000000,face:%s,size:%d' % default_face())
    ctrl.StyleSetSpec(stc.STC_B_COMMENT, 'fore:#008000,italic')
    ctrl.StyleSetSpec(stc.STC_B_NUMBER, 'fore:#0000FF')
    ctrl.StyleSetSpec(stc.STC_B_STRING, 'fore:#A31515')
    ctrl.StyleSetSpec(stc.STC_B_KEYWORD, 'fore:#000080,bold')
    ctrl.StyleSetSpec(stc.STC_B_KEYWORD2, 'fore:#7038A8,bold')
    ctrl.StyleSetSpec(stc.STC_B_OPERATOR, 'fore:#444444')
    ctrl.StyleSetSpec(stc.STC_B_IDENTIFIER, 'fore:#000000')
    ctrl.SetTabWidth(4)
    ctrl.SetIndentationGuides(stc.SC_IV_LOOKBOTH)
    ctrl.SetMarginType(1, stc.STC_MARGIN_NUMBER)
    ctrl.SetMarginWidth(1, ctrl.FromDIP(44))
    ctrl.SetMarginWidth(0, 0)
    ctrl.SetReadOnly(readonly)
    ctrl.Colourise(0, -1)


def default_face():
    for face in ('Consolas', 'Menlo', 'DejaVu Sans Mono', 'Courier New'):
        f = wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL,
                    wx.FONTWEIGHT_NORMAL, face=face)
        if f.IsOk() and f.GetFaceName().lower() == face.lower():
            return face, 10
    return 'Courier New', 10
