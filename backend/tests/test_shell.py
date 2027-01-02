import re

import pytest

from backend.config import REPO_ROOT

FRONTEND = REPO_ROOT / "frontend"
PAGES = {"heute": "heute/index.html", "profil": "profil/index.html", "checkins": "checkins/index.html", "training": "training/index.html",
         "ernaehrung": "ernaehrung/index.html", "hilfe": "hilfe/index.html",
         "velo": "velo/index.html", "paesse": "passuebersicht/index.html"}
NAV_KEYS = set(re.findall(r'key: "(\w+)"', (FRONTEND / "shared" / "nav.js").read_text(encoding="utf-8")))


@pytest.mark.parametrize("filename", ["shared.css", "nav.js"])
def test_shared_files_are_served(client, filename):
    assert client.get(f"/shared/{filename}").status_code == 200


@pytest.mark.parametrize("key", PAGES)
def test_every_page_registers_itself_in_the_navigation(key):
    html = (FRONTEND / PAGES[key]).read_text(encoding="utf-8")
    assert f'data-nav="{key}"' in html
    assert key in NAV_KEYS
    assert "shared/shared.css" in html and "shared/nav.js" in html


def test_every_navigation_entry_has_a_page():
    assert NAV_KEYS == set(PAGES)


def test_root_serves_today_and_profile_page_is_served(client):
    assert b'data-nav="heute"' in client.get("/").data
    response = client.get("/profil/")
    assert response.status_code == 200 and b'data-nav="profil"' in response.data
    assert client.get("/profil/app.js").status_code == 200


def test_checkins_page_and_script_are_served(client):
    assert client.get("/checkins/").status_code == 200
    assert client.get("/checkins/app.js").status_code == 200
    for filename in ("ui.js", "test-forms.js", "forms.css", "chart.js"):
        assert client.get(f"/shared/{filename}").status_code == 200


def test_brand_is_a_link_to_today_named_cpc():
    nav = (FRONTEND / "shared" / "nav.js").read_text(encoding="utf-8")
    assert 'const brand = document.createElement("a")' in nav
    assert 'brand.textContent = "CPC"' in nav
    assert 'brand.href = new URL("", base).href' in nav


def test_more_menu_holds_passes_profile_help_and_logout():
    nav = (FRONTEND / "shared" / "nav.js").read_text(encoding="utf-8")
    assert set(re.findall(r'key: "(\w+)"[^}]*more: true', nav)) == {"paesse", "profil", "hilfe"}
    assert "more-sheet" in nav and '"logout"' in nav


def test_heading_font_is_served(client):
    response = client.get("/shared/fonts/space-grotesk-latin.woff2")
    assert response.status_code == 200 and response.data[:4] == b"wOF2"


def test_no_old_green_brand_colors_remain():
    files = [p for p in FRONTEND.rglob("*") if p.suffix in {".css", ".js", ".html", ".svg", ".webmanifest"}]
    old = re.compile(r"#(1f6b3a|2e7d32)", re.IGNORECASE)
    assert [p.name for p in files if old.search(p.read_text(encoding="utf-8"))] == []


def test_today_page_uses_the_shared_week_strip(client):
    assert client.get("/shared/week-strip.js").status_code == 200
    assert "shared/week-strip.js" in (FRONTEND / PAGES["heute"]).read_text(encoding="utf-8")


@pytest.mark.parametrize("key", ["heute", "ernaehrung", "training"])
def test_pages_with_rings_use_the_shared_charts(client, key):
    assert client.get("/shared/charts.js").status_code == 200
    assert "shared/charts.js" in (FRONTEND / PAGES[key]).read_text(encoding="utf-8")


@pytest.mark.parametrize("key", ["ernaehrung", "training"])
def test_day_pages_start_with_the_same_head_and_week_strip(key):
    html = (FRONTEND / PAGES[key]).read_text(encoding="utf-8")
    assert "page-head" in html and "shared/week-strip.js" in html


def test_checkin_page_has_the_shared_page_head_and_short_tabs():
    html = (FRONTEND / PAGES["checkins"]).read_text(encoding="utf-8")
    assert "page-head" in html
    assert re.findall(r'data-tab="\w+">([^<]+)<', html) == ["Woche", "FTP", "Kraft"]


