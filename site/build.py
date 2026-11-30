#!/usr/bin/env python3
"""Génère le site GitHub Pages (docs/) à partir des sources LaTeX du CV.

Usage :  python3 site/build.py
Produit  docs/index.html (FR), docs/en/index.html (EN), le logo et,
s'ils existent, les PDF compilés (fr/cv.pdf, en/cv.pdf).

Le parseur est volontairement simple : il lit cv.tex en suivant les
\\input{sections/...}, ligne par ligne, et reconnaît les macros du modèle
(\\cvname, \\contact, \\skillgroup, \\company, \\project, \\item, \\row, ...). Toute modification du CV se fait donc
uniquement dans les .tex, puis on relance ce script.
"""
from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
TEMPLATE = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")

LANGS = {
    "fr": {
        "out": DOCS, "prefix": "", "html_lang": "fr",
        "switch_label": "English", "switch_href": "en/",
        "pdf": "Télécharger le CV (PDF)", "tech": "Environnement technique",
        "description": "CV de Thierry Allard Saint Albin, développeur Full Stack et IoT.",
    },
    "en": {
        "out": DOCS / "en", "prefix": "../", "html_lang": "en",
        "switch_label": "Français", "switch_href": "../",
        "pdf": "Download résumé (PDF)", "tech": "Technical environment",
        "description": "Résumé of Thierry Allard Saint Albin, Full Stack and IoT developer.",
    },
}

# ------------------------------------------------------------------ LaTeX → HTML (inline)
SYMBOLS = {"&": "&amp;", "#": "#", "%": "%", "_": "_", "$": "$", "{": "{", "}": "}",
           ",": "&thinsp;", " ": " "}
DROP_WITH_ARGS = {"color": 1, "fontsize": 2, "vspace": 1, "hspace": 1, "rule": 2,
                  "includegraphics": 1, "colorbox": 1, "setlength": 2}


def read_group(s: str, i: int) -> tuple[str, int]:
    """s[i] == '{' : renvoie (contenu, index après l'accolade fermante)."""
    assert s[i] == "{", s[i:i + 30]
    depth, j = 0, i
    while j < len(s):
        c = s[j]
        if c == "\\":
            j += 2
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError("accolade non fermée : " + s[i:i + 40])


def skip_ws(s: str, i: int) -> int:
    while i < len(s) and s[i] in " \t\n":
        i += 1
    return i


def read_args(s: str, i: int, n: int) -> tuple[list[str], int]:
    """Lit un éventuel argument optionnel [..] puis n arguments {..}."""
    args = []
    i = skip_ws(s, i)
    if i < len(s) and s[i] == "[":
        j = s.index("]", i)
        args.append(s[i + 1:j])
        i = j + 1
    else:
        args.append("")
    for _ in range(n):
        i = skip_ws(s, i)
        a, i = read_group(s, i)
        args.append(a)
    return args, i


def tex(s: str) -> str:
    """Convertit un fragment LaTeX inline en HTML."""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            if i + 1 < len(s) and s[i + 1] == "\\":
                out.append("<br>")
                i += 2
                continue
            m = re.match(r"[A-Za-z]+", s[i + 1:])
            if not m:  # symbole échappé : \& \# ...
                out.append(SYMBOLS.get(s[i + 1], html.escape(s[i + 1])))
                i += 2
                continue
            name, i = m.group(0), i + 1 + len(m.group(0))
            if i < len(s) and s[i] == "*":  # \vspace*, \hspace*
                i += 1
            if name in ("textbf", "textit", "emph", "MakeUppercase", "skilltag", "href"):
                n = 2 if name == "href" else 1
                (_, *a), i = read_args(s, i, n)
                if name == "textbf":
                    out.append(f"<strong>{tex(a[0])}</strong>")
                elif name in ("textit", "emph"):
                    out.append(f"<em>{tex(a[0])}</em>")
                elif name == "skilltag":
                    out.append(f'<span class="tag">{tex(a[0])}</span>')
                elif name == "href":
                    out.append(f'<a href="{html.escape(a[0])}">{tex(a[1])}</a>')
                else:
                    out.append(tex(a[0]))
            elif name in DROP_WITH_ARGS:
                _, i = read_args(s, i, DROP_WITH_ARGS[name])
            elif name == "lineskip":
                i = re.match(r"\s*=\s*[\d.]+\s*pt", s[i:]).end() + i
            else:  # \small, \par, \lightfont, \selectfont, \itshape, ...
                if i < len(s) and s[i] == " ":
                    i += 1
            continue
        if c == "{":
            inner, i = read_group(s, i)
            out.append(tex(inner))
            continue
        if c == "}":  # accolade fermante orpheline (groupe ouvert sur une autre ligne)
            pass
        elif c == "~":
            out.append("&nbsp;")
        elif c == "%":
            break
        else:
            out.append(html.escape(c, quote=False))
        i += 1
    return re.sub(r"\s+", " ", "".join(out)).strip()


