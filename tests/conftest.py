import pytest
from playwright.sync_api import sync_playwright

DEFAULT_VIEWPORT_WIDTH = 1280
DEFAULT_VIEWPORT_HEIGHT = 720


@pytest.fixture
def record_steps(record_property):
    """ステップの項目を、テスト結果の項目として載せる関数を返す。

    Args:
        items: (キー, 値) の並び。Given・When・Then の順に、ステップの数だけ並べる。
    """

    def record(items):
        for key, value in items:
            record_property(key, value)

    return record


@pytest.fixture
def open_catalog_page(tmp_path):
    """カタログの HTML をブラウザで開き、そのページを返す関数を返す。"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()

        def open_page(html, height=DEFAULT_VIEWPORT_HEIGHT):
            path = tmp_path / "catalog.html"
            path.write_text(html, encoding="utf-8")
            page = browser.new_page(
                viewport={"width": DEFAULT_VIEWPORT_WIDTH, "height": height}
            )
            page.goto(path.as_uri())
            return page

        yield open_page
        browser.close()
