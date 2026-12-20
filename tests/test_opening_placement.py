"""Run the shipped door and window templates against independently specified host/instance geometry.

The stand-in wall has no bounding box. A new instance has a host immediately, but its location
and head height stay stale until the document regenerates.
"""
import re

import pytest

from revit_bridge.capabilities.store import ToolStore
from tests.csharp_simulation import simulate

TOOLS = ["create_door", "create_door_on_wall", "create_window", "create_window_on_wall"]


def cases_for(tool):
    along = tool.endswith("_on_wall")
    placement = {"offset_along_wall": 1500} if along else {"x": 1500, "y": 0}
    basic = {"wall_id": 101, "type_name": "Opening", **placement}
    if tool == "create_window":
        basic["sill_height"] = 900                         # required there; the others default it
    upper = {**basic, "level_name": "Upper", "flip": True}
    sill = dict(basic)
    if tool != "create_door":
        upper["sill_height"] = sill["sill_height"] = 300
    at_base = {**basic, "sill_height": 725} if tool == "create_door_on_wall" else basic
    return {"Default": basic, "Upper": upper, "Sill": sill, "AtBase": at_base}


@pytest.mark.parametrize("tool", TOOLS)
def test_opening_fits_host_and_reports_placed_point(tmp_path, tool):
    output = simulate(tmp_path, "opening_simulation", tool, cases_for(tool))
    assert "PASS default placement and final point" in output
    assert "PASS cross-level placement and flip" in output
    assert ("PASS actual XYZ after flip" in output) is (tool != "create_window")
    assert "PASS one extra regeneration for type activation" in output
    assert ("PASS one extra regeneration for a changed sill" in output) is (tool != "create_door")
    if "door" in tool:
        assert "PASS door at wall bottom reports X 1500" in output
        assert "PASS wall bottom, head, fallback heights and unreadable dimensions" in output
    else:
        assert "PASS wall height from parameters, skipped when not reported" in output


# The last regeneration depends on which changes need a readback.
CHANGE_GUARD = {
    "create_door": 'if (bool.Parse("{flip}"))',
    "create_door_on_wall": "if (changed)",
    "create_window": "if (!sillParameter.Set(sill))",
    "create_window_on_wall": "if (changed)",
}


@pytest.mark.parametrize("tool", TOOLS)
def test_no_bounding_box_and_regeneration_before_readback(tool):
    store = ToolStore()
    pack = store.load(tool)
    code = pack.code_template
    assert "BoundingBox" not in code and "wallBox" not in code
    for parameter in ("WALL_BASE_CONSTRAINT", "WALL_BASE_OFFSET", "WALL_USER_HEIGHT_PARAM"):
        assert f"wall.get_Parameter(BuiltInParameter.{parameter})" in code
    calls = [m.start() for m in re.finditer(r"document\.Regenerate\(\)", code)]
    assert len(calls) == 3, tool
    created = code.index("NewFamilyInstance(")
    activate, placed, changed = calls
    assert code.index("if (!symbol.IsActive)") < code.index("symbol.Activate();") < activate < created
    assert created < placed < code.index(".Host == null", created) < changed
    assert ".Location" not in code[created:placed]
    assert "INSTANCE_HEAD_HEIGHT_PARAM" not in code[created:placed]
    assert placed < code.index(CHANGE_GUARD[tool], placed) < changed
    # Every check against the wall's height needs its range to be known.
    for line in code.splitlines():
        if ("wallBottom" in line or "wallTop" in line) and line.lstrip().startswith("if ("):
            assert line.lstrip().startswith("if (rangeKnown && "), (tool, line)
