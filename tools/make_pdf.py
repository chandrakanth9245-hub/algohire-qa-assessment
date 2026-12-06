"""Builds report/report.pdf from report/report.md (markdown -> HTML -> headless Chromium PDF; mermaid rendered)."""
import re, markdown, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
md = (root / "report/report.md").read_text()
blocks = []
def keep(m):
    blocks.append(m.group(1)); return f"\n\nMERMAIDBLOCK{len(blocks)-1}\n\n"
md = re.sub(r"```mermaid\n(.*?)```", keep, md, flags=re.S)
html = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
for i, b in enumerate(blocks):
    html = html.replace(f"<p>MERMAIDBLOCK{i}</p>", f'<div class="mermaid">{b}</div>')
page = f"""<!doctype html><html><head><meta charset="utf-8"><title>QA report - S. Chandrakanth</title>
<style>body{{font-family:Arial,Helvetica,sans-serif;font-size:10.5pt;line-height:1.4;color:#222;margin:0}}
h1{{font-size:18pt;color:#1F4E78}} h2{{font-size:14pt;color:#1F4E78;border-bottom:2px solid #1F4E78;padding-bottom:2px;margin-top:22px}}
h3{{font-size:11.5pt;margin:14px 0 4px}} table{{border-collapse:collapse;width:100%;margin:6px 0;font-size:9.5pt}}
th,td{{border:1px solid #bbb;padding:3px 5px;vertical-align:top;text-align:left}} th{{background:#e8eef5}}
code{{background:#f3f3f3;padding:0 3px;font-size:9pt}} pre{{background:#f6f6f6;padding:8px;font-size:8.5pt;white-space:pre-wrap}}
blockquote{{border-left:4px solid #f0ad4e;margin:6px 0;padding:4px 10px;background:#fff8ec}} ul{{margin:4px 0}} li{{margin:2px 0}}
.mermaid{{text-align:center;margin:8px auto;max-width:520px}}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script></head><body>{html}
<script>window.mermaid && mermaid.initialize({{startOnLoad:true, theme:'neutral'}});</script></body></html>"""
(root / "report/report.html").write_text(page)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto((root / "report/report.html").as_uri(), wait_until="networkidle"); pg.wait_for_timeout(2500)
    pg.pdf(path=str(root / "report/report.pdf"), format="A4", margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"},
           display_header_footer=True, header_template="<span></span>",
           footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#888">S. Chandrakanth – Algohire QA take-home – page <span class="pageNumber"></span>/<span class="totalPages"></span></div>')
    b.close()
print("ok")
