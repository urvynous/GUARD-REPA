from pathlib import Path

import json
import pandas as pd

from guardrepa.io.normalize import _flatten_ddr_frame
from guardrepa.labeling.label import label

def test_assumptions_emission_calculation():
    kg_per_tj = 74100
    mj_per_kg = 43.0
    density = 0.84
    result = kg_per_tj * mj_per_kg * density / 1_000_000
    assert abs(result - 2.676) < 0.01


def test_fixture_is_marked():
    fixture = Path(__file__).resolve().parents[2] / "dashboard" / "public" / "data" / "_fixture" / "manifest.json"
    if fixture.exists():
        assert json.loads(fixture.read_text())["fixture"] is True


def test_nested_ddr_activities_keep_source_evidence():
    reports = pd.DataFrame([{
        "docName": "report-1",
        "nameWell": "Volve-1",
        "nameWellbore": "Volve-1A",
        "dTimStart": "2020-01-01T00:00:00Z",
        "dTimEnd": "2020-01-02T00:00:00Z",
        "activity": [
            {
                "comments": "Original report activity",
                "dTimStart": "2020-01-01T01:00:00Z",
                "dTimEnd": "2020-01-01T02:30:00Z",
                "proprietaryCode": "drilling -- trip",
                "state": "ok",
                "stateDetailActivity": "success",
                "md": "1000",
            },
            {"comments": "  "},
        ],
    }])

    flattened = _flatten_ddr_frame(reports)

    assert len(flattened) == 1
    assert flattened.iloc[0]["well"] == "Volve-1"
    assert flattened.iloc[0]["activity"] == "Original report activity"
    assert flattened.iloc[0]["source_activity_id"] == "report-1:0"


def test_label_uses_actual_activity_text_and_updates_profile(tmp_path):
    interim = tmp_path / "data" / "interim"
    interim.mkdir(parents=True)
    pd.DataFrame([{
        "well": "Volve-1",
        "report_id": "report-1",
        "source_activity_id": "report-1:0",
        "start": "2020-01-01T01:00:00Z",
        "end": "2020-01-01T02:30:00Z",
        "activity": "Original report activity",
        "activity_type": "drilling -- trip",
    }]).to_parquet(interim / "ddr_activities.parquet", index=False)
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    (artifacts / "profile.json").write_text(json.dumps({"n_events": 0}), encoding="utf-8")

    result = label(tmp_path)

    events = pd.read_parquet(tmp_path / "data" / "processed" / "events.parquet")
    profile = json.loads((artifacts / "profile.json").read_text(encoding="utf-8"))
    assert result["n_events"] == 1
    assert events.iloc[0]["well"] == "Volve-1"
    assert events.iloc[0]["evidence_text"] == "Original report activity"
    assert events.iloc[0]["duration_h"] == 1.5
    assert not events.iloc[0]["evaluable"]
    assert profile["n_events"] == 1
    assert profile["n_ddr_wells_with_activity"] == 1
    assert profile["n_ddr_reports_with_activities"] == 1
