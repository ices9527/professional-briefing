from __future__ import annotations

import html

from professional_briefing.document import BriefingDocument


def render_html(doc: BriefingDocument) -> str:
    title = html.escape(doc.title)
    bullets = doc.bullets or ["本期无要点"]
    bullets_li = "\n".join(f"<li>{html.escape(b)}</li>" for b in bullets)
    disclaimer = html.escape(doc.disclaimer)
    date = html.escape(doc.meta.date)

    return f"""<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{title}</title>
    <style>
      body {{
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans SC",
          "Helvetica Neue", Arial, sans-serif;
        margin: 24px;
      }}
      header h1 {{ margin: 0; font-size: 22px; }}
      header .meta {{ margin-top: 6px; color: #666; font-size: 12px; }}
      main {{ margin-top: 18px; }}
      ul {{ padding-left: 18px; }}
      footer {{
        margin-top: 24px;
        padding-top: 12px;
        border-top: 1px solid #eee;
        color: #666;
        font-size: 12px;
      }}
    </style>
  </head>
  <body>
    <header>
      <h1>{title}</h1>
      <div class="meta">
        {date} · {html.escape(doc.meta.timezone)} · {html.escape(doc.meta.version)}
      </div>
    </header>
    <main>
      <ul>
        {bullets_li}
      </ul>
    </main>
    <footer>{disclaimer}</footer>
  </body>
</html>
"""
