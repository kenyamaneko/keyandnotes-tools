"""テスト結果から、テストケースカタログ (HTML) を生成する。

設定ファイル (JSON) に書いた言語ごとのテスト結果を読み、機能名と項目 (Given・When・Then) を
取り出して、小機能ごとの表にして標準出力へ書き出す。
項目が足りないケースと、機能の一覧にない大機能・中機能は、原因を示すメッセージでエラーにする。
"""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from html import escape
from pathlib import Path

FIXED_MAJORS = (
    "シナリオテスト",
    "リカバリーテスト",
    "クリティカルテスト",
    "スモークテスト",
)
LANGUAGES = ("TypeScript", "Python", "C#", "Kotlin", "Go", "Dart")

KEY_GIVEN = "Given"
KEY_WHEN = "When"
KEY_THEN = "Then"
STEP_KEYS = (KEY_GIVEN, KEY_WHEN, KEY_THEN)
SKIPPED_THEN_NOTE = "（スキップ中のため未検証）"
JUNIT_SKIPPED_TAG = "skipped"
GO_SKIP_ACTION = "skip"

FEATURE_NAME_PATTERN = re.compile(r"\[([^:\]]+)(?::([^:\]]+))?\](.+)")
FEATURE_NAME_FORM = "[大機能(:中機能)]小機能"
MAJOR_FEATURES = "大機能"
MINOR_FEATURES = "中機能"

# Vitest は " > "、Playwright は " › " でテスト名をつなぐため、どちらでも分ける
TYPESCRIPT_SEPARATOR_PATTERN = re.compile(r" > | › ")

PYTHON_CLASS_PREFIX = "Test"
PYTHON_CLASS_PART_SEPARATOR = "__"
PYTHON_CLASS_FORM = "大機能・(中機能・)小機能"

CSHARP_FEATURE_NAME_TRAIT = "大機能・中機能・小機能"
CSHARP_STEP_KEY_PATTERN = re.compile(r"(Given|When|Then)(\d*)")
CSHARP_STEP_KEY_ORDER = {KEY_GIVEN: 0, KEY_WHEN: 1, KEY_THEN: 2}
UNNUMBERED_STEP = 0

GO_NAME_SEPARATOR = "/"
GO_NAME_LEVEL_COUNT = 3

DART_SPEC_PREFIX = "@spec"
DART_SPEC_PATTERN = re.compile(r"@spec ([^=]+)=(.*)", re.DOTALL)
DART_SPEC_FORM = "@spec キー=値"

# テストの無い仕様はカタログに現れないため、「載っていない = 仕様がない」という誤読を防ぐ
DISCLAIMER = (
    "本カタログはテストコードが担保する振る舞いの一覧であり、仕様の全量ではない。"
)

REQUIRED_CONFIG_KEYS = ("title", "css", "results", "features")
TEMPLATE_PATH = Path(__file__).with_name("test_case_catalog_template.html")
TEMPLATE_PLACEHOLDER_PATTERN = re.compile(r"__(TITLE|CSS|DATA)__")


class CatalogError(ValueError):
    """カタログにできない入力があることを表す。"""


@dataclass(frozen=True)
class RawTest:
    """テスト結果から取り出した、ケース 1 件分の機能名の元と項目の並び。

    Args:
        where: エラーに添える、テストの所在。
        source: 言語ごとに機能名が載っている場所の値。
        properties: 結果に載った順の (キー, 値)。
        is_skipped: スキップしたと記録されたテストか。
    """

    where: str
    source: str
    properties: list[tuple[str, str]]
    is_skipped: bool


@dataclass(frozen=True)
class LanguageReader:
    """言語ごとのテスト結果の読み取り方。

    Args:
        list_tests: テスト結果のファイルから、ケース 1 件ごとの RawTest を取り出す。
        read_case: RawTest の source と項目の並びを、機能の一覧に照らしてケースにする。
    """

    list_tests: Callable[[Path], list[RawTest]]
    read_case: Callable[[str, Sequence[tuple[str, str]], dict], dict]


