import os
import base64
import sys

DATA_DIR = "data/www"
NOTIFICATIONS_MARKERS = (
    ("<!-- NUT_NOTIFICATIONS_BEGIN -->", "<!-- NUT_NOTIFICATIONS_END -->"),
    ("// NUT_NOTIFICATIONS_BEGIN", "// NUT_NOTIFICATIONS_END"),
    ("/* NUT_NOTIFICATIONS_BEGIN */", "/* NUT_NOTIFICATIONS_END */"),
)


def strip_notifications(text):
    """Remove every marked notifications feature block from a source file."""
    for begin, end in NOTIFICATIONS_MARKERS:
        while begin in text:
            start = text.index(begin)
            end_start = text.index(end, start + len(begin))
            finish = end_start + len(end)
            text = text[:start] + text[finish:]
    return text


def inline_page(src_name, js_names, out_name, no_psram=False):
    """Inline favicon, bundle.css, logo and the page scripts into a single HTML file."""
    src_file = os.path.join(DATA_DIR, src_name)

    if not os.path.exists(src_file):
        print(f"{src_file} not found.")
        return

    with open(src_file, "r", encoding="utf-8") as f:
        html = f.read()

    if no_psram:
        html = strip_notifications(html)

    # Inline favicon
    favicon_path = os.path.join(DATA_DIR, "favicon.ico")
    if os.path.exists(favicon_path):
        with open(favicon_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
            html = html.replace('<link rel="icon" type="image/x-icon" href="favicon.ico">', f'<link rel="icon" type="image/x-icon" href="data:image/x-icon;base64,{b64}">')

    # Inline CSS
    css_path = os.path.join(DATA_DIR, "bundle.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()
            if no_psram:
                css = strip_notifications(css)
            html = html.replace('<link rel="stylesheet" href="bundle.css?v=1.2.0">', f'<style>{css}</style>')

    # Inline Logo
    logo_path = os.path.join(DATA_DIR, "logo.png")
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
            html = html.replace('<img src="logo.png" alt="Logo">', f'<img src="data:image/png;base64,{b64}" alt="Logo">')

    # Inline JS
    for js_name in js_names:
        js_path = os.path.join(DATA_DIR, js_name)
        if os.path.exists(js_path):
            with open(js_path, "r", encoding="utf-8") as f:
                js = f.read()
                if no_psram and js_name == "bundle.js":
                    js = strip_notifications(js)
                html = html.replace(f'<script src="{js_name}?v=1.2.0"></script>', f'<script>{js}</script>')

    out_file = os.path.join(DATA_DIR, out_name)
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Successfully created {out_file} (size: {len(html)} bytes)")


def inline_assets(no_psram=False):
    suffix = "_no_psram" if no_psram else ""
    inline_page("index.html", ["release_check.js", "bundle.js"], f"index_inlined{suffix}.html", no_psram)
    inline_page("login.html", ["login.js"], f"login_inlined{suffix}.html", no_psram)


if __name__ == "__main__":
    inline_assets("--no-psram" in sys.argv[1:])
