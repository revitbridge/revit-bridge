"""set_parameter finds a parameter by its English name on a Revit in any UI language.

The rendered pack runs against offline stand-ins (tests/parameter_simulation): a model whose shown
names are not English. What this cannot show: that LabelUtils.GetLabelFor(BuiltInParameter,
LanguageType) gives the English label on a real Revit installed in another language, and which
members it has no label for.
"""
from __future__ import annotations

import re

from revit_bridge.capabilities.store import ToolStore
from tests.csharp_simulation import simulate

MARK_SHOWN = "\u6807\u8bb0"


def test_english_names_ambiguity_and_the_unknown_name_listing(tmp_path):
    cases = {
        "EnglishMark": {"parameter_name": "Mark", "value": "D-01", "element_ids": "101"},
        "EnglishComments": {"parameter_name": "comments", "value": "Seen", "element_ids": "101"},
        "ShownMark": {"parameter_name": MARK_SHOWN, "value": "D-02", "element_ids": "101"},
        "ByMember": {"parameter_name": "ALL_MODEL_MARK", "value": "D-03", "element_ids": "101"},
        "TwoElements": {"parameter_name": "Comments", "value": "Both", "element_ids": "101,105"},
        "SharedCollision": {"parameter_name": "Comments", "value": "x", "element_ids": "101,106"},
        "ProjectCollision": {"parameter_name": "Comments", "value": "x", "element_ids": "107"},
        "EnglishCollision": {"parameter_name": "Comments", "value": "x", "element_ids": "108"},
        "SameParameter": {"parameter_name": "Comments", "value": "x", "element_ids": "109"},
        "Ambiguous": {"parameter_name": "Mark", "value": "D-04", "element_ids": "102"},
        "ReadOnlyEnglish": {"parameter_name": "Area", "value": "5", "element_ids": "101"},
        "Unknown": {"parameter_name": "Nope", "value": "x", "element_ids": "101"},
        "Capped": {"parameter_name": "Nope", "value": "x", "element_ids": "103"},
        "MissingOnSecond": {"parameter_name": "Comments", "value": "x", "element_ids": "101,102"},
        "Type": {"parameter_name": "Mark", "value": "x", "element_ids": "104"},
    }
    output = simulate(tmp_path, "parameter_simulation", "set_parameter", cases)
    assert "PASS set_parameter english names" in output, output
    assert len([line for line in output.splitlines() if line.startswith("PASS ")]) == 16, output


def test_shown_and_case_insensitive_english_names_are_checked_together(tmp_path):
    code, errors = ToolStore(user_dir=tmp_path / "user").render(
        "set_parameter", {"parameter_name": "Mark", "value": "D-01"})
    assert errors == [] and code
    shown = code.index("element.GetParameters(parameterName)")
    english = code.index("LabelUtils.GetLabelFor(member, Autodesk.Revit.ApplicationServices.LanguageType.English_USA)")
    assert shown < code.index("foreach (Parameter candidate in element.Parameters)", shown) < code.index(
        "string.Equals(EnglishLabel(member), parameterName, StringComparison.OrdinalIgnoreCase)")
    assert "case-insensitive" in ToolStore().load("set_parameter").description
    # One label per member and run; a member Revit has no label for is skipped, not a failure.
    assert code.count("LabelUtils.GetLabelFor(") == 1 and english < shown
    assert "catch (Autodesk.Revit.Exceptions.InvalidOperationException)" in code
    assert "Enum.IsDefined(typeof(BuiltInParameter), definition.BuiltInParameter)" in code
    # The listing of an unknown name: writable instance parameters, sorted, at most 20.
    assert "if (candidate.IsReadOnly || candidate.Definition == null)" in code and "Take(20)" in code
    assert re.search(r"\.OrderBy\(entry => entry, StringComparer\.OrdinalIgnoreCase\)", code)
