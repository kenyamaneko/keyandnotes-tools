import re

from catalog_browser_support import (
    locate_catalog_header,
    locate_toc,
    locate_toc_link,
)
from catalog_support import (
    build_config,
    build_features,
    generate_catalog_html,
    write_typescript_result,
)
from playwright.sync_api import expect

SHORT_VIEWPORT_HEIGHT = 300


def build_testcase(feature_name, when, then):
    return (f"{feature_name} > {when}と、{then}", (("When", when), ("Then", then)))


class Testシナリオテスト__大機能を選んで仕様を読む:
    def test_設定ファイルに大機能が会員注文の順に書かれていて_テスト結果に_大機能シナリオテストの小機能商品を購入するThen注文履歴に購入した商品が表示される_大機能注文の小機能送料計算Then送料は500円になる_大機能会員の小機能会員ランク判定Then会員ランクは上位になる_のケースがこの順に並んでいるとき_テストケースカタログの生成コマンドを_そのテスト結果と設定ファイルを指定して実行する_生成したカタログをブラウザで開くと_カタログの目次に_大機能が会員注文シナリオテストの順で並ぶ_カタログのすべて閉じるボタンを押すと_カタログに_小機能の名前会員ランク判定送料計算商品を購入するは表示され_Then会員ランクは上位になる送料は500円になる注文履歴に購入した商品が表示されるは表示されない_カタログのすべて開くボタンを押すと_カタログに_Then会員ランクは上位になる送料は500円になる注文履歴に購入した商品が表示されるが表示される_大機能シナリオテストの表ヘッダーが画面の外にあるとき_カタログの目次で_大機能シナリオテストのリンクを押すと_カタログの大機能シナリオテストの表ヘッダーが_画面に表示される(
        self, record_steps, tmp_path, open_catalog_page
    ):
        record_steps(
            [
                (
                    "Given",
                    "設定ファイルに大機能が『会員』『注文』の順に書かれていて、テスト結果に、大機能『シナリオテスト』の小機能『商品を購入する』(Then「注文履歴に購入した商品が表示される」)、大機能『注文』の小機能『送料計算』(Then「送料は500円になる」)、大機能『会員』の小機能『会員ランク判定』(Then「会員ランクは上位になる」) のケースがこの順に並んでいるとき",
                ),
                (
                    "When",
                    "テストケースカタログの生成コマンドを、そのテスト結果と設定ファイルを指定して実行する",
                ),
                ("When", "生成したカタログをブラウザで開く"),
                (
                    "Then",
                    "カタログの目次に、大機能が『会員』『注文』『シナリオテスト』の順で並ぶ",
                ),
                ("When", "カタログの「すべて閉じる」ボタンを押す"),
                (
                    "Then",
                    "カタログに、小機能の名前『会員ランク判定』『送料計算』『商品を購入する』は表示され、Then「会員ランクは上位になる」「送料は500円になる」「注文履歴に購入した商品が表示される」は表示されない",
                ),
                ("When", "カタログの「すべて開く」ボタンを押す"),
                (
                    "Then",
                    "カタログに、Then「会員ランクは上位になる」「送料は500円になる」「注文履歴に購入した商品が表示される」が表示される",
                ),
                ("Given", "大機能『シナリオテスト』の表ヘッダーが画面の外にあるとき"),
                (
                    "When",
                    "カタログの目次で、大機能『シナリオテスト』のリンクを押す",
                ),
                (
                    "Then",
                    "カタログの大機能『シナリオテスト』の表ヘッダーが、画面に表示される",
                ),
            ]
        )
        result = write_typescript_result(
            tmp_path,
            [
                build_testcase(
                    "[シナリオテスト]商品を購入する",
                    "注文を確定する",
                    "注文履歴に購入した商品が表示される",
                ),
                build_testcase(
                    "[注文]送料計算",
                    "注文金額3000円で送料を計算する",
                    "送料は500円になる",
                ),
                build_testcase(
                    "[会員]会員ランク判定",
                    "累計ポイント10000ポイントで会員ランクを判定する",
                    "会員ランクは上位になる",
                ),
            ],
        )
        config = build_config([result], build_features(["会員", "注文"]))
        page = open_catalog_page(
            generate_catalog_html(tmp_path, config), height=SHORT_VIEWPORT_HEIGHT
        )
        expect(locate_toc(page)).to_be_visible()
        expect(locate_toc(page).get_by_role("link")).to_have_text(
            [
                re.compile("^会員"),
                re.compile("^注文"),
                re.compile("^シナリオテスト"),
            ]
        )

        thens = [
            page.get_by_text("会員ランクは上位になる"),
            page.get_by_text("送料は500円になる"),
            page.get_by_text("注文履歴に購入した商品が表示される"),
        ]
        locate_catalog_header(page).get_by_role("button", name="すべて閉じる").click()
        expect(page.get_by_text("会員ランク判定", exact=True)).to_be_visible()
        expect(page.get_by_text("送料計算", exact=True)).to_be_visible()
        expect(page.get_by_text("商品を購入する", exact=True)).to_be_visible()
        for then in thens:
            expect(then).to_be_hidden()

        locate_catalog_header(page).get_by_role("button", name="すべて開く").click()
        for then in thens:
            expect(then).to_be_visible()

        scenario_header = page.get_by_role(
            "heading", level=2, name="シナリオテスト", exact=True
        )
        expect(scenario_header).not_to_be_in_viewport()
        locate_toc_link(page, "シナリオテスト").click()
        expect(scenario_header).to_be_in_viewport()
