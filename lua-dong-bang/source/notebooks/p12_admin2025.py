"""Run in Final Project or set P12_BASE. Build rice indicators for post-merger provinces."""
import os
from pathlib import Path

import pandas as pd


def build_panel(base):
    clean = base / "data" / "clean"
    rice = pd.read_csv(clean / "gso_rice_long.csv").query("unit_type == 'province'")
    crosswalk = pd.read_csv(clean / "crosswalk_2025.csv")
    if crosswalk.province_old.duplicated().any():
        raise ValueError("Ambiguous old province in crosswalk")
    mapping = crosswalk.set_index("province_old").province_new_2025
    if not rice.unit_name.map(mapping).eq(rice.province_new_2025).all():
        raise ValueError("Rice data and crosswalk disagree")
    keys = ["unit_name", "season_code", "year"]
    if rice.duplicated(keys).any():
        raise ValueError("Duplicate source key")
    rows = []
    for (place, season, year), group in rice.groupby(["province_new_2025", "season_code", "year"]):
        expected = set(mapping[mapping == place].index)
        valid = group.dropna(subset=["area_ha", "production_t"])
        missing = expected - set(valid.unit_name)
        area = valid.area_ha.sum() if not missing else None
        tons = valid.production_t.sum() if not missing else None
        partial = place == "Tây Ninh"
        boundary_break = place == "Cần Thơ" and year < 2004
        rows.append(dict(province_new_2025=place, season_code=season, year=year,
                         preliminary=group.is_preliminary.any(), expected_components=len(expected),
                         valid_components=len(valid), missing_components=",".join(sorted(missing)),
                         long_an_only=partial, pre2004_cantho_break=boundary_break,
                         area_ha_scope=area, production_t_scope=tons,
                         yield_t_ha_scope=tons/area if area and area > 0 else None,
                         comparable_whole_province=bool(area and area > 0 and not partial and not boundary_break)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    base = Path(os.environ.get("P12_BASE", "."))
    result = build_panel(base)
    output = base / "data" / "derived"
    output.mkdir(parents=True, exist_ok=True)
    result.to_csv(output / "P12_panel_admin2025_QA.csv", index=False, encoding="utf-8-sig")