@dataclass(frozen=True)
class TestResult:
    """設定ファイルの results の要素。"""

    language: str
    path: Path


@dataclass(frozen=True)
class CatalogConfig:
    """カタログ生成の設定。

    Args:
        title: カタログのページタイトル。
        css: ページに埋め込む、Tailwind が生成した CSS のパス。
        results: テスト結果。
        features: 大機能の並びと中機能の並び。カタログはこの順に並ぶ。
        commit: 生成元 commit の SHA。None ならカタログに表示しない。
    """

    title: str
    css: Path
    results: tuple[TestResult, ...]
    features: dict[str, dict[str, list[str]]]
    commit: str | None = None


@contextmanager
def add_location_to_errors(where: str) -> Iterator[None]:
    """ブロックの中で起きた CatalogError に、テストの所在を添えて送出し直す。"""
    try:
        yield
    except CatalogError as error:
        raise CatalogError(f"{where}: {error}") from error


def check_listed(name: str, value: str, allowed: Sequence[str]) -> None:
    """値が選べる値の一覧にあることを確かめる。

    Args:
        name: 項目の名前。
        value: 確かめる値。
        allowed: 選べる値。

    Raises:
        CatalogError: 値が選べる値にないとき。
    """
    if value in allowed:
        return
    choices = "・".join(allowed)
    particle = " " if choices[-1].isascii() else ""
    raise CatalogError(f"{name}「{value}」が{choices}{particle}のいずれでもない")


def read_single_value(properties: Sequence[tuple[str, str]], key: str) -> str | None:
    """項目の並びから、1 つだけ付くキーの値を取り出す。付いていなければ None。"""
    values = [value for item_key, value in properties if item_key == key]
    if len(values) > 1:
        raise CatalogError(f"{key}が重複している")
    return values[0] if values else None


def parse_feature_name(feature_name: str) -> dict:
    """`[大機能(:中機能)]小機能` を分解する。

    Returns:
        major・minor・feature を持つ辞書。中機能が無ければ minor は None。

    Raises:
        CatalogError: 形に合わないとき。
    """
    match = FEATURE_NAME_PATTERN.fullmatch(feature_name)
    if match is None:
        raise CatalogError(f"機能名が {FEATURE_NAME_FORM} の形ではない")
    major, minor, feature = match.groups()
    return {"major": major, "minor": minor, "feature": feature}


def validate_feature(feature: dict, feature_list: dict) -> None:
    """大機能・中機能が、設定ファイルの機能の一覧か固定の大機能にあることを確かめる。

    Args:
        feature: parse_feature_name の戻り値。
        feature_list: 設定ファイルの機能の一覧。

    Raises:
        CatalogError: 一覧にない組のとき、または固定の大機能に中機能が付いているとき。
    """
    major, minor = feature["major"], feature["minor"]
    if major in FIXED_MAJORS:
        if minor is not None:
            raise CatalogError(f"大機能「{major}」には中機能を付けられない")
        return
    if major not in feature_list[MAJOR_FEATURES]:
        raise CatalogError(f"設定ファイルの機能の一覧に、大機能「{major}」がない")
    if minor is not None and minor not in feature_list[MINOR_FEATURES]:
        raise CatalogError(f"設定ファイルの機能の一覧に、中機能「{minor}」がない")


def build_step(group: Sequence[tuple[str, str]]) -> dict:
    """Given (任意)・When (1 つ以上)・Then の並びを、ステップにする。

    Returns:
        given・whens・then を持つ辞書。given は無ければ None。

    Raises:
        CatalogError: Then が無いとき、When が無いとき、または Then が 2 つあるとき。
    """
    givens = [value for key, value in group if key == KEY_GIVEN]
    whens = [value for key, value in group if key == KEY_WHEN]
    thens = [value for key, value in group if key == KEY_THEN]
    if not thens:
        raise CatalogError("Then の無いステップがある")
    if not whens:
        raise CatalogError("When の無い Then がある")
    if len(thens) > 1:
        raise CatalogError("同じステップに Then が 2 つある")
    return {
        "given": givens[0] if givens else None,
        "whens": whens,
        "then": thens[0],
    }


