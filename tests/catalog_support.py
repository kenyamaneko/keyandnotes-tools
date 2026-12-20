import json
import os
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = REPOSITORY_ROOT / "test_case_catalog" / "test_case_catalog.css"
GENERATION_TIMEOUT_SECONDS = 60
GO_EVENT_TIME = "2026-11-07T00:00:00+09:00"
DART_LOADING_SUITE_PATH = "test/shipping_fee_test.dart"
SKIPPED_OUTCOME_TAGS = ("skipped",)


def build_features(majors):
    """大機能の並びを、機能の一覧にする。"""
    return {"大機能": list(majors), "中機能": []}


def build_result_entry(language, path):
    """設定ファイルの results の要素を作る。"""
    return {"language": language, "path": str(path)}


def build_config(results, features):
    """生成した実物の CSS を指定した、設定ファイルの内容を作る。"""
    return {
        "title": "テストケースカタログ",
        "css": str(CSS_PATH),
        "results": results,
        "features": features,
    }


def spec_prints(properties):
    """項目を、Dart のテストが出力する `@spec キー=値` の行にする。"""
    return [f"@spec {key}={value}" for key, value in properties]


def _build_junit_testcase(classname, name, properties, outcome_tags=()):
    testcase = ElementTree.Element(
        "testcase", {"classname": classname, "name": name, "time": "0.000"}
    )
    for tag in outcome_tags:
        ElementTree.SubElement(testcase, tag)
    properties_element = ElementTree.SubElement(testcase, "properties")
    for key, value in properties:
        ElementTree.SubElement(
            properties_element, "property", {"name": key, "value": value}
        )
    return testcase


def _write_junit_xml(directory, filename, suites):
    root = ElementTree.Element("testsuites")
    for suite_name, testcases in suites:
        suite = ElementTree.SubElement(root, "testsuite", {"name": suite_name})
        suite.extend(testcases)
    path = Path(directory) / filename
    ElementTree.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
    return path


def _write_typescript_result(directory, testcases, outcome_tags):
    built = [
        _build_junit_testcase("example.test.ts", name, properties, outcome_tags)
        for name, properties in testcases
    ]
    path = _write_junit_xml(directory, "typescript.xml", [("example.test.ts", built)])
    return build_result_entry("TypeScript", path)


def write_typescript_result(directory, testcases):
    """TypeScript のテスト結果 (JUnit XML) を書き、設定ファイルの results の要素を返す。

    Args:
        testcases: (テスト名, 項目の並び) の並び。
    """
    return _write_typescript_result(directory, testcases, ())


def write_typescript_skipped_result(directory, testcases):
    """TypeScript のテスト結果を、すべてのケースをスキップしたと記録した結果で書き換える。

    Args:
        testcases: (テスト名, 項目の並び) の並び。
    """
    return _write_typescript_result(directory, testcases, SKIPPED_OUTCOME_TAGS)


def write_python_result(directory, testcases):
    """Python のテスト結果 (pytest の JUnit XML) を書き、設定ファイルの results の要素を返す。

    Args:
        testcases: (classname 属性, 項目の並び) の並び。
    """
    built = [
        _build_junit_testcase(classname, "test_case", properties)
        for classname, properties in testcases
    ]
    path = _write_junit_xml(directory, "python.xml", [("pytest", built)])
    return build_result_entry("Python", path)


def write_csharp_result(directory, testcases):
    """C# のテスト結果 (JUnit XML) を書き、設定ファイルの results の要素を返す。

    Args:
        testcases: (ケースの DisplayName, Trait を含む項目の並び) の並び。
    """
    built = [
        _build_junit_testcase("ExampleTests", name, properties)
        for name, properties in testcases
    ]
    path = _write_junit_xml(directory, "csharp.xml", [("ExampleTests", built)])
    return build_result_entry("C#", path)


def write_kotlin_result(directory, testcases):
    """Kotlin のテスト結果 (Gradle の JUnit XML) を書き、設定ファイルの results の要素を返す。

    Args:
        testcases: (テストクラスの表示名, ケース名, 項目の並び) の並び。
            テストクラスの表示名が testsuite 要素の name 属性になる。
    """
    suites = [
        (
            class_display_name,
            [_build_junit_testcase("ExampleTest", name, properties)],
        )
        for class_display_name, name, properties in testcases
    ]
    path = _write_junit_xml(directory, "kotlin.xml", suites)
    return build_result_entry("Kotlin", path)


def _go_event(action, **fields):
    return {"Time": GO_EVENT_TIME, "Action": action, "Package": "probe", **fields}


