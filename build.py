#!/usr/bin/env python3
"""Собирает страницы с заданиями из банка приложения «Аналогии».

Текст заданий, вариантов и разборов берётся из банка дословно: ничего не
переписывается и не сочиняется. Банк лежит в приватном репозитории
приложения, поэтому сгенерированный HTML коммитится в этот репозиторий.

    python3 build.py ../analogii/content
"""
import html
import json
import sys
from pathlib import Path

BASE = "https://kirillmasarskiy12-max.github.io/analogii-site"
APP = "https://apps.apple.com/app/id6815379846"
HERE = Path(__file__).parent

# сколько заданий каждого типа выкладываем; сложные вперёд
LIMITS = {"analogy": 40, "completion": 30, "passages": 3}


def pick(items, limit):
    """Самые сложные задания, порядок устойчивый между сборками."""
    return sorted(items, key=lambda q: (-q["difficulty"], q["id"]))[:limit]


def task_html(q):
    opts = "\n".join(f"        <li>{html.escape(o)}</li>" for o in q["options"])
    right = html.escape(q["options"][q["answer"]])
    return f"""      <article class="task" id="{q['id']}">
      <p class="stem">{html.escape(q['stem'])}</p>
      <ol class="options">
{opts}
      </ol>
      <details>
        <summary>Ответ и разбор</summary>
        <p class="right">Верно: {right}</p>
        <p>{html.escape(q['explanation'])}</p>
      </details>
    </article>"""