def read_steps(properties: Sequence[tuple[str, str]]) -> list[dict]:
    """載った順の Given・When・Then の並びを、ステップに組み立てる。

    Given か、Then の後に続く When から、新しいステップが始まる。

    Args:
        properties: 載った順の (キー, 値)。Given・When・Then のキーだけを渡す。

    Returns:
        ステップの並び。build_step の戻り値を参照。

    Raises:
        CatalogError: ステップが 1 つも無いとき、または並びが不正なとき。
    """
    groups: list[list[tuple[str, str]]] = []
    for key, value in properties:
        has_then = bool(groups) and any(k == KEY_THEN for k, _ in groups[-1])
        if key == KEY_GIVEN and groups and not has_then:
            raise CatalogError("Then の前に Given が続いている")
        if not groups or key == KEY_GIVEN or (key == KEY_WHEN and has_then):
            groups.append([])
        groups[-1].append((key, value))
    if not groups:
        raise CatalogError("Given・When・Then が無い")
    return [build_step(group) for group in groups]


def read_case(
    feature_name: str, properties: Sequence[tuple[str, str]], feature_list: dict
) -> dict:
    """機能名と項目の並びを、機能の一覧に照らしてケースにする。

    Args:
        feature_name: `[大機能(:中機能)]小機能`。
        properties: 載った順の (キー, 値)。Given・When・Then 以外のキーも含められる。
        feature_list: 設定ファイルの機能の一覧。

    Returns:
        major・minor・feature・steps を持つ辞書。中機能が無ければ minor は None。

    Raises:
        CatalogError: 機能の一覧にない機能のとき、または項目が足りない・不正なとき。
    """
    feature = parse_feature_name(feature_name)
    validate_feature(feature, feature_list)
    steps = read_steps([item for item in properties if item[0] in STEP_KEYS])
    return {**feature, "steps": steps}


def parse_xml(path: Path) -> ET.Element:
    """JUnit XML を読み、ルート要素を返す。"""
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as error:
        raise CatalogError(f"{path}: XML を読めない: {error}") from error


def read_attribute(element: ET.Element, attribute: str, path: Path) -> str:
    """testcase などの属性を取り出す。無ければ CatalogError。"""
    value = element.get(attribute)
    if value is None:
        raise CatalogError(f"{path}: {element.tag} に {attribute} 属性がない")
    return value


def read_junit_properties(testcase: ET.Element, path: Path) -> list[tuple[str, str]]:
    """testcase の property を、載った順の (キー, 値) にする。"""
    return [
        (
            read_attribute(property_element, "name", path),
            read_attribute(property_element, "value", path),
        )
        for property_element in testcase.iter("property")
    ]


def is_junit_skipped(testcase: ET.Element) -> bool:
    """testcase が skipped 要素を持つかを返す。"""
    return testcase.find(JUNIT_SKIPPED_TAG) is not None


def read_typescript_feature_name(test_name: str) -> str:
    """TypeScript の testcase 名から、先頭の describe 名 (機能名) を取り出す。"""
    return TYPESCRIPT_SEPARATOR_PATTERN.split(test_name, maxsplit=1)[0]


def read_typescript_case(
    test_name: str, properties: Sequence[tuple[str, str]], feature_list: dict
) -> dict:
    """TypeScript の testcase 名と項目の並びを、ケースにする。"""
    return read_case(read_typescript_feature_name(test_name), properties, feature_list)


def list_typescript_tests(path: Path) -> list[RawTest]:
    """TypeScript の JUnit XML から、testcase ごとの RawTest を取り出す。"""
    tests = []
    for testcase in parse_xml(path).iter("testcase"):
        name = read_attribute(testcase, "name", path)
        where = f"{path}: テスト「{name}」"
        with add_location_to_errors(where):
            tests.append(
                RawTest(
                    where,
                    name,
                    read_junit_properties(testcase, path),
                    is_junit_skipped(testcase),
                )
            )
    return tests


