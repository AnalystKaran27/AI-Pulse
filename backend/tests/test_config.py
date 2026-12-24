from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent.parent / "config"


def test_watchlists():
    lists = yaml.safe_load((CONFIG / "watchlists.yaml").read_text(encoding="utf-8"))
    assert [len(lists[t]) for t in ("top", "rising", "bench")] == [10, 5, 5]
    companies = lists["top"] + lists["rising"] + lists["bench"]
    assert len({c["id"] for c in companies}) == 20
    for c in companies:
        lat, lon = c["headquarters"]
        assert -90 <= lat <= 90 and -180 <= lon <= 180
