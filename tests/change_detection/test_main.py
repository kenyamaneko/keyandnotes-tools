import os
import subprocess
import sys
from pathlib import Path

TOOLS_ROOT = Path(__file__).resolve().parents[2]


def build_isolated_environment():
    """実行するマシンの Git の設定とフックが効かない環境変数を返す。"""
    environment = dict(os.environ)
    environment.pop("GIT_DIR", None)
    environment.pop("GIT_WORK_TREE", None)
    environment.pop("GIT_INDEX_FILE", None)
    environment.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="テスト利用者",
        GIT_AUTHOR_EMAIL="test@example.com",
        GIT_COMMITTER_NAME="テスト利用者",
        GIT_COMMITTER_EMAIL="test@example.com",
        PYTHONPATH=str(TOOLS_ROOT),
    )
    return environment


def run_git(repository, *arguments):
    """一時的なリポジトリで Git のコマンドを実行し、標準出力を返す。"""
    completed = subprocess.run(
        ["git", *arguments],
        cwd=repository,
        env=build_isolated_environment(),
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def commit_files(repository, contents_by_path):
    """ファイルを書き込んでコミットする。"""
    for path, content in contents_by_path.items():
        file = repository / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
        run_git(repository, "add", path)
    run_git(repository, "commit", "--message", "テスト用のコミット")


def detect_code_change(repository, base_commit, output_file):
    """変更判定のコマンドを実行し、出力ファイルの行を並べ替えて返す。"""
    subprocess.run(
        [
            sys.executable,
            "-m",
            "change_detection",
            "--pull-request-base",
            base_commit,
            "--head",
            "HEAD",
            "--output-file",
            str(output_file),
            "--scope",
            "backend=backend/*",
            "--scope",
            "frontend=frontend/*",
        ],
        cwd=repository,
        env=build_isolated_environment(),
        check=True,
    )
    return sorted(output_file.read_text(encoding="utf-8").splitlines())


def record_case_properties(record_property, *, kind, items):
    """ケースの種別と項目を、テスト結果の項目として載せる。

    Args:
        items: (キー, 値) の並び。Given・When・Then の順に、ステップの数だけ並べる。
    """
    record_property("種別", kind)
    for key, value in items:
        record_property(key, value)


class Testシナリオ__必要なテストとビルドだけを_CI_で実行する__通常の動線__ドキュメントの変更の判定からコードの変更の判定まで:
    def test_リポジトリにREADMEドットmdとbackendスラッシュshipping_feeドットpyがコミットされているとき_READMEドットmdの送料の説明を変更してコミットする_取り込み先のコミットに最初のコミット_変更後のコミットに先頭のコミット_範囲にbackendイコールbackendスラッシュアスタリスクとfrontendイコールfrontendスラッシュアスタリスクを指定して_変更判定のコマンドを実行すると_出力ファイルにchangedイコールfalsebackendイコールfalsefrontendイコールfalseが書かれる_backendスラッシュshipping_feeドットpyのコメントだけを変更してコミットする_取り込み先のコミットに最初のコミット_変更後のコミットに先頭のコミット_範囲にbackendイコールbackendスラッシュアスタリスクとfrontendイコールfrontendスラッシュアスタリスクを指定して_変更判定のコマンドを実行すると_出力ファイルにchangedイコールtruebackendイコールtruefrontendイコールfalseが書かれる(
        self, record_property, tmp_path
    ):
        record_case_properties(
            record_property,
            kind="シナリオテスト",
            items=[
                ("Given", "リポジトリに『README.md』と『backend/shipping_fee.py』がコミットされているとき"),
                ("When", "『README.md』の送料の説明を変更してコミットする"),
                ("When", "取り込み先のコミットに最初のコミット、変更後のコミットに先頭のコミット、範囲に『backend=backend/*』と『frontend=frontend/*』を指定して、変更判定のコマンドを実行する"),
                ("Then", "出力ファイルに『changed=false』『backend=false』『frontend=false』が書かれる"),
                ("When", "『backend/shipping_fee.py』のコメントだけを変更してコミットする"),
                ("When", "取り込み先のコミットに最初のコミット、変更後のコミットに先頭のコミット、範囲に『backend=backend/*』と『frontend=frontend/*』を指定して、変更判定のコマンドを実行する"),
                ("Then", "出力ファイルに『changed=true』『backend=true』『frontend=false』が書かれる"),
            ],
        )
        repository = tmp_path / "repository"
        repository.mkdir()
        run_git(repository, "init")
        commit_files(
            repository,
            {
                "README.md": "送料は 500 円です。\n",
                "backend/shipping_fee.py": "# 送料を返す\nSHIPPING_FEE = 500\n",
            },
        )
        first_commit = run_git(repository, "rev-parse", "HEAD")

        commit_files(repository, {"README.md": "送料は全国一律 500 円です。\n"})
        document_change_lines = detect_code_change(
            repository, first_commit, tmp_path / "document_change_output.txt"
        )

        assert document_change_lines == [
            "backend=false",
            "changed=false",
            "frontend=false",
        ]

        commit_files(
            repository,
            {"backend/shipping_fee.py": "# 注文の送料を返す\nSHIPPING_FEE = 500\n"},
        )
        comment_change_lines = detect_code_change(
            repository, first_commit, tmp_path / "comment_change_output.txt"
        )

        assert comment_change_lines == [
            "backend=true",
            "changed=true",
            "frontend=false",
        ]
