from catalog_browser_support import locate_feature
from catalog_support import (
    build_config,
    build_features,
    generate_catalog_html,
    spec_prints,
    write_csharp_result,
    write_dart_result,
    write_go_result,
    write_kotlin_result,
    write_python_result,
    write_typescript_result,
    write_typescript_skipped_result,
)
from playwright.sync_api import expect

GIVEN = "会員ランクが『ゴールド』のとき"
WHEN = "送料を計算する"
FEATURE_NAME = "[注文]送料計算"


def build_case_name(then):
    return f"{GIVEN}、{WHEN}と、{then}"


def build_properties(then):
    return (("Given", GIVEN), ("When", WHEN), ("Then", then))


class Testシナリオテスト__6_言語のテストの仕様を一つのカタログで確かめる:
    def test_TypeScriptPythonCシャープKotlinGoDart_のテスト結果に_大機能注文の小機能送料計算のケースが_1_つずつあり_どのケースも_Given_は会員ランクがゴールドのとき_When_は送料を計算するで_Then_は_TypeScript_が送料は100円になる_Python_が送料は200円になる_Cシャープ_が送料は300円になる_Kotlin_が送料は400円になる_Go_が送料は500円になる_Dart_が送料は600円になるであるとき_テストケースカタログの生成コマンドを_6_言語のテスト結果と_大機能注文を書いた設定ファイルを指定して実行する_生成したカタログをブラウザで開くと_カタログの大機能注文の小機能送料計算に_Given会員ランクがゴールドのとき_When送料を計算すると_Then送料は100円になる送料は200円になる送料は300円になる送料は400円になる送料は500円になる送料は600円になるが表示される_TypeScript_のテスト結果を_ケースがスキップしたと記録された結果に差し替える_テストケースカタログの生成コマンドを_6_言語のテスト結果と_大機能注文を書いた設定ファイルを指定して実行する_生成したカタログをブラウザで開くと_カタログの大機能注文の小機能送料計算に_Then送料は100円になるスキップ中のため未検証が表示される(
        self, record_steps, tmp_path, open_catalog_page
    ):
        record_steps(
            [
                (
                    "Given",
                    "TypeScript・Python・C#・Kotlin・Go・Dart のテスト結果に、大機能『注文』の小機能『送料計算』のケースが 1 つずつあり、どのケースも Given は「会員ランクが『ゴールド』のとき」、When は「送料を計算する」で、Then は TypeScript が「送料は100円になる」、Python が「送料は200円になる」、C# が「送料は300円になる」、Kotlin が「送料は400円になる」、Go が「送料は500円になる」、Dart が「送料は600円になる」であるとき",
                ),
                (
                    "When",
                    "テストケースカタログの生成コマンドを、6 言語のテスト結果と、大機能『注文』を書いた設定ファイルを指定して実行する",
                ),
                ("When", "生成したカタログをブラウザで開く"),
                (
                    "Then",
                    "カタログの大機能『注文』の小機能『送料計算』に、Given「会員ランクが『ゴールド』のとき」、When「送料を計算する」と、Then「送料は100円になる」「送料は200円になる」「送料は300円になる」「送料は400円になる」「送料は500円になる」「送料は600円になる」が表示される",
                ),
                (
                    "When",
                    "TypeScript のテスト結果を、ケースがスキップしたと記録された結果に差し替える",
                ),
                (
                    "When",
                    "テストケースカタログの生成コマンドを、6 言語のテスト結果と、大機能『注文』を書いた設定ファイルを指定して実行する",
                ),
                ("When", "生成したカタログをブラウザで開く"),
                (
                    "Then",
                    "カタログの大機能『注文』の小機能『送料計算』に、Then「送料は100円になる（スキップ中のため未検証）」が表示される",
                ),
            ]
        )
        typescript_cases = [
            (
                f"{FEATURE_NAME} > {build_case_name('送料は100円になる')}",
                build_properties("送料は100円になる"),
            )
        ]
        results = [
            write_typescript_result(tmp_path, typescript_cases),
            write_python_result(
                tmp_path,
                [
                    (
                        "tests.test_shipping_fee.Test注文__送料計算",
                        build_properties("送料は200円になる"),
                    )
                ],
            ),
            write_csharp_result(
                tmp_path,
                [
                    (
                        build_case_name("送料は300円になる"),
                        (
                            ("大機能・中機能・小機能", FEATURE_NAME),
                            *build_properties("送料は300円になる"),
                        ),
                    )
                ],
            ),
            write_kotlin_result(
                tmp_path,
                [
                    (
                        FEATURE_NAME,
                        build_case_name("送料は400円になる"),
                        build_properties("送料は400円になる"),
                    )
                ],
            ),
            write_go_result(
                tmp_path,
                [
                    (
                        f"TestShippingFee/{FEATURE_NAME}/{build_case_name('送料は500円になる')}",
                        build_properties("送料は500円になる"),
                    )
                ],
                parent_tests=("TestShippingFee", f"TestShippingFee/{FEATURE_NAME}"),
            ),
            write_dart_result(
                tmp_path,
                [
                    (
                        build_case_name("送料は600円になる"),
                        spec_prints(build_properties("送料は600円になる")),
                    )
                ],
                group_names=[FEATURE_NAME],
                hidden_test_names=["loading test/shipping_fee_test.dart"],
            ),
        ]
        config = build_config(results, build_features(["注文"]))
        page = open_catalog_page(generate_catalog_html(tmp_path, config))
        feature = locate_feature(page, "送料計算")
        expect(page.get_by_role("heading", level=2)).to_have_text(["注文"])
        expect(feature.get_by_text(GIVEN).first).to_be_visible()
        expect(feature.get_by_text(WHEN).first).to_be_visible()
        expect(feature.get_by_text("送料は100円になる")).to_be_visible()
        expect(feature.get_by_text("送料は200円になる")).to_be_visible()
        expect(feature.get_by_text("送料は300円になる")).to_be_visible()
        expect(feature.get_by_text("送料は400円になる")).to_be_visible()
        expect(feature.get_by_text("送料は500円になる")).to_be_visible()
        expect(feature.get_by_text("送料は600円になる")).to_be_visible()

        write_typescript_skipped_result(tmp_path, typescript_cases)
        page = open_catalog_page(generate_catalog_html(tmp_path, config))
        expect(page.get_by_role("heading", level=2)).to_have_text(["注文"])
        expect(
            locate_feature(page, "送料計算").get_by_text(
                "送料は100円になる（スキップ中のため未検証）"
            )
        ).to_be_visible()
