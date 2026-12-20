import pytest

from version_tag.domain import NoVersionTagError, select_latest_version


class Testバージョンタグ__最新バージョンの選定:
    def test_バージョンタグが_v1ドット2ドット0とv1ドット10ドット0とv1ドット9ドット0_の_3_件あるとき_タグ名の一覧から最新バージョンを選定すると_最新バージョンは_v1ドット10ドット0_になる(
        self, record_steps
    ):
        record_steps(
            items=[
                (
                    "Given",
                    "バージョンタグが `v1.2.0`・`v1.10.0`・`v1.9.0` の 3 件あるとき",
                ),
                ("When", "タグ名の一覧から最新バージョンを選定する"),
                ("Then", "最新バージョンは `v1.10.0` になる"),
            ],
        )

        latest_version = select_latest_version(["v1.2.0", "v1.10.0", "v1.9.0"])

        assert latest_version == (1, 10, 0)

    def test_タグが_v1ドット4ドット2とv1ドット5ドット0ハイフンrc1とlatest_のとき_タグ名の一覧から最新バージョンを選定すると_最新バージョンは_v1ドット4ドット2_になる(
        self, record_steps
    ):
        record_steps(
            items=[
                ("Given", "タグが `v1.4.2`・`v1.5.0-rc1`・`latest` のとき"),
                ("When", "タグ名の一覧から最新バージョンを選定する"),
                ("Then", "最新バージョンは `v1.4.2` になる"),
            ],
        )

        latest_version = select_latest_version(["v1.4.2", "v1.5.0-rc1", "latest"])

        assert latest_version == (1, 4, 2)

    def test_タグが_latest_だけのとき_タグ名の一覧から最新バージョンを選定すると_バージョンタグが無く_最初のバージョンタグは手で打つ必要があることを示すエラーになる(
        self, record_steps
    ):
        record_steps(
            items=[
                ("Given", "タグが `latest` だけのとき"),
                ("When", "タグ名の一覧から最新バージョンを選定する"),
                (
                    "Then",
                    "バージョンタグが無く、最初のバージョンタグは手で打つ必要があることを示すエラーになる",
                ),
            ],
        )

        with pytest.raises(NoVersionTagError) as raised:
            select_latest_version(["latest"])

        assert (
            str(raised.value)
            == "バージョンタグが無い。最初のバージョンタグは手で打つ必要がある"
        )