def write_go_result(directory, tests, parent_tests=()):
    """Go のテスト結果 (`go test -json`) を書き、設定ファイルの results の要素を返す。

    Args:
        tests: (`/` でつないだテスト名, 項目の並び) の並び。項目はテストごとに続けて出る。
        parent_tests: 項目を持たずに実行される上位のテスト名の並び。
    """
    names = [name for name, _ in tests]
    events = (
        [_go_event("start")]
        + [_go_event("run", Test=name) for name in [*parent_tests, *names]]
        + [
            _go_event("attr", Test=name, Key=key, Value=value)
            for name, properties in tests
            for key, value in properties
        ]
        + [_go_event("pass", Test=name, Elapsed=0) for name in names]
        + [_go_event("pass", Test=name, Elapsed=0) for name in parent_tests]
        + [_go_event("pass", Elapsed=0)]
    )
    path = Path(directory) / "go.jsonl"
    lines = [json.dumps(event, ensure_ascii=False) for event in events]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return build_result_entry("Go", path)


def write_dart_result(directory, tests, group_names=(), hidden_test_names=()):
    """Dart のテスト結果 (`dart test -r json`) を書き、設定ファイルの results の要素を返す。

    Args:
        tests: (ケース名, テストが出力する行の並び) の並び。
        group_names: 外側から順に入れ子にした group の名前。空ならグループに入らない。
        hidden_test_names: テスト実行ツールがファイルの読み込みごとに出す hidden のテストの名前。
    """
    suite = {"id": 0, "platform": "vm", "path": DART_LOADING_SUITE_PATH}
    metadata = {"skip": False, "skipReason": None}
    hidden_ids = list(range(1, len(hidden_test_names) + 1))
    root_group_id = len(hidden_ids) + 1
    group_ids = [root_group_id + index for index in range(len(group_names) + 1)]
    first_test_id = group_ids[-1] + 1
    parent_ids = [None, *group_ids]
    events = [
        {
            "protocolVersion": "0.1.1",
            "runnerVersion": "1.33.0",
            "pid": 1,
            "type": "start",
            "time": 0,
        },
        {"suite": suite, "type": "suite", "time": 0},
    ]
    for test_id, name in zip(hidden_ids, hidden_test_names):
        events.append(
            {
                "test": {
                    "id": test_id,
                    "name": name,
                    "suiteID": 0,
                    "groupIDs": [],
                    "metadata": metadata,
                },
                "type": "testStart",
                "time": 0,
            }
        )
        events.append(
            {
                "testID": test_id,
                "result": "success",
                "skipped": False,
                "hidden": True,
                "type": "testDone",
                "time": 1,
            }
        )
    for group_id, parent_id, name in zip(group_ids, parent_ids, ["", *group_names]):
        events.append(
            {
                "group": {
                    "id": group_id,
                    "suiteID": 0,
                    "parentID": parent_id,
                    "name": name,
                    "metadata": metadata,
                    "testCount": len(tests),
                },
                "type": "group",
                "time": 2,
            }
        )
    for test_id, (case_name, prints) in zip(
        range(first_test_id, first_test_id + len(tests)), tests
    ):
        events.append(
            {
                "test": {
                    "id": test_id,
                    "name": " ".join([*group_names, case_name]),
                    "suiteID": 0,
                    "groupIDs": group_ids,
                    "metadata": metadata,
                },
                "type": "testStart",
                "time": 3,
            }
        )
        events.extend(
            {
                "testID": test_id,
                "messageType": "print",
                "message": message,
                "type": "print",
                "time": 4,
            }
            for message in prints
        )
        events.append(
            {
                "testID": test_id,
                "result": "success",
                "skipped": False,
                "hidden": False,
                "type": "testDone",
                "time": 5,
            }
        )
    events.append({"success": True, "type": "done", "time": 6})
    path = Path(directory) / "dart.jsonl"
    path.write_text(
        "\n".join(json.dumps(event, ensure_ascii=False) for event in events) + "\n",
        encoding="utf-8",
    )
    return build_result_entry("Dart", path)


def generate_catalog_html(directory, config):
    """設定ファイルを書いて生成コマンドを実行し、出力されたカタログの HTML を返す。"""
    config_path = Path(directory) / "config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "test_case_catalog.generate_test_case_catalog",
            "--config",
            str(config_path),
        ],
        check=False,
        cwd=REPOSITORY_ROOT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=GENERATION_TIMEOUT_SECONDS,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout
