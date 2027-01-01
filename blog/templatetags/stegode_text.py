"""
Simple, safe text formatting filters for Stegode posts and comments.

Supports:
- Fenced code blocks: ```python ... ```
- Inline code: `code`
- Bold (**text**) and italic (*text*)
- Safe links: [label](https://example.com)
- Clickable @mentions: @abhinavgautam08 -> /abhinavgautam08/

Security note:
We ALWAYS escape raw HTML first so users cannot inject <script> tags.
"""

import re
from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

CODE_BLOCK_RE = re.compile(r"```([a-zA-Z0-9_+-]*)\n?(.*?)```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
ITALIC_RE = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+|/[^\s)]*)\)")
MENTION_RE = re.compile(r"(?<![\w/])@([A-Za-z0-9_.-]{2,40})")


def _format_inline(escaped_text):
    """Apply simple inline formatting to already HTML-escaped text."""
    # DSA: Stash-and-restore list — temporarily hide inline `code` behind tokens
    # so bold/link/mention rules never alter characters inside code snippets.
    code_slots = []

    def stash_inline_code(match):
        snippet = match.group(1)
        html = (
            '<code class="px-1.5 py-0.5 rounded bg-white/10 '
            'text-orange-200 font-mono text-[0.88em]">'
            f"{snippet}</code>"
        )
        code_slots.append(html)
        return f"@@CODE{len(code_slots) - 1}@@"

    text = INLINE_CODE_RE.sub(stash_inline_code, escaped_text)
    text = LINK_RE.sub(
        r'<a href="\2" target="_blank" rel="noopener" class="text-orange-300 hover:underline">\1</a>',
        text,
    )
    text = BOLD_RE.sub(r'<strong class="font-semibold text-white">\1</strong>', text)
    text = ITALIC_RE.sub(r'<em class="italic">\1</em>', text)
    text = MENTION_RE.sub(
        r'<a href="/\1/" class="text-orange-300 font-medium hover:underline">@\1</a>',
        text,
    )
    text = text.replace("\n", "<br>")

    for idx, html in enumerate(code_slots):
        text = text.replace(f"@@CODE{idx}@@", html)
    return text


@register.filter(name="render_stegode_text")
def render_stegode_text(value):
    """Render safe Markdown-lite formatting, code blocks, and @mentions."""
    if not value:
        return ""

    raw = str(value).replace("\r\n", "\n")
    parts = []
    pos = 0

    for match in CODE_BLOCK_RE.finditer(raw):
        before = raw[pos:match.start()]
        if before:
            parts.append(_format_inline(escape(before)))

        lang = escape(match.group(1).strip() or "code")
        code = escape(match.group(2).strip("\n"))
        # The copy button is handled by static/js/code-copy.js. It copies the text of the
        # <code> element next to it, so nothing extra is stored in the HTML.
        parts.append(
            '<div class="code-block my-3 rounded-md overflow-hidden border border-white/10 bg-[#0b0d12]">'
            '<div class="pl-3 pr-1.5 py-1 flex items-center justify-between gap-2 '
            'text-[10px] uppercase tracking-wider text-slate-400 border-b border-white/10 font-mono">'
            f"<span>{lang}</span>"
            '<button type="button" class="code-copy shrink-0 rounded px-2 py-0.5 normal-case tracking-normal '
            'text-orange-200 hover:bg-white/10 transition" aria-label="Copy code">Copy</button>'
            "</div>"
            f'<pre class="p-3 overflow-x-auto text-xs sm:text-sm font-mono text-slate-100 leading-relaxed"><code>{code}</code></pre>'
            "</div>"
        )
        pos = match.end()

    tail = raw[pos:]
    if tail:
        parts.append(_format_inline(escape(tail)))

    return mark_safe("".join(parts))
