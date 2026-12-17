"""Capability pack parsing with and without libyaml.

Built-in pack files go through libyaml when it is there; user pack files always go through
SafeLoader, so a hand-edited pack reads the same on every machine.
"""
from pathlib import Path
from unittest.mock import Mock

import pytest
import yaml

from revit_bridge.capabilities.store import ToolStore

needs_libyaml = pytest.mark.skipif(not hasattr(yaml, "CSafeLoader"), reason="libyaml is unavailable")

# libyaml reads this (a tab inside a key); SafeLoader refuses it.
TAB_IN_KEY = "name: probe\ncode_template: return 1;\napp\tlies_when: [x]\n"


def _store(tmp_path):
    store = ToolStore(tmp_path / "user", tmp_path / "builtin")
    store.user_dir.mkdir()
    store.builtin_dir.mkdir()
    return store


@needs_libyaml
def test_safe_loaders_agree_on_every_pack():
    paths = sorted((Path(__file__).resolve().parents[1] / "capabilities").rglob("*.yaml"))
    assert paths
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert yaml.load(text, Loader=yaml.CSafeLoader) == yaml.safe_load(text), path


@needs_libyaml
def test_the_two_loaders_disagree_on_the_probe_text():
    """The reason user files stay on SafeLoader. If this stops holding, the probe needs replacing."""
    assert isinstance(yaml.load(TAB_IN_KEY, Loader=yaml.CSafeLoader), dict)
    with pytest.raises(yaml.YAMLError):
        yaml.safe_load(TAB_IN_KEY)


def test_a_user_pack_never_goes_through_libyaml(tmp_path, monkeypatch):
    store = _store(tmp_path)
    (store.user_dir / "probe.yaml").write_text("name: probe\ncode_template: return 1;\n", encoding="utf-8")
    loader = Mock(side_effect=AssertionError("libyaml read a user pack"))
    monkeypatch.setattr(yaml, "CSafeLoader", loader, raising=False)

    assert store.load("probe").code_template == "return 1;"
    assert [t.name for t in store.list_tools()] == ["probe"]
    loader.assert_not_called()


def test_a_user_pack_safe_loader_refuses_stays_refused(tmp_path):
    store = _store(tmp_path)
    (store.builtin_dir / "probe.yaml").write_text("name: probe\ncode_template: return 2;\n", encoding="utf-8")
    user = store.user_dir / "probe.yaml"
    user.write_text(TAB_IN_KEY, encoding="utf-8")

    with pytest.raises(yaml.YAMLError) as error:
        yaml.safe_load(TAB_IN_KEY)
    why = f"{type(error.value).__name__}: {str(error.value).splitlines()[0]}"
    assert store.load_problem("probe") == (
        f"user pack {user} cannot be read ({why}); the built-in pack 'probe' is used instead"
    )
    assert store.load("probe").code_template == "return 2;"
    assert [t.code_template for t in store.list_tools()] == ["return 2;"]


@needs_libyaml
def test_a_built_in_pack_goes_through_libyaml(tmp_path, monkeypatch):
    store = _store(tmp_path)
    text = "name: probe\ncode_template: return 1;\n"
    (store.builtin_dir / "probe.yaml").write_text(text, encoding="utf-8")
    real = yaml.CSafeLoader
    seen = []

    def loader(stream):
        seen.append(stream)
        return real(stream)

    monkeypatch.setattr(yaml, "CSafeLoader", loader)
    assert [t.code_template for t in store.list_tools()] == ["return 1;"]
    assert seen == [text]


def test_a_built_in_pack_libyaml_rejects_is_read_by_safe_loader(tmp_path, monkeypatch):
    store = _store(tmp_path)
    text = "name: probe\ncode_template: return 1;\n"
    (store.builtin_dir / "probe.yaml").write_text(text, encoding="utf-8")
    loader = Mock(side_effect=yaml.YAMLError("rejected by libyaml"))
    monkeypatch.setattr(yaml, "CSafeLoader", loader, raising=False)

    assert [t.code_template for t in store.list_tools()] == ["return 1;"]
    loader.assert_called_once_with(text)


def test_built_in_packs_load_without_libyaml(tmp_path, monkeypatch):
    monkeypatch.delattr(yaml, "CSafeLoader", raising=False)
    store = _store(tmp_path)
    (store.builtin_dir / "probe.yaml").write_text("name: probe\ncode_template: return 2;\n", encoding="utf-8")
    assert store.load("probe").code_template == "return 2;"
    assert [t.name for t in store.list_tools()] == ["probe"]


def test_solidify_round_trips_chinese_and_multiline_code(tmp_path):
    store = _store(tmp_path)
    code = 'var level = "一层";\nreturn level;\n'
    saved = store.solidify("probe", code, description="读取标高", display_name="标高名称")
    assert store.load("probe") == saved