def test_profile_page_has_the_shared_page_head_and_collapsed_cards():
    html = (FRONTEND / PAGES["profil"]).read_text(encoding="utf-8")
    assert "page-head" in html
    titles = re.findall(r'<summary><span>([^<]+)<', html)
    assert titles == ["Persönliches", "Ziel", "Training", "Basis-Tageswerte", "Messwerte", "Testwerte",
                      "Tagesberechnung", "Zurücksetzen"]
    assert html.index('id="today"') < html.index('id="intervals"') < html.index('id="reset"')


def test_help_page_has_the_shared_page_head():
    assert "page-head" in (FRONTEND / PAGES["hilfe"]).read_text(encoding="utf-8")


def test_every_help_link_points_to_an_existing_anchor():
    anchors = set(re.findall(r'<a id="([\w-]+)">', (FRONTEND / "hilfe" / "inhalt.md").read_text(encoding="utf-8")))
    sources = [p for p in FRONTEND.rglob("*") if p.suffix in {".js", ".html", ".md"}]
    text = "\n".join(p.read_text(encoding="utf-8") for p in sources)
    linked = set(re.findall(r'hilfe/#([\w-]+)', text)) | set(re.findall(r'infoLink\("([\w-]+)"\)', text))
    linked |= set(re.findall(r'\]\(#([\w-]+)\)', (FRONTEND / "hilfe" / "inhalt.md").read_text(encoding="utf-8")))
    assert linked - anchors == set()


@pytest.mark.parametrize("key", PAGES)
def test_every_page_links_the_one_app_manifest(key):
    prefix = "" if key == "heute" else "../"
    html = (FRONTEND / PAGES[key]).read_text(encoding="utf-8")
    assert f'<link rel="manifest" href="{prefix}manifest.webmanifest">' in html


def test_app_manifest_starts_at_today(client):
    manifest = client.get("/manifest.webmanifest").get_json(force=True)
    assert manifest["start_url"] == "./" and manifest["scope"] == "./"
    assert manifest["name"] == "CPC"


def test_page_styles_use_color_tokens_instead_of_raw_values():
    raw = re.compile(r"#[0-9a-f]{3,8}\b|rgba?\(", re.IGNORECASE)
    styles = [p for p in FRONTEND.rglob("*.css") if p != FRONTEND / "shared" / "shared.css" and "vendor" not in p.parts]
    assert [p.name for p in styles if raw.search(p.read_text(encoding="utf-8"))] == []


@pytest.mark.parametrize("key", ["heute", "training"])
def test_missing_profile_shows_onboarding_instead_of_an_error(key):
    html = (FRONTEND / PAGES[key]).read_text(encoding="utf-8")
    script = (FRONTEND / key / "app.js").read_text(encoding="utf-8")
    assert "shared/onboarding.js" in html
    assert "showProfileOnboarding(" in script and "Profil anlegen unter Profil" not in script
    assert "Profil unter Profil anlegen" not in script


def test_service_worker_is_served_from_the_app_root(client):
    response = client.get("/sw.js")
    assert response.status_code == 200 and "javascript" in response.content_type


def test_navigation_registers_the_service_worker_and_clears_its_cache_on_logout():
    nav = (FRONTEND / "shared" / "nav.js").read_text(encoding="utf-8")
    assert 'navigator.serviceWorker.register(new URL("sw.js", base))' in nav
    assert "caches.delete" in nav


def test_service_worker_never_caches_writes_or_login():
    sw = (FRONTEND / "heute" / "sw.js").read_text(encoding="utf-8")
    assert 'request.method === "GET"' in sw
    assert "(login|logout)" in sw


def test_no_script_is_loaded_from_a_cdn(client):
    sources = [p for p in FRONTEND.rglob("*") if p.suffix in {".js", ".html"} and "vendor" not in p.parts]
    assert [p.name for p in sources if "cdn." in p.read_text(encoding="utf-8")] == []
    assert client.get("/shared/vendor/zxing-browser.min.js").status_code == 200


def test_pass_page_is_served_and_hidden_for_runners(client):
    assert b'data-nav="paesse"' in client.get("/passuebersicht/").data
    for filename in ("app.js", "style.css"):
        assert client.get(f"/passuebersicht/{filename}").status_code == 200
    nav = (FRONTEND / "shared" / "nav.js").read_text(encoding="utf-8")
    assert 'a.nav-item[href$="passuebersicht/"]' in nav


def test_velo_page_is_served_and_hidden_for_runners(client):
    assert client.get("/velo/").status_code == 200
    for filename in ("app.js", "style.css"):
        assert client.get(f"/velo/{filename}").status_code == 200
    nav = (FRONTEND / "shared" / "nav.js").read_text(encoding="utf-8")
    assert 'review.summary.sport === "running"' in nav