def read_python_feature_name(class_name: str) -> str:
    """pytest の classname 属性から、最も外側のテストクラスが表す機能名を取り出す。

    Raises:
        CatalogError: Test で始まるクラスが無いとき、または大機能・(中機能・)小機能の形でないとき。
    """
    outer_class = next(
        (
            segment
            for segment in class_name.split(".")
            if segment.startswith(PYTHON_CLASS_PREFIX)
        ),
        None,
    )
    if outer_class is None:
        raise CatalogError(f"クラス名が {PYTHON_CLASS_PREFIX} で始まっていない")
    parts = [
        part.replace("_", " ")
        for part in outer_class.removeprefix(PYTHON_CLASS_PREFIX).split(
            PYTHON_CLASS_PART_SEPARATOR
        )
    ]
    match parts:
        case [major, feature]:
            return f"[{major}]{feature}"
        case [major, minor, feature]:
            return f"[{major}:{minor}]{feature}"
        case _:
            raise CatalogError(f"クラス名が{PYTHON_CLASS_FORM}の形ではない")


def read_python_case(
    class_name: str, properties: Sequence[tuple[str, str]], feature_list: dict
) -> dict:
    """pytest の classname 属性と項目の並びを、ケースにする。"""
    return read_case(read_python_feature_name(class_name), properties, feature_list)


def list_python_tests(path: Path) -> list[RawTest]:
    """pytest の JUnit XML から、testcase ごとの RawTest を取り出す。"""
    tests = []
    for testcase in parse_xml(path).iter("testcase"):
        class_name = read_attribute(testcase, "classname", path)
        where = f"{path}: クラス名「{class_name}」"
        with add_location_to_errors(where):
            tests.append(
                RawTest(
                    where,
                    class_name,
                    read_junit_properties(testcase, path),
                    is_junit_skipped(testcase),
                )
            )
    return tests


def normalize_csharp_properties(
    properties: Sequence[tuple[str, str]],
) -> list[tuple[str, str]]:
    """C# の項目のキーから、ステップの番号を外して番号順に並べる。

    Raises:
        CatalogError: 番号の付いたキーと付かないキーが混ざっているとき。
    """
    others = []
    steps = []
    for key, value in properties:
        match = CSHARP_STEP_KEY_PATTERN.fullmatch(key)
        if match is None:
            others.append((key, value))
            continue
        name, number = match.groups()
        steps.append(
            (
                int(number) if number else UNNUMBERED_STEP,
                CSHARP_STEP_KEY_ORDER[name],
                name,
                value,
                bool(number),
            )
        )
    if len({is_numbered for *_, is_numbered in steps}) > 1:
        raise CatalogError("番号の付いたキーと付かないキーが混ざっている")
    steps.sort(key=lambda step: step[:2])
    return others + [(key, value) for _, _, key, value, _ in steps]


def list_csharp_tests(path: Path) -> list[RawTest]:
    """C# の JUnit XML から、testcase ごとの RawTest を取り出す。

    機能名は Trait「大機能・中機能・小機能」の値で、RawTest の source になる。
    """
    tests = []
    for testcase in parse_xml(path).iter("testcase"):
        name = read_attribute(testcase, "name", path)
        where = f"{path}: テスト「{name}」"
        with add_location_to_errors(where):
            properties = read_junit_properties(testcase, path)
            feature_name = read_single_value(properties, CSHARP_FEATURE_NAME_TRAIT)
            if feature_name is None:
                raise CatalogError(f"Trait「{CSHARP_FEATURE_NAME_TRAIT}」がない")
            others = [
                item for item in properties if item[0] != CSHARP_FEATURE_NAME_TRAIT
            ]
            tests.append(
                RawTest(
                    where,
                    feature_name,
                    normalize_csharp_properties(others),
                    is_junit_skipped(testcase),
                )
            )
    return tests