def quiz_jsonld(name, questions):
    parts = []
    for q in questions:
        parts.append({
            "@type": "Question",
            "eduQuestionType": "Multiple choice",
            "text": q["stem"],
            "suggestedAnswer": [
                {"@type": "Answer", "text": o, "position": i}
                for i, o in enumerate(q["options"]) if i != q["answer"]
            ],
            "acceptedAnswer": {
                "@type": "Answer",
                "text": q["options"][q["answer"]],
                "position": q["answer"],
                "answerExplanation": {"@type": "Comment", "text": q["explanation"]},
            },
        })
    data = {
        "@context": "https://schema.org",
        "@type": "Quiz",
        "name": name,
        "inLanguage": "ru",
        "about": {"@type": "Thing", "name": "Словесная часть психометрического экзамена"},
        "hasPart": parts,
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def page(slug, title, description, body, jsonld=None):
    schema = f'\n    <script type="application/ld+json">\n{jsonld}\n    </script>' if jsonld else ""
    url = f"{BASE}/{slug}"
    return f"""<!doctype html>
<html lang="ru">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(description)}" />
    <link rel="canonical" href="{url}" />
    <meta property="og:type" content="article" />
    <meta property="og:locale" content="ru_RU" />
    <meta property="og:site_name" content="Аналогии" />
    <meta property="og:title" content="{html.escape(title)}" />
    <meta property="og:description" content="{html.escape(description)}" />
    <meta property="og:url" content="{url}" />
    <meta property="og:image" content="{BASE}/icon.png" />
    <link rel="icon" href="icon.png" />
    <link rel="stylesheet" href="style.css" />{schema}
  </head>
  <body>
    <main>
      <p class="crumb"><a href="./">Словесная часть психометрии</a></p>
{body}
      <p class="app">Ещё {{count}} таких заданий с разбором — в приложении
        <a href="{APP}">«Аналогии: психометрия»</a> для iPhone.</p>
    </main>
  </body>
</html>
"""


def render_tasks(slug, title, description, lead, questions, total):
    body = f"      <h1>{html.escape(title)}</h1>\n      {lead}\n" + "\n".join(
        task_html(q) for q in questions
    )
    out = page(slug, title, description, body, quiz_jsonld(title, questions))
    return out.replace("{count}", str(total))


def voprosy(n):
    """«вопрос», «вопроса» или «вопросов» под число."""
    if n % 10 == 1 and n % 100 != 11:
        return "вопрос"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "вопроса"
    return "вопросов"


def render_passage(slug, px, questions, total):
    title = f"Вопросы по прочитанному тексту: «{px['title']}»"
    description = (
        f"Отрывок «{px['title']}» и {len(questions)} {voprosy(len(questions))} к нему с ответами и "
        "разбором — задание словесной части психометрического экзамена на русском."
    )
    paras = "\n".join(
        f"      <p>{html.escape(p)}</p>" for p in px["body"].split("\n\n") if p.strip()
    )
    body = (
        f"      <h1>{html.escape(title)}</h1>\n"
        '      <p class="lead">Прочитайте отрывок и ответьте на вопросы. Разбор каждого'
        " вопроса открывается под ним.</p>\n"
        f'      <section class="passage">\n{paras}\n      </section>\n'
        + "\n".join(task_html(q) for q in questions)
    )
    out = page(slug, title, description, body, quiz_jsonld(title, questions))
    return out.replace("{count}", str(total))


def main(bank):
    bank = Path(bank)
    load = lambda n: json.load(open(bank / f"{n}.json", encoding="utf-8"))
    analogy, completion = load("analogy"), load("completion")
    passage, passages = load("passage"), load("passages")
    written = []

    written.append(("analogii.html", render_tasks(
        "analogii.html",
        "Аналогии: примеры заданий психометрии с ответами и разбором",
        f"{LIMITS['analogy']} заданий на аналогии из словесной части психометрического "
        "экзамена: четыре варианта, верный ответ и разбор, почему остальные не подходят.",
        '<p class="lead">В задании на аналогию дана пара слов. Нужно найти среди четырёх'
        " пар ту, где слова связаны так же и в том же порядке. Ответ и разбор открываются"
        " под каждым заданием — сначала решите сами.</p>",
        pick(analogy, LIMITS["analogy"]), len(analogy))))

    written.append(("vyvody.html", render_tasks(
        "vyvody.html",
        "Понимание и логические выводы: примеры заданий психометрии с разбором",
        f"{LIMITS['completion']} заданий на понимание и логические выводы из словесной "
        "части психометрического экзамена с верным ответом и разбором каждого варианта.",
        '<p class="lead">В этом типе задания дан короткий текст, и нужно выбрать'
        " утверждение, которое из него следует — или слово, которое верно заполняет"
        " пропуск. Разбор открывается под заданием.</p>",
        pick(completion, LIMITS["completion"]), len(completion))))

    by_passage = {}
    for q in passage:
        by_passage.setdefault(q["passageId"], []).append(q)
    have = [p for p in passages if p["id"] in by_passage]
    # ровно по списку, а не первые подряд: соседние отрывки бывают на одну тему
    step = max(1, len(have) // LIMITS["passages"])
    chosen = have[::step][: LIMITS["passages"]]
    texts = []
    for px in chosen:
        qs = sorted(by_passage[px["id"]], key=lambda q: q["id"])
        slug = f"tekst-{px['id']}.html"
        written.append((slug, render_passage(slug, px, qs, len(passage))))
        texts.append((slug, px["title"]))

    index = (HERE / "index.html").read_text(encoding="utf-8")
    links = "\n".join(
        f'        <li><a href="{s}">Вопросы к тексту «{html.escape(t)}»</a></li>'
        for s, t in texts
    )
    marker = "<!-- тексты: собирается build.py -->"
    assert marker in index, "в index.html нет метки для списка текстов"
    start = index.index(marker)
    end = index.index("</ul>", start)
    index = index[:start] + marker + "\n" + links + "\n      " + index[end:]
    written.append(("index.html", index))

    urls = ["", "analogii.html", "vyvody.html"] + [s for s, _ in texts] + ["privacy.html"]
    written.append(("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(f"  <url><loc>{BASE}/{u}</loc></url>" for u in urls)
        + "\n</urlset>\n"))

    for name, text in written:
        (HERE / name).write_text(text, encoding="utf-8")
        print(name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
