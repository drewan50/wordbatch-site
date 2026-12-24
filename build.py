#!/usr/bin/env python3
"""Builds index.html, support.html and privacy-policy.html, each holding every language.

Run:  python3 build.py        (no packages needed)
      python3 build.py --check  fails if the HTML is out of date or a language differs in structure

English text is in index.md, support.md and privacy-policy.md; translations are in i18n/<lang>/ under the
same names. Edit those, never the three HTML files. Every change to English needs the same change in all six
translations. The page shows the visitor's language (or ?lang=xx); without JavaScript it shows English.

Only the Markdown these files use is understood: "#"/"##" headings, paragraphs, "- " lists, two trailing
spaces for a line break, **bold**, _italic_ and [links](url).
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGES = ("index", "support", "privacy-policy")
EMAIL = "SundaySpinSupport@gmail.com"

# code -> (name in its own language, "Privacy Policy", "Support", "French word list")
LANGS = {
    "en": ("English", "Privacy Policy", "Support", "French word list"),
    "es": ("Español", "Política de privacidad", "Soporte", "Lista de palabras en francés (en inglés)"),
    "fr": ("Français", "Confidentialité", "Assistance", "Liste des mots français (en anglais)"),
    "de": ("Deutsch", "Datenschutz", "Support", "Französische Wortliste (auf Englisch)"),
    "pt-BR": ("Português (Brasil)", "Política de Privacidade", "Suporte", "Lista de palavras em francês (em inglês)"),
    "ja": ("日本語", "プライバシーポリシー", "サポート", "フランス語の単語リスト(英語)"),
    "ko": ("한국어", "개인정보 처리방침", "지원", "프랑스어 단어 목록(영어)"),
}


def inline(text, lang):
    text = html.escape(text, quote=False)

    def link(match):
        label, url = match.group(1), match.group(2)
        # Keep the chosen language when moving between the three translated pages.
        if url.endswith(".html") and url[:-5] in PAGES:
            url += f"?lang={lang}"
        return f'<a href="{url}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"^_(.+)_$", r"\1", text)


def parse(path):
    """The page as [(kind, payload)] blocks: h1, h2, p (list of lines), ul (list of items)."""
    blocks = []
    for chunk in re.split(r"\n\s*\n", path.read_text(encoding="utf-8").strip()):
        lines = chunk.split("\n")
        if lines[0].startswith("## "):
            blocks.append(("h2", lines[0][3:].strip()))
            lines = lines[1:]
            if not lines:
                continue
        if lines[0].startswith("# "):
            blocks.append(("h1", lines[0][2:].strip()))
        elif lines[0].startswith("- "):
            items = []
            for line in lines:
                if line.startswith("- "):
                    items.append(line[2:].strip())
                else:
                    items[-1] += " " + line.strip()
            blocks.append(("ul", items))
        else:
            # A line ending in two spaces keeps its break; other wrapped lines are joined.
            out, current = [], []
            for line in lines:
                current.append(line.strip())
                if line.endswith("  "):
                    out.append(" ".join(current))
                    current = []
            if current:
                out.append(" ".join(current))
            blocks.append(("p", out))
    return blocks


def render(blocks, lang, indent="      "):
    out = []
    for kind, payload in blocks:
        if kind == "h2":
            out.append(f"<h2>{inline(payload, lang)}</h2>")
        elif kind == "ul":
            out.append("<ul>")
            out.extend(f"  <li>{inline(item, lang)}</li>" for item in payload)
            out.append("</ul>")
        elif kind == "p":
            out.append("<p>" + "<br>\n".join(inline(line, lang) for line in payload) + "</p>")
    return "\n".join(indent + line for line in "\n".join(out).split("\n"))


def source(page, lang):
    return ROOT / f"{page}.md" if lang == "en" else ROOT / "i18n" / lang / f"{page}.md"


def body(page, lang, blocks):
    _, privacy, support, french = LANGS[lang]
    if page == "index":
        return f"""    <div class="hero">
      <div class="glow">🍪</div>
      <h1>Word Batch</h1>
{render(blocks[1:], lang)}
      <div class="links">
        <a class="primary" href="privacy-policy.html?lang={lang}">{privacy}</a>
        <a class="secondary" href="support.html?lang={lang}">{support}</a>
      </div>
    </div>
    <footer>
      &copy; 2026 Word Batch &middot; {EMAIL} &middot; <a href="french-words.html">{french}</a>
    </footer>"""
    active = lambda name: ' class="active"' if name == page else ""
    heading = privacy if page == "privacy-policy" else support
    # blocks[0] is the file's own title, blocks[1] the line shown under the heading.
    return f"""    <a class="eyebrow" href="index.html?lang={lang}">← Word Batch</a>
    <div class="nav">
      <a{active("privacy-policy")} href="privacy-policy.html?lang={lang}">{privacy}</a>
      <a{active("support")} href="support.html?lang={lang}">{support}</a>
    </div>
    <h1>{heading}</h1>
    <div class="updated">{render(blocks[1:2], lang, "")[3:-4]}</div>
    <div class="card">
{render(blocks[2:], lang)}
    </div>
    <footer>&copy; 2026 Word Batch</footer>"""


def title(page, lang):
    _, privacy, support, _ = LANGS[lang]
    if page == "index":
        return "Word Batch"
    return f"Word Batch — {privacy if page == 'privacy-policy' else support}"


SCRIPT = """<script>
(function () {
  var titles = %s;
  function match(tag) {
    var base = String(tag || "").toLowerCase().split("-")[0];
    if (base === "pt") return "pt-BR";
    return titles[base] ? base : null;
  }
  var lang = match(new URLSearchParams(location.search).get("lang"));
  var preferred = navigator.languages || [navigator.language];
  for (var i = 0; !lang && i < preferred.length; i++) lang = match(preferred[i]);
  lang = lang || "en";
  document.documentElement.lang = lang;
  document.title = titles[lang];
})();
</script>"""


def build(page):
    titles = {lang: title(page, lang) for lang in LANGS}
    sections = "\n".join(
        f'  <div class="lang" data-l="{lang}" lang="{lang}">\n{body(page, lang, parse(source(page, lang)))}\n  </div>'
        for lang in LANGS
    )
    switcher = "\n".join(
        f'    <a data-l-link="{lang}" lang="{lang}" href="?lang={lang}">{LANGS[lang][0]}</a>' for lang in LANGS
    )
    return f"""<!doctype html>