def list_kotlin_tests(path: Path) -> list[RawTest]:
    """Kotlin の JUnit XML から、testcase ごとの RawTest を取り出す。

    機能名は、testcase を含む testsuite の name 属性 (テストクラスの表示名) で、RawTest の source になる。
    """
    root = parse_xml(path)
    parents = {child: parent for parent in root.iter() for child in parent}
    tests = []
    for testcase in root.iter("testcase"):
        suite = parents.get(testcase)
        if suite is None or suite.tag != "testsuite":
            raise CatalogError(f"{path}: testcase が testsuite に入っていない")
        suite_name = read_attribute(suite, "name", path)
        where = f"{path}: テストクラスの表示名「{suite_name}」"
        with add_location_to_errors(where):
            tests.append(
                RawTest(
                    where,
                    suite_name,
                    read_junit_properties(testcase, path),
                    is_junit_skipped(testcase),
                )
            )
    return tests


def read_json_lines(path: Path) -> list[dict]:
    """1 行に 1 つの JSON を書いたテスト結果を読む。"""
    events = []
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError as error:
            raise CatalogError(f"{path}: {line_number} 行目が JSON ではない") from error
    return events


def read_go_case(
    test_name: str, properties: Sequence[tuple[str, str]], feature_list: dict
) -> dict:
    """Go のテスト名 (テスト関数/機能名/ケース) と項目の並びを、ケースにする。

    Raises:
        CatalogError: テスト名がテスト関数・機能名・ケースの 3 階層でないとき。
    """
    match test_name.split(GO_NAME_SEPARATOR):
        case [_, feature_name, _]:
            return read_case(feature_name, properties, feature_list)
        case _:
            raise CatalogError(
                f"テスト関数・機能名・ケースの {GO_NAME_LEVEL_COUNT} 階層ではない"
            )


def list_go_tests(path: Path) -> list[RawTest]:
    """`go test -json` の出力から、最も下の階層のテストごとの RawTest を取り出す。"""
    names: list[tuple[str, str]] = []
    properties_by_test: dict[tuple[str, str], list[tuple[str, str]]] = {}
    skipped_tests: set[tuple[str, str]] = set()
    for event in read_json_lines(path):
        if "Test" not in event:
            continue
        test = (event.get("Package", ""), event["Test"])
        if event.get("Action") == "run":
            names.append(test)
            properties_by_test.setdefault(test, [])
        elif event.get("Action") == "attr":
            properties_by_test.setdefault(test, []).append(
                (event["Key"], event["Value"])
            )
        elif event.get("Action") == GO_SKIP_ACTION:
            skipped_tests.add(test)
    parents = {
        (package, GO_NAME_SEPARATOR.join(parts[:depth]))
        for package, name in names
        for parts in [name.split(GO_NAME_SEPARATOR)]
        for depth in range(1, len(parts))
    }
    return [
        RawTest(
            f"{path}: テスト「{name}」",
            name,
            properties_by_test[(package, name)],
            (package, name) in skipped_tests,
        )
        for package, name in names
        if (package, name) not in parents
    ]


def parse_dart_spec(message: str) -> tuple[str, str]:
    """Dart のテストが出力した `@spec キー=値` の行を、(キー, 値) にする。"""
    match = DART_SPEC_PATTERN.fullmatch(message)
    if match is None:
        raise CatalogError(f"出力「{message}」が `{DART_SPEC_FORM}` の形ではない")
    return match.group(1), match.group(2)


