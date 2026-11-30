from __future__ import annotations

import glob
import importlib.util
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "scrape_yc_library", REPO_ROOT / "scripts" / "scrape_yc_library.py"
)
assert _SPEC and _SPEC.loader
scraper = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(scraper)


def test_article_to_markdown_escapes_quotes_and_newlines():
    article = {
        "title": 'How to "Talk" to Users\nPart 1',
        "author": "Gustaf Alströmer",
        "slug": "Iq-how-to-talk-to-users",
        "description": 'YC often says "talk to your users",\nbut doing it is tricky.',
        "youtube_id": "z1iF1c8w5Lg",
        "categories": ['Customers -> "Talking"'],
        "video_duration": 1051,
        "created_at": "2022-12-01T17:18:11.000Z",
        "video_chapters": [
            [0, "Introduction"],
            [424, 'As a curious founder ask "What do I have to lose"?'],
        ],
        "transcript": "Hello founders.",
    }
    md = scraper.article_to_markdown(article, "Startup School")
    assert md.startswith("---\n")
    end = md.find("\n---\n", 4)
    assert end != -1
    parsed = yaml.safe_load(md[4:end])
    assert parsed["title"] == 'How to "Talk" to Users Part 1'
    assert parsed["description"] == 'YC often says "talk to your users", but doing it is tricky.'
    assert parsed["chapters"][1]["title"] == 'As a curious founder ask "What do I have to lose"?'


def test_slugify_preserves_diacritics_and_non_latin_scripts():
    assert scraper.slugify("Gustaf Alströmer — First Customers") == "gustaf-alstromer-first-customers"
    assert scraper.slugify("كيف تكسب أول 100 عميل؟") == "كيف-تكسب-اول-100-عميل"
    assert scraper.slugify("스타트업 첫 고객 확보") == "스타트업-첫-고객-확보"
    assert scraper.slugify("!!!", fallback="Mo-sales") == "mo-sales"


def test_extract_data_page_supports_single_and_double_quotes():
    double_html = '<div id="app" data-page="{&quot;props&quot;:{&quot;ok&quot;:true}}"></div>'
    single_html = "<div id='app' data-page='{\"props\":{\"ok\":true}}'></div>"
    assert scraper._extract_data_page(double_html) == {"props": {"ok": True}}
    assert scraper._extract_data_page(single_html) == {"props": {"ok": True}}


def test_all_committed_markdown_frontmatters_parse_cleanly():
    md_files = sorted(glob.glob(str(REPO_ROOT / "**" / "*.md"), recursive=True))
    checked = 0
    for path in md_files:
        text = Path(path).read_text(encoding="utf-8")
        if text.startswith("---\n"):
            end = text.find("\n---\n", 4)
            if end != -1:
                yaml.safe_load(text[4:end])
                checked += 1
    assert checked >= 60
