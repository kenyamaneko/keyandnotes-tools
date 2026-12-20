# keyandnotes-tools

共通に使うスクリプトを置くリポジトリ。

## ドキュメント

| ドキュメント | 内容 |
|---|---|
| [セットアップ](docs/setup.md) | 開発環境の準備と、各リポジトリからの使い方 |

## テストの実行

| コマンド | 内容 |
|---|---|
| `make test-without-infrastructure` | 依存パッケージと Chromium のインストール、CSS の生成をしてから、テストを実行する |
| `python -m pytest` | スクリプトのテストを実行する |
| `ruff check .` | Python のコードを静的に検査する |
