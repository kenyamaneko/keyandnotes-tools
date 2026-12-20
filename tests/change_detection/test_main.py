import subprocess
import sys

from git_support import build_isolated_environment, run_git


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


class Testシナリオテスト__必要なテストとビルドだけを_CI_で実行する:
    def test_リポジトリにREADMEドットmdとbackendスラッシュshipping_feeドットpyがコミットされているとき_READMEドットmdの送料の説明を変更してコミットする_取り込み先のコミットに最初のコミット_変更後のコミットに先頭のコミット_範囲にbackendイコールbackendスラッシュアスタリスクとfrontendイコールfrontendスラッシュアスタリスクを指定して_変更判定のコマンドを実行すると_出力ファイルにchangedイコールfalsebackendイコールfalsefrontendイコールfalseが書かれる_backendスラッシュshipping_feeドットpyのコメントだけを変更してコミットする_取り込み先のコミットに最初のコミット_変更後のコミットに先頭のコミット_範囲にbackendイコールbackendスラッシュアスタリスクとfrontendイコールfrontendスラッシュアスタリスクを指定して_変更判定のコマンドを実行すると_出力ファイルにchangedイコールtruebackendイコールtruefrontendイコールfalseが書かれる(
        self, record_steps, tmp_path
    ):
        record_steps(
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