def macro(line: str, name: str, n: int) -> list[str] | None:
    """Si la ligne commence par \\name, renvoie ses n arguments bruts."""
    m = re.match(r"\s*\\" + name + r"(?![A-Za-z])", line)
    if not m:
        return None
    args, _ = read_args(line, m.end(), n)
    return args[1:] if n else []


# ------------------------------------------------------------------ Parsing du document
def expand(path: Path, base: Path) -> list[str]:
    """Lit un .tex en remplaçant récursivement les \\input{...} (chemins relatifs
    au dossier de compilation `base`, comme le fait lualatex)."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*\\input\{([^}]*)\}", line)
        if m:
            inc = base / m.group(1)
            out += expand(inc if inc.suffix == ".tex" else inc.with_suffix(".tex"), base)
        else:
            out.append(line)
    return out


def parse(lines: list[str]) -> dict:
    body = lines[next(i for i, l in enumerate(lines) if l.startswith(r"\begin{document}")):]
    detail_start = next(i for i, l in enumerate(body) if l.startswith(r"\begin{detailpage}"))

    cv = {"name": [], "title": "", "summary": "", "stats": [], "side": [],
          "exp_title": "", "companies": []}
    section = None
    for line in body[:detail_start]:
        if a := macro(line, "cvname", 2):
            cv["name"] = [tex(a[0]), tex(a[1])]
        elif a := macro(line, "cvtitle", 1):
            cv["title"] = tex(a[0])
        elif a := macro(line, "cvsummary", 1):
            cv["summary"] = tex(a[0])
        elif r"\stat" in line:
            for m in re.finditer(r"\\stat", line):
                (opt, val, lab), _ = read_args(line, m.end(), 2)
                # « * a\\ * b des\\ suite » : une puce par « * », les autres \\ sont des retours à la ligne
                note = [tex(re.sub(r"\\\\\s*", " ", x)).lstrip("* ")
                        for x in re.split(r"\\\\\s*(?=\*)", opt)] if opt else []
                cv["stats"].append({"value": tex(val), "label": tex(lab),
                                    "note": " · ".join(n for n in note if n)})
        elif (a := macro(line, "mainsection", 1)) and not cv["exp_title"]:
            cv["exp_title"] = tex(a[0])
        elif a := macro(line, "sidesection", 1):
            section = {"title": tex(a[0]), "items": []}
            cv["side"].append(section)
        elif re.match(r"\s*\}\{", line):  # \sidebarpage : fin de la barre latérale
            section = None
        elif section is None or not line.strip():
            continue
        elif a := macro(line, "contact", 2):
            section["items"].append(("contact", tex(a[0]), tex(a[1])))
        elif a := macro(line, "skillgroup", 2):
            section["items"].append(("skills", tex(a[0]), tex(a[1])))
        elif a := macro(line, "formation", 3):
            section["items"].append(("formation", *map(tex, a)))
        elif langs := re.findall(r"\\textbf\{([^}]*)\}\s*\{\\color\{sidetext\}\\lightfont\s*—\s*(.*?)\}\\par", line):
            section["items"] += [("lang", tex(n), tex(l)) for n, l in langs]
        elif text := tex(line):
            section["items"].append(("text", text))

    company = container = None
    stack: list[list] = []
    for line in body[detail_start:]:
        if a := macro(line, "company", 3):
            company = {"name": tex(a[0]), "role": tex(a[1]), "dates": tex(a[2]),
                       "intro": "", "content": [], "tech": [], "projects": []}
            cv["companies"].append(company)
            container = company
        elif a := macro(line, "intro", 1):
            company["intro"] = tex(a[0])
        elif a := macro(line, "project", 2):
            container = {"title": tex(a[0]), "sub": tex(a[1]), "tagline": "",
                         "content": [], "tech": []}
            company["projects"].append(container)
        elif a := macro(line, "tagline", 1):
            container["tagline"] = tex(a[0])
        elif macro(line, "keys", 0) is not None:
            container["content"].append(("head", None))
        elif a := macro(line, "keyhead", 1):
            container["content"].append(("head", tex(a[0])))
        elif re.match(r"\s*\\begin\{(sub)?details\}", line):
            new: list = []
            if stack:
                stack[-1][-1]["children"] = new
            else:
                container["content"].append(("list", new))
            stack.append(new)
        elif re.match(r"\s*\\end\{(sub)?details\}", line):
            stack.pop()
        elif m := re.match(r"\s*\\item\s+(.*)", line):
            stack[-1].append({"text": tex(m.group(1)), "children": []})
        elif a := macro(line, "row", 2):
            container["tech"].append((tex(a[0]), tex(a[1])))
        elif line.lstrip().startswith(r"{\small"):
            container["content"].append(("p", tex(line)))
    return cv


# ------------------------------------------------------------------ Rendu HTML
def render_list(items: list) -> str:
    lis = []
    for it in items:
        sub = render_list(it["children"]) if it["children"] else ""
        lis.append(f"<li>{it['text']}{sub}</li>")
    return "<ul>" + "".join(lis) + "</ul>"


def render_block(b: dict, labels: dict, keys_label: str) -> str:
    out = []
    for kind, val in b["content"]:
        if kind == "head":
            out.append(f'<h4 class="keyhead">{val or keys_label}</h4>')
        elif kind == "p":
            out.append(f"<p>{val}</p>")
        else:
            out.append(render_list(val))
    if b["tech"]:
        rows = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in b["tech"])
        out.append(f'<div class="tech"><p class="tech-title">{labels["tech"]}</p><dl>{rows}</dl></div>')
    return "".join(out)


def render(cv: dict, labels: dict, keys_label: str, has_pdf: bool) -> str:
    side = []
    for sec in cv["side"]:
        parts = []
        for kind, *v in sec["items"]:
            if kind == "contact":
                parts.append(f'<div class="kv"><span class="lbl">{v[0]}</span><span>{v[1]}</span></div>')
            elif kind == "skills":
                parts.append(f'<div class="kv"><span class="lbl">{v[0]}</span><div class="tags">{v[1]}</div></div>')
            elif kind == "formation":
                parts.append(f'<div class="kv"><span class="lbl">{v[0]}</span>'
                             f'<span class="strong">{v[1]}</span><span class="muted">{v[2]}</span></div>')
            elif kind == "lang":
                parts.append(f'<div class="lang"><strong>{v[0]}</strong> <span class="muted">— {v[1]}</span></div>')
            else:
                cls = "tags" if 'class="tag"' in v[0] else "muted"
                parts.append(f'<div class="{cls}">{v[0]}</div>')
        side.append(f'<section><h2>{sec["title"]}</h2>{"".join(parts)}</section>')

    stats = "".join(
        f'<div class="stat"><span class="val">{s["value"]}</span><span class="lab">{s["label"]}</span>'
        + (f'<span class="note">{s["note"]}</span>' if s["note"] else "") + "</div>"
        for s in cv["stats"])

    jobs = []
    for c in cv["companies"]:
        projects = "".join(
            f'<article class="project"><h3>{p["title"]}'
            + (f' <span class="sub">{p["sub"]}</span>' if p["sub"] else "") + "</h3>"
            + (f'<p class="tagline">{p["tagline"]}</p>' if p["tagline"] else "")
            + render_block(p, labels, keys_label) + "</article>"
            for p in c["projects"])
        jobs.append(
            f'<section class="company"><header><h2>{c["name"]}</h2>'
            f'<p class="role"><span>{c["role"]}</span><span class="dates">{c["dates"]}</span></p></header>'
            + (f'<p class="intro">{c["intro"]}</p>' if c["intro"] else "")
            + render_block(c, labels, keys_label) + projects + "</section>")

    pdf = (f'<a class="btn" href="cv.pdf" download>{labels["pdf"]}</a>' if has_pdf else "")
    first, *rest = cv["name"]
    return TEMPLATE.format(
        lang=labels["html_lang"], prefix=labels["prefix"],
        title=html.escape(f'{first} {" ".join(rest).title()}'
                          + (f' — {cv["title"]}' if cv["title"] else "")),
        description=html.escape(labels["description"]),
        first=first, last=" ".join(rest), summary=cv["summary"],
        job_title=f'<p class="job">{cv["title"]}</p>' if cv["title"] else "",
        stats=stats, sidebar="".join(side), exp_title=cv["exp_title"], jobs="".join(jobs),
        switch_href=labels["switch_href"], switch_label=labels["switch_label"], pdf=pdf,
    )


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    shutil.copy(ROOT / "commun" / "logo.png", DOCS / "logo.png")
    (DOCS / ".nojekyll").touch()
    for lang, labels in LANGS.items():
        lines = expand(ROOT / lang / "cv.tex", ROOT / lang)
        keys_label = re.search(r"\\newcommand\{\\keyslabel\}\{(.*)\}", "\n".join(lines)).group(1)
        labels["out"].mkdir(parents=True, exist_ok=True)
        pdf_src, pdf_dst = ROOT / lang / "cv.pdf", labels["out"] / "cv.pdf"
        if pdf_src.exists():
            shutil.copy(pdf_src, pdf_dst)
        page = render(parse(lines), labels, tex(keys_label), pdf_dst.exists())
        (labels["out"] / "index.html").write_text(page, encoding="utf-8")
        print(f"{lang}: {labels['out'] / 'index.html'}")


if __name__ == "__main__":
    main()
