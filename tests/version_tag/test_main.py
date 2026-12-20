import subprocess
import sys

from git_support import build_isolated_environment, run_git


def run_version_tag_command(repository, bump_kind):
    """バージョンタグを打つコマンドを、バージョンアップの種類を指定して実行し、標準出力を返す。"""
    completed = subprocess.run(
        [sys.executable, "-m", "version_tag.main", "--bump-kind", bump_kind],
        cwd=repository,
        env=build_isolated_environment(),
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    return completed.stdout


def create_commit(repository):
    """コミットを作り、チェックアウトしているコミットの ID を返す。"""
    run_git(repository, "commit", "--allow-empty", "--message", "テスト用のコミット")
    return run_git(repository, "rev-parse", "HEAD")


def resolve_tagged_commit(repository, tag_name):
    """タグが指すコミットの ID を返す。"""
    return run_git(repository, "rev-parse", f"refs/tags/{tag_name}^{{commit}}")


class Testシナリオテスト__新しいバージョンをリリースする:
    def test_リモートのバージョンタグが_v1ドット4ドット2_だけのとき_バージョンタグを打つコマンドを_バージョンアップの種類_patch_を指定して実行すると_コマンドの出力は_v1ドット4ドット3_になり_リモートの_v1ドット4ドット3_が指すコミットは_チェックアウトしているコミットになる_新しいコミットを作る_バージョンタグを打つコマンドを_バージョンアップの種類_minor_を指定して実行すると_コマンドの出力は_v1ドット5ドット0_になり_リモートの_v1ドット5ドット0_が指すコミットは_チェックアウトしているコミットになる_新しいコミットを作る_バージョンタグを打つコマンドを_バージョンアップの種類_major_を指定して実行すると_コマンドの出力は_v2ドット0ドット0_になり_リモートの_v2ドット0ドット0_が指すコミットは_チェックアウトしているコミットになる(
        self, record_steps, tmp_path
    ):
        record_steps(
            items=[
                (
                    "Given",
                    "リモートのバージョンタグが `v1.4.2` だけのとき",
                ),
                (
                    "When",
                    "バージョンタグを打つコマンドを、バージョンアップの種類 patch を指定して実行する",
                ),
                (
                    "Then",
                    "コマンドの出力は `v1.4.3` になり、リモートの `v1.4.3` が指すコミットは、チェックアウトしているコミットになる",
                ),
                ("When", "新しいコミットを作る"),
                (
                    "When",
                    "バージョンタグを打つコマンドを、バージョンアップの種類 minor を指定して実行する",
                ),
                (
                    "Then",
                    "コマンドの出力は `v1.5.0` になり、リモートの `v1.5.0` が指すコミットは、チェックアウトしているコミットになる",
                ),
                ("When", "新しいコミットを作る"),
                (
                    "When",
                    "バージョンタグを打つコマンドを、バージョンアップの種類 major を指定して実行する",
                ),
                (
                    "Then",
                    "コマンドの出力は `v2.0.0` になり、リモートの `v2.0.0` が指すコミットは、チェックアウトしているコミットになる",
                ),
            ],
        )
        remote = tmp_path / "remote.git"
        repository = tmp_path / "repository"
        run_git(tmp_path, "init", "--bare", "--initial-branch=main", str(remote))
        run_git(tmp_path, "clone", str(remote), str(repository))
        released_commit = create_commit(repository)
        run_git(repository, "push", "origin", "HEAD:refs/heads/main")
        run_git(remote, "tag", "v1.4.2", released_commit)

        patch_commit = create_commit(repository)
        patch_output = run_version_tag_command(repository, "patch")

        assert patch_output == "v1.4.3\n"
        assert resolve_tagged_commit(remote, "v1.4.3") == patch_commit

        minor_commit = create_commit(repository)
        minor_output = run_version_tag_command(repository, "minor")

        assert minor_output == "v1.5.0\n"
        assert resolve_tagged_commit(remote, "v1.5.0") == minor_commit

        major_commit = create_commit(repository)
        major_output = run_version_tag_command(repository, "major")

        assert major_output == "v2.0.0\n"
        assert resolve_tagged_commit(remote, "v2.0.0") == major_commit