def list_dart_tests(path: Path) -> list[RawTest]:
    """`dart test -r json` の出力から、テストごとの RawTest を取り出す。

    機能名は、テストを含む最も外側の group の名前で、RawTest の source になる。
    テスト実行ツールがファイルの読み込みごとに出す hidden のテストは、ケースに数えない。
    """
    events = read_json_lines(path)
    group_names = {
        event["group"]["id"]: event["group"]["name"]
        for event in events
        if event.get("type") == "group"
    }
    hidden_ids = {
        event["testID"]
        for event in events
        if event.get("type") == "testDone" and event.get("hidden")
    }
    skipped_ids = {
        event["testID"]
        for event in events
        if event.get("type") == "testDone" and event.get("skipped")
    }
    printed: dict[int, list[str]] = {}
    for event in events:
        if event.get("type") == "print":
            printed.setdefault(event["testID"], []).append(event["message"])
    tests = []
    for event in events:
        if event.get("type") != "testStart" or event["test"]["id"] in hidden_ids:
            continue
        test = event["test"]
        where = f"{path}: テスト「{test['name']}」"
        with add_location_to_errors(where):
            names = [group_names[group_id] for group_id in test["groupIDs"]]
            feature_name = next((name for name in names if name), None)
            if feature_name is None:
                raise CatalogError("機能名のグループに入っていない")
            messages = [
                message
                for message in printed.get(test["id"], [])
                if message.startswith(DART_SPEC_PREFIX)
            ]
            properties = [parse_dart_spec(message) for message in messages]
            tests.append(
                RawTest(where, feature_name, properties, test["id"] in skipped_ids)
            )
    return tests


LANGUAGE_READERS = {
    "TypeScript": LanguageReader(list_typescript_tests, read_typescript_case),
    "Python": LanguageReader(list_python_tests, read_python_case),
    "C#": LanguageReader(list_csharp_tests, read_case),
    "Kotlin": LanguageReader(list_kotlin_tests, read_case),
    "Go": LanguageReader(list_go_tests, read_go_case),
    "Dart": LanguageReader(list_dart_tests, read_case),
}


def read_test_result(entry: object) -> TestResult:
    """設定ファイルの results の要素を読む。

    Raises:
        CatalogError: language か path が無いとき、または言語が一覧にないとき。
    """
    if not isinstance(entry, dict):
        raise CatalogError(
            "「results」の要素は language と path を持つオブジェクトで書く"
        )
    for key in ("language", "path"):
        if key not in entry:
            raise CatalogError(f"「results」の要素に「{key}」がない")
    check_listed("言語", entry["language"], LANGUAGES)
    return TestResult(entry["language"], Path(entry["path"]))


def validate_feature_list(feature_list: object) -> None:
    """設定ファイルの features が、大機能と中機能の並びを持つことを確かめる。

    Raises:
        CatalogError: 並びが無いとき、または固定の大機能が書かれているとき。
    """
    for key in (MAJOR_FEATURES, MINOR_FEATURES):
        if not isinstance(feature_list, dict) or not isinstance(
            feature_list.get(key), list
        ):
            raise CatalogError(f"「features」に、{key}の配列がない")
    for major in FIXED_MAJORS:
        if major in feature_list[MAJOR_FEATURES]:
            raise CatalogError(f"「features」の{MAJOR_FEATURES}に「{major}」は書かない")


