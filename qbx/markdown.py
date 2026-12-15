"""Minimal Markdown to HTML converter (no external dependencies)."""

import re


def _inline(s):
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'__(.+?)__', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    s = re.sub(r'_([^_]+)_', r'<em>\1</em>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)',
               r'<a href="\2">\1</a>', s)
    return s


def to_html(text):
    lines = str(text).replace('\r\n', '\n').split('\n')
    out = []
    para = []
    list_tag = None
    code = False
    code_buf = []

    def flush_para():
        if para:
            out.append('<p>%s</p>' % _inline(' '.join(para)))
            del para[:]

    def flush_list():
        nonlocal list_tag
        if list_tag:
            out.append('</%s>' % list_tag)
            list_tag = None

    for raw in lines:
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith('```'):
            if code:
                out.append('<pre><code>%s</code></pre>'
                           % '\n'.join(code_buf))
                code_buf = []
                code = False
            else:
                flush_para()
                flush_list()
                code = True
            continue
        if code:
            code_buf.append(line)
            continue
        if not stripped:
            flush_para()
            flush_list()
            continue
        m = re.match(r'(#{1,6})\s+(.*)', stripped)
        if m:
            flush_para()
            flush_list()
            level = len(m.group(1))
            out.append('<h%d>%s</h%d>'
                       % (level, _inline(m.group(2)), level))
            continue
        if re.match(r'(-{3,}|\*{3,}|_{3,})$', stripped):
            flush_para()
            flush_list()
            out.append('<hr>')
            continue
        m = re.match(r'[-*+]\s+(.*)', stripped)
        if m:
            flush_para()
            if list_tag != 'ul':
                flush_list()
                out.append('<ul>')
                list_tag = 'ul'
            out.append('<li>%s</li>' % _inline(m.group(1)))
            continue
        m = re.match(r'\d+[.)]\s+(.*)', stripped)
        if m:
            flush_para()
            if list_tag != 'ol':
                flush_list()
                out.append('<ol>')
                list_tag = 'ol'
            out.append('<li>%s</li>' % _inline(m.group(1)))
            continue
        if stripped.startswith('&gt;') or stripped.startswith('>'):
            flush_para()
            flush_list()
            out.append('<blockquote>%s</blockquote>'
                       % _inline(stripped.lstrip('>').strip()))
            continue
        para.append(stripped)
    if code:
        out.append('<pre><code>%s</code></pre>' % '\n'.join(code_buf))
    flush_para()
    flush_list()
    return ('\n'.join(out) or '<p></p>')
