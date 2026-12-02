from hashlib import sha256

import pytest

from revit_bridge import host_instructions


# SHA-256 of each UTF-8 reply at a304d81, before adding scout, reviewer and looker.
@pytest.mark.parametrize("role, code, mentions, expected", [
    (None, True, False, "bc0b3a89e483b5e2c4c7b7db0b1c9796287f94c8b8d053a4b1a8df55751478d3"),
    (None, True, True, "07b39e2361ec51d82526b74526d77ccbd1b7c45a249549935f3230af8a7a309f"),
    (None, False, False, "7bb840b135ea2d351978dea76fb0f709657d27abf83ce3b41dc28be2bdaac870"),
    (None, False, True, "b1566b6c8d9079ce6da715f17b813ed237eb2fcb556fc5e7163989bbc52270f1"),
    ("analyst", True, False, "2af2107fc0832c6de8896c5a42c9c63300490158e10c6a906c463b975feeea10"),
    ("analyst", True, True, "2af2107fc0832c6de8896c5a42c9c63300490158e10c6a906c463b975feeea10"),
    ("analyst", False, False, "85ff6c19773302e8ccc2b731fecca9fe2027c0c7426ccd9ba18e7c6508be18c8"),
    ("analyst", False, True, "85ff6c19773302e8ccc2b731fecca9fe2027c0c7426ccd9ba18e7c6508be18c8"),
    ("planner", True, False, "9ae9575925dae3904913c1f0f105589ec6ee5fc3bf5a7557a541bb0ba1251af2"),
    ("planner", True, True, "9ae9575925dae3904913c1f0f105589ec6ee5fc3bf5a7557a541bb0ba1251af2"),
    ("planner", False, False, "b733414d8e4214b27a4432eab21f85941fd0fec7d3bacc2998229316a9527463"),
    ("planner", False, True, "b733414d8e4214b27a4432eab21f85941fd0fec7d3bacc2998229316a9527463"),
    ("supervisor", True, False, "cef4dde722f2d92caca4abba025eeaab8ede84ca027e95ab02b1295659a2588b"),
    ("supervisor", True, True, "cef4dde722f2d92caca4abba025eeaab8ede84ca027e95ab02b1295659a2588b"),
    ("supervisor", False, False, "a3a283edd07237344922945f4f0d3e2841b110249968779cdcc6af5ff4676294"),
    ("supervisor", False, True, "a3a283edd07237344922945f4f0d3e2841b110249968779cdcc6af5ff4676294"),
])
def test_existing_host_instruction_bytes(role, code, mentions, expected):
    text = host_instructions(role=role, code=code, mentions=mentions)
    assert sha256(text.encode("utf-8")).hexdigest() == expected


@pytest.mark.parametrize("role", ["scout", "reviewer", "looker"])
@pytest.mark.parametrize("mentions", [False, True])
def test_new_role_text_is_independent_of_host_options(role, mentions):
    expected = host_instructions(role=role)
    for code in (False, True):
        assert host_instructions(role, code, mentions, confirm_button_label="Run") == expected


def test_scout_output_contract():
    text = host_instructions(role="scout")
    assert "exactly one JSON object" in text
    assert '{"facts": [{"need": str, "answer": str}], "missing": [str]}' in text
    assert "get_project_snapshot and query" in text
    assert "Never ask the designer." in text
    assert "In both lists, copy each need word for word." in text
    assert "args.link_id" in text and "linked model" in text


def test_reviewer_output_contract():
    text = host_instructions(role="reviewer")
    assert "exactly one JSON object" in text
    assert '{"verdict": "pass" | "revise", "note": str, "fix"?: str}' in text
    assert "Do not judge the tool itself." in text
    assert "Pass when unsure." in text
    assert "only with revise, and required then" in text
    assert "take what it" in text and "no reason to revise by itself" in text
    assert "in their language" in text


def test_looker_output_contract():
    text = host_instructions(role="looker")
    assert "plain text" in text
    assert "nothing that is not visible" in text
    assert "Do not answer the message itself." in text
    assert "Never guess dimensions." in text


def test_unknown_role_lists_all_choices():
    with pytest.raises(ValueError) as exc:
        host_instructions(role="executor")
    assert str(exc.value) == (
        "unknown role 'executor': expected one of analyst, planner, supervisor, scout, reviewer, looker"
    )
