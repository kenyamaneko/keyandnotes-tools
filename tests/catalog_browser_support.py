import re


def locate_toc(page):
    """目次を返す。"""
    return page.get_by_role("navigation", name="大機能の目次")


def locate_toc_link(page, major):
    """目次にある、大機能の表ヘッダーへ移動するリンクを返す。"""
    return locate_toc(page).get_by_role("link", name=re.compile(f"^{re.escape(major)}"))


def locate_catalog_header(page):
    """画面の上端に固定されたカタログヘッダーを返す。"""
    return page.get_by_role("region", name="カタログヘッダー")


def locate_feature(page, feature):
    """小機能の名前と、その小機能のケースの表が並ぶ範囲を返す。"""
    return page.get_by_role("group").filter(has=page.get_by_text(feature, exact=True))
