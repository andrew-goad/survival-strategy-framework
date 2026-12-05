"""Apply the portfolio's presentation-only header to a generated Survival reader page.

The transformer retains page-specific Contents identifiers, links and handlers,
all analytical markup outside the replaced header, and original script order.
"""
import html
import posixpath
import re
from pathlib import PurePosixPath


def apply_shell(page, page_path):
    """Return one reader page with the shared static shell and last-loaded stylesheet."""
    if 'class="portfolio-shell"' in page:
        return page
    parent = str(PurePosixPath(page_path).parent)
    rel = lambda name: posixpath.relpath(name, parent)
    home = rel("docs/showcase/index.html")
    methods = rel("docs/showcase/methods.html")
    css = rel("docs/showcase/portfolio-shell.css")
    header = re.search(r"<header\b[^>]*>.*?</header>", page, re.S)
    if not header:
        raise ValueError(f"Expected an existing primary header: {page_path}")
    old = header.group(0)
    found = re.search(r"<details\b[^>]*>.*?</details>", old, re.S)
    contents = found.group(0) if found else ""
    outside_contents = old.replace(contents, "") if contents else old
    extra = []
    for anchor in re.findall(r"<a\b[^>]*>.*?</a>", outside_contents, re.S):
        if re.search(r'class="[^"]*\bportfolio-(?:brand|project)\b', anchor):
            continue
        extra.append(anchor)
    # Action links remain reachable in Contents even when the narrow header hides extras.
    if contents and extra:
        contents = contents.replace("</nav>", "".join(extra) + "</nav>", 1)
    if not contents:
        links = list(extra)
        if page_path == "docs/showcase/methods.html":
            links.extend(f'<a href="#{anchor}">{label}</a>' for anchor, label in [
                ("study-contract", "Define the study"), ("validation", "Inspect the validation"),
                ("row-evidence", "Trace the held-out rows"), ("reproduce", "Run the example"),
                ("merchant-study", "Merchant forecast evidence"), ("limits", "Assumptions and next steps")])
        contents = '<details class="portfolio-contents" id="portfolio-extra-menu"><summary>Contents</summary><nav aria-label="Page contents">' + "".join(links) + '</nav></details>'
    current = "Overview" if page_path == "docs/showcase/index.html" else "Methods & parameters" if page_path == "docs/showcase/methods.html" else None
    tabs = [
        ("Overview", home, None),
        ("Evidence explorer", home + "#model-judgment", "Evidence"),
        ("Methods & parameters", methods + "#study-contract", "Methods"),
        ("Run your own", methods + "#reproduce", None),
        ("Assumptions & next steps", methods + "#limits", "Assumptions"),
    ]
    links = []
    for label, target, short in tabs:
        attributes = (' aria-current="page"' if label == current else "") + (f' aria-label="{html.escape(label, quote=True)}"' if short else "")
        content = f'<span class="portfolio-tab-full">{html.escape(label)}</span><span class="portfolio-tab-short" aria-hidden="true">{short}</span>' if short else html.escape(label)
        links.append(f'<a href="{html.escape(target, quote=True)}"{attributes}>{content}</a>')
    extras = '<div class="portfolio-shell-extra">' + " · ".join(extra) + '</div>' if extra else ""
    replacement = f'''<header class="portfolio-shell"><div class="portfolio-shell-inner"><div class="portfolio-shell-row"><a class="portfolio-home" href="https://andrew-goad.github.io/">Andrew R. Goad</a><a class="portfolio-title" href="{home}">Survival Strategy Framework</a>{contents}{extras}</div><nav class="portfolio-tabs" aria-label="Project">{"".join(links)}</nav></div></header>'''
    page = page[:header.start()] + replacement + page[header.end():]
    def body(match):
        tag = match.group(0)
        if 'class="' in tag:
            return re.sub(r'class="([^"]*)"', lambda m: 'class="' + m.group(1) + ' portfolio-experience"', tag, count=1)
        return tag[:-1] + ' class="portfolio-experience">'
    page, count = re.subn(r"<body\b[^>]*>", body, page, count=1)
    if count != 1:
        raise ValueError(f"Expected one body: {page_path}")
    return page.replace("</head>", f'<link rel="stylesheet" href="{css}"></head>', 1)