def load_config(path: Path) -> CatalogConfig:
    """設定ファイルの JSON を読む。

    Args:
        path: 設定ファイルのパス。

    Raises:
        CatalogError: JSON として読めないとき、必須のキーが無いとき、または値が不正なとき。
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise CatalogError(f"{path}: 設定ファイルが JSON ではない: {error}") from error
    missing = [key for key in REQUIRED_CONFIG_KEYS if key not in raw]
    if missing:
        keys = "・".join(f"「{key}」" for key in missing)
        raise CatalogError(f"設定ファイルに必須のキー{keys}がない ({path})")
    if not isinstance(raw["results"], list):
        raise CatalogError("「results」は配列で書く")
    validate_feature_list(raw["features"])
    return CatalogConfig(
        title=raw["title"],
        css=Path(raw["css"]),
        results=tuple(read_test_result(entry) for entry in raw["results"]),
        features=raw["features"],
        commit=raw.get("commit"),
    )


def mark_step_skipped(step: dict) -> dict:
    """ステップの Then の直後に、スキップ中の表示を続けたステップを返す。"""
    return {**step, "then": step["then"] + SKIPPED_THEN_NOTE}


def mark_case_skipped(case: dict) -> dict:
    """すべてのステップをスキップ中の表示付きにしたケースを返す。"""
    return {**case, "steps": [mark_step_skipped(step) for step in case["steps"]]}


def read_cases(config: CatalogConfig) -> list[dict]:
    """設定ファイルの results に書かれたテスト結果から、ケースを読む。"""
    cases = []
    for result in config.results:
        reader = LANGUAGE_READERS[result.language]
        for test in reader.list_tests(result.path):
            with add_location_to_errors(test.where):
                case = reader.read_case(test.source, test.properties, config.features)
                cases.append(mark_case_skipped(case) if test.is_skipped else case)
    return cases


def sort_cases(cases: Sequence[dict], feature_list: dict) -> list[dict]:
    """大機能・中機能を一覧の順に並べる。同じ組の中は読み込んだ順のまま。

    固定の大機能は、一覧の大機能の後ろに並ぶ。
    中機能を持たないケースは、同じ大機能の中機能を持つケースより後に並ぶ。
    """
    majors = [*feature_list[MAJOR_FEATURES], *FIXED_MAJORS]
    minors = feature_list[MINOR_FEATURES]

    def rank(case: dict) -> tuple[int, int]:
        minor_rank = (
            len(minors) if case["minor"] is None else minors.index(case["minor"])
        )
        return (majors.index(case["major"]), minor_rank)

    return sorted(cases, key=rank)


def build_step_payload(step: dict) -> dict:
    """ステップを画面の描画に渡すデータにする。"""
    return {"G": step["given"] or "", "W": step["whens"], "T": step["then"]}


def build_payload(cases: Sequence[dict], commit: str | None, title: str) -> dict:
    """画面の描画に渡すデータを組み立てる。commit が None なら空文字にする。"""
    return {
        "title": title,
        "disclaimer": DISCLAIMER,
        "commit": commit or "",
        "cases": [
            {
                "d": case["major"],
                "m": case["minor"] or "",
                "s": case["feature"],
                "steps": [build_step_payload(step) for step in case["steps"]],
            }
            for case in cases
        ],
    }


def render_html(cases: Sequence[dict], commit: str | None, css: str, title: str) -> str:
    """テストケースカタログを単一ファイルの HTML ページとして描画する。

    Args:
        cases: 並べ替え済みのケース。
        commit: 生成元 commit の SHA。None ならカタログに表示しない。
        css: ページに埋め込む、Tailwind が生成した CSS。
        title: ページのタイトル。
    """
    payload = json.dumps(
        build_payload(cases, commit, title), ensure_ascii=False, separators=(",", ":")
    )
    # script 要素の中でタグと解釈されるのを避けるため、山括弧と & を文字参照ではなく JSON のエスケープにする
    payload = (
        payload.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    )
    values = {"TITLE": escape(title, quote=False), "CSS": css, "DATA": payload}
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    # 値の中に別のプレースホルダと同じ文字列があっても置き換わらないため、1 回の走査で置き換える
    return TEMPLATE_PLACEHOLDER_PATTERN.sub(lambda m: values[m.group(1)], template)


def main(argv: list[str] | None = None) -> None:
    """コマンドライン引数を解釈し、カタログを標準出力へ書き出す。原因があれば、メッセージを出して終了する。"""
    parser = argparse.ArgumentParser(
        description="テスト結果からテストケースカタログを生成する"
    )
    parser.add_argument(
        "--config",
        required=True,
        type=Path,
        help="タイトル・CSS・テスト結果・大機能と中機能の一覧をまとめた JSON のパス",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        cases = sort_cases(read_cases(config), config.features)
        css = config.css.read_text(encoding="utf-8")
        sys.stdout.write(render_html(cases, config.commit, css, config.title))
    except (CatalogError, OSError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