<!-- Built by build.py from the .md files. Do not edit this file by hand. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titles["en"]}</title>
<link rel="stylesheet" href="style.css">
{SCRIPT % json.dumps(titles, ensure_ascii=False)}
</head>
<body>
<div class="wrap">
  <nav class="languages" aria-label="Language">
{switcher}
  </nav>
{sections}
</div>
</body>
</html>
"""


def shape(path):
    """What must match between a translation and the English file: the blocks and the link targets."""
    blocks = parse(path)
    kinds = [(kind, len(payload) if kind in ("p", "ul") else 0) for kind, payload in blocks]
    links = re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8"))
    return kinds, links


def main():
    check = "--check" in sys.argv[1:]
    problems = []
    for page in PAGES:
        english_kinds, english_links = shape(source(page, "en"))
        for lang in LANGS:
            if lang == "en":
                continue
            kinds, links = shape(source(page, lang))
            if page == "privacy-policy":
                # A translation has one extra paragraph: the note that the English version applies.
                kinds = kinds[:2] + kinds[3:]
                links = [url for url in links if url != "privacy-policy.html?lang=en"]
            if kinds != english_kinds:
                problems.append(f"{lang}/{page}: blocks differ from English")
            if links != english_links:
                problems.append(f"{lang}/{page}: links {links} differ from English {english_links}")
        text = build(page)
        target = ROOT / f"{page}.html"
        if check:
            if target.read_text(encoding="utf-8") != text:
                problems.append(f"{page}.html is out of date: run python3 build.py")
        else:
            target.write_text(text, encoding="utf-8")
    for problem in problems:
        print(problem)
    print("FAILED" if problems else "OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
