"""revit_bridge.execution called directly, the way a host other than the MCP server would."""
from __future__ import annotations

import asyncio
import base64
import hashlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from revit_bridge.capabilities.store import ToolStore
from revit_bridge.evidence.ledger import RECORD_FIELDS, Ledger
from revit_bridge.execution import REFUSAL_MARKER, ExecutionResult, refusal_message, revalidate, run_code, run_pack
from revit_bridge.revit.client import RevitClient, RevitResponse
from revit_bridge.snapshot.project import take_snapshot
from revit_bridge.snapshot.query import LEVELS_CODE
from revit_bridge.spec.gate import Gate
from revit_bridge.spec.models import Action, ParamBinding, Source, TaskSpec
from revit_bridge.verification.flow import verify
from revit_bridge.verification.store import VerificationStore

from tests.fake_revit import FakeRevit
from tests.test_gate import PROJECT1, WALL, counting_handler


@pytest.fixture
def host(tmp_path):
    """A host's own dependencies: private store, gate and ledger."""
    return {
        "store": ToolStore(user_dir=tmp_path / "user"),
        "gate": Gate(tmp_path / "pending"),
        "ledger": Ledger(tmp_path / "evidence"),
    }


def wall_token(gate: Gate, **overrides) -> str:
    params = {**WALL, **overrides}
    spec = TaskSpec(task="wall", action=Action(kind="run_tool", tool="create_wall"),
                    parameters=[ParamBinding(name=k, value=v, unit="mm" if isinstance(v, (int, float)) else None,
                                             source=Source.answer, evidence=f"q_{k}") for k, v in params.items()])
    return gate.issue(spec).token


def code_token(gate: Gate, code: str) -> str:
    spec = TaskSpec(task="code", action=Action(kind="execute_code", code=code), parameters=[])
    return gate.issue(spec).token


@pytest.mark.parametrize("phase", ["execute_code", "run_tool", "validator_after"])
def test_cancel_after_confirmation_records_once(host, phase):
    code = "return 1;"
    gate = host["gate"]
    token = code_token(gate, code) if phase == "execute_code" else wall_token(gate)

    async def scenario(client, fake):
        send = client.send_code
        entered = asyncio.Event()

        async def pause(snippet, *args, **kwargs):
            if gate.peek(token).used_at and (phase != "validator_after" or "GetElementCount" in snippet):
                entered.set()
                await asyncio.Event().wait()
            return await send(snippet, *args, **kwargs)

        client.send_code = pause
        if phase == "execute_code":
            execution = run_code(client=client, code=code, parameters=None, token=token,
                                 gate=gate, ledger=host["ledger"], host="remote-mcp")
        else:
            execution = run_pack(client=client, name="create_wall", params=dict(WALL), token=token,
                                 host="remote-mcp", **host)
        task = asyncio.create_task(execution)
        await asyncio.wait_for(entered.wait(), timeout=5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        record, = host["ledger"].recent()
        assert record["host"] == "remote-mcp" and record["token_prefix"] == token[:6]
        assert not record["success"] and "cancel" in record["error"].lower()
        if phase == "validator_after":
            assert record["result_summary"]["ids"] == [4242]

    with_fake(counting_handler(1, 2), scenario)


def with_fake(handler, scenario):
    async def go():
        async with FakeRevit(handler) as fake:
            client = RevitClient(host="127.0.0.1", port=fake.port, timeout=2)
            try:
                return await scenario(client, fake)
            finally:
                await client.disconnect()
    return asyncio.run(go())


# -- run_pack ----------------------------------------------------------------------------------

def test_run_pack_from_a_web_host_writes_its_own_ledger(host):
    token = wall_token(host["gate"])

    async def scenario(client, fake):
        return await run_pack(client=client, name="create_wall", params=dict(WALL), token=token, host="web", **host)

    result = with_fake(counting_handler(1, 2), scenario)
    assert isinstance(result, ExecutionResult)
    assert result.success is True and result.error is None and result.refusal is None
    assert result.result == {"Status": "Created", "ElementId": 4242}
    assert result.validation.validator == "count_delta" and result.validation.passed is True
    assert result.tool == "create_wall" and result.warnings == [] and result.preconditions_failed == []
    record = host["ledger"].get(result.evidence_id)
    assert record["host"] == "web" and record["action"] == "run_tool" and record["success"] is True
    assert record["token_prefix"] == token[:6] and record["confirmed_by"] == "designer"
    assert record["document"] == PROJECT1                           # the snapshot of the preconditions
    assert host["store"].load("create_wall").execution_count == 1
    assert host["gate"].peek(token).used_at                          # consumed
    # the result is the MCP JSON shape
    assert set(result.model_dump()) == {"success", "tool", "result", "error", "validation", "evidence_id",
                                        "warnings", "preconditions_failed", "hint", "refusal"}


def test_run_pack_runs_the_built_in_pack_when_the_user_copy_is_broken_and_says_so(host):
    """B6: "Tool not found" for a pack list_tools showed; now the built-in runs, with a warning."""
    host["store"].user_dir.mkdir(parents=True)
    broken = host["store"].user_dir / "create_wall.yaml"
    broken.write_text("name: [unclosed\n", encoding="utf-8")
    token = wall_token(host["gate"])
    result = with_fake(counting_handler(1, 2), lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=token, host="web", **host))
    assert result.success is True
    assert len(result.warnings) == 1 and result.warnings[0].startswith(f"user pack {broken} cannot be read")
    assert host["ledger"].get(result.evidence_id)["warnings"] == result.warnings


def test_capture_pack_returns_image_but_records_only_digest_and_dimensions(host):
    # A user pack named capture_view shares the native capture's ledger rule.
    png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aRyoAAAAASUVORK5CYII="
    capture = {"png_base64": png, "width": 1, "height": 1, "view": "Sample view"}
    host["store"].solidify("capture_view", "return 1;")
    spec = TaskSpec(task="capture", action=Action(kind="run_tool", tool="capture_view"), parameters=[])
    token = host["gate"].issue(spec).token
    out = with_fake(counting_handler(0, 0, capture), lambda c, _: run_pack(
        client=c, name="capture_view", params={}, token=token, host="web", **host))
    assert out.success and out.result == capture
    record = host["ledger"].get(out.evidence_id)
    assert record["result_summary"] == {"sha256": hashlib.sha256(base64.b64decode(png)).hexdigest(),
                                        "width": 1, "height": 1}
    assert png not in str(record) and "Sample view" not in str(record)


@pytest.mark.parametrize("name", ["link_revit_model", "link_cad", "load_family"])
@pytest.mark.parametrize("outcome", ["success", "refused", "error", "exception"])
def test_file_pack_confirms_and_executes_the_path_but_omits_it_from_evidence(host, name, outcome):
    store = host["store"]
    params = store.load(name).fixtures[1]["params"]
    spec = TaskSpec(task=name, action=Action(kind="run_tool", tool=name),
                    parameters=[ParamBinding(name=k, value=v, source=Source.answer, evidence="form")
                                for k, v in params.items()])
    confirmation = host["gate"].issue(spec)
    code, errors = store.render(name, params)
    assert code and not errors
    replies = [RevitResponse(True, {})]  # document probe
    path = params["path"]
    replies.append({
        "success": RevitResponse(True, {"ElementId": 101}),
        "refused": RevitResponse(False, error=f"System.InvalidOperationException: REFUSED: Could not open '{path}'. Check the file."),
        "error": RevitResponse(False, error="Source unavailable: " + path.upper().replace("\\", "/")),
        "exception": OSError("Load failed for " + path.replace("\\", "\\\\")),
    }[outcome])
    client = SimpleNamespace(send_code=AsyncMock(side_effect=replies))
    result = asyncio.run(run_pack(client=client, name=name, params=params, token=confirmation.token,
                                  host="test", **host))
    assert result.success == (outcome == "success")
    assert bool(result.refused) == (outcome == "refused")
    client.send_code.assert_any_await(code)
    record = host["ledger"].get(result.evidence_id)
    assert record["projection_hash"] == confirmation.projection_hash
    assert record["params"] == {k: v for k, v in params.items() if k != "path"}
    assert record["error"] == result.error
    assert "example.invalid" not in (result.error or "").lower()
    assert "example.invalid" not in str(record).lower()


def test_run_pack_refuses_without_a_token_and_never_touches_revit(host):
    async def scenario(client, fake):
        out = await run_pack(client=client, name="create_wall", params=dict(WALL), token="", host="web", **host)
        assert fake.requests == []
        bad = await run_pack(client=client, name="create_wall", params=dict(WALL), token="nope", host="web", **host)
        assert fake.requests == []
        return out, bad

    out, bad = with_fake(counting_handler(1, 2), scenario)
    assert out.success is False and out.error == "confirmation_required" and out.evidence_id is None
    assert out.refusal == {"success": False, "error": "confirmation_required", "hint": out.hint}
    assert "confirm_spec" in out.hint
    assert bad.error == "confirmation_invalid" and bad.refusal["reason"] == "unknown"
    assert host["ledger"].recent() == []

    # no env means no bypass, whatever the process environment says
    import os
    os.environ["REVIT_BRIDGE_ALLOW_UNCONFIRMED"] = "1"
    try:
        out = with_fake(counting_handler(1, 2), lambda c, f: run_pack(
            client=c, name="create_wall", params=dict(WALL), token="", host="web", **host))
        assert out.error == "confirmation_required"
        out = with_fake(counting_handler(1, 2), lambda c, f: run_pack(
            client=c, name="create_wall", params=dict(WALL), token="", host="web",
            env={"REVIT_BRIDGE_ALLOW_UNCONFIRMED": "1"}, **host))
        assert out.success is True
        assert host["ledger"].get(out.evidence_id)["confirmed_by"] == "host_bypass"
    finally:
        del os.environ["REVIT_BRIDGE_ALLOW_UNCONFIRMED"]


def test_run_pack_reports_validation_failed_with_the_result_attached(host):
    token = wall_token(host["gate"])
    result = with_fake(counting_handler(1, 1), lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=token, host="web", **host))
    assert result.success is False and result.error == "validation_failed"
    assert result.result == {"Status": "Created", "ElementId": 4242}
    assert result.validation.passed is False
    assert result.validation.checks[0].detail == "OST_Walls: before 1, after 1, delta 0, expected 1"
    record = host["ledger"].get(result.evidence_id)
    assert record["host"] == "web" and record["error"] == "validation_failed"
    assert host["store"].load("create_wall").failure_count == 1


def test_run_pack_records_an_execution_that_died_after_consume(host):
    token = wall_token(host["gate"])
    counting = counting_handler(1, 2)

    def dies_on_execute(request):
        if request["method"] == "send_code_to_revit" and "Wall.Create" in request["params"]["code"]:
            return FakeRevit.DROP
        return counting(request)

    result = with_fake(dies_on_execute, lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=token, host="web", **host))
    assert result.success is False and "closed connection" in result.error
    assert result.evidence_id and result.validation is None
    record = host["ledger"].get(result.evidence_id)
    assert record["success"] is False and record["error"] == result.error and record["token_prefix"] == token[:6]
    assert host["gate"].peek(token).used_at                          # consumed, so not retried by accident


def test_run_pack_refusals_before_consume_are_recorded_and_keep_the_token(host):
    token = wall_token(host["gate"])
    counting = counting_handler(1, 2)

    def no_levels(request):
        if request["method"] == "send_code_to_revit" and "CategoryNames" in request["params"]["code"]:
            return FakeRevit.code_result(request["id"], {
                "Document": {"Title": "Empty", "RevitVersion": "2026", "IsWorkshared": False},
                "Levels": [], "CategoryNames": {}, "Warnings": []})
        return counting(request)

    result = with_fake(no_levels, lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=token, host="web", **host))
    assert result.success is False and result.error == "preconditions_failed"
    assert result.preconditions_failed == ["levels_min 1: the model has 0 level(s)"]
    assert host["ledger"].get(result.evidence_id)["preconditions_failed"] == result.preconditions_failed
    assert host["gate"].peek(token).used_at is None

    # a Revit that cannot be reached at all: nothing recorded, token untouched
    async def unreachable(client, fake):
        dead = RevitClient(host="127.0.0.1", port=1, timeout=1, connect_timeout=0.5)
        return await run_pack(client=dead, name="create_wall", params=dict(WALL), token=token, host="web", **host)

    result = with_fake(counting, unreachable)
    assert result.success is False and result.evidence_id is None and result.refusal is None
    assert host["gate"].peek(token).used_at is None
    assert len(host["ledger"].recent()) == 1


def test_run_pack_early_refusals_carry_the_payload(host):
    """The gate comes first; then the pack checks refuse with their 0.1 payloads, token kept."""
    token = wall_token(host["gate"], height="tall")
    nope = host["gate"].issue(TaskSpec(task="x", action=Action(kind="run_tool", tool="nope"), parameters=[])).token

    async def scenario(client, fake):
        missing = await run_pack(client=client, name="nope", params={}, token=nope, host="web", **host)
        bad = await run_pack(client=client, name="create_wall", params={**WALL, "height": "tall"},
                             token=token, host="web", **host)
        not_dict = await run_pack(client=client, name="create_wall", params="x", token=token, host="web", **host)
        assert fake.requests == []
        return missing, bad, not_dict

    missing, bad, not_dict = with_fake(counting_handler(1, 2), scenario)
    assert missing.refusal == {"success": False, "error": "Tool 'nope' not found."}
    assert "expects double" in bad.error and bad.refusal["error"] == bad.error
    assert not_dict.error == "params must be a JSON object"
    assert host["gate"].peek(token).used_at is None and host["gate"].peek(nope).used_at is None


def test_run_pack_refuses_a_list_for_a_string_parameter_before_revit(host):
    """B3: a confirmed list value never becomes code; nothing reaches Revit, the token stays."""
    breakout = ['x"; document.Delete(new ElementId(5L)); return null; //']
    token = wall_token(host["gate"], level_name=breakout)

    async def scenario(client, fake):
        out = await run_pack(client=client, name="create_wall", params={**WALL, "level_name": breakout},
                             token=token, host="web", **host)
        assert fake.requests == []
        return out

    out = with_fake(counting_handler(1, 2), scenario)
    assert out.success is False and out.error == (
        "Parameter validation failed: Parameter 'level_name' must be a single value, got a list")
    assert host["gate"].peek(token).used_at is None


# -- run_code ----------------------------------------------------------------------------------

def test_run_code_from_a_web_host(host):
    code = "return 1;"
    token = code_token(host["gate"], code)
    result = with_fake(counting_handler(0, 0), lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token=token, host="web"))
    assert result.success is True and result.result == {"Status": "Created", "ElementId": 4242}
    assert result.validation is None and result.tool is None
    record = host["ledger"].get(result.evidence_id)
    assert record["host"] == "web" and record["action"] == "execute_code" and record["code_head"] == code
    assert record["document"]["title"] == "Project1"

    refused = with_fake(counting_handler(0, 0), lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token="", host="web"))
    assert refused.error == "confirmation_required" and refused.evidence_id is None
    dangerous = 'System.IO.File.Delete("x");'
    blocked = with_fake(counting_handler(0, 0), lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=dangerous, parameters=None,
        token=code_token(host["gate"], dangerous), host="web"))
    assert blocked.error == "blocked" and any("System.IO" in w for w in blocked.warnings)

    token = code_token(host["gate"], code)

    def dies(request):
        if request["method"] == "send_code_to_revit" and request["params"]["code"] == code:
            return FakeRevit.DROP
        return counting_handler(0, 0)(request)

    died = with_fake(dies, lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token=token, host="web"))
    assert died.success is False and "closed connection" in died.error
    assert host["ledger"].get(died.evidence_id)["success"] is False


# -- revalidate --------------------------------------------------------------------------------

def test_revalidate_reruns_the_recorded_assertion(host):
    token = wall_token(host["gate"])
    counting = counting_handler(1, 2)

    async def scenario(client, fake):
        run = await run_pack(client=client, name="create_wall", params=dict(WALL), token=token, host="web", **host)
        again = await revalidate(store=host["store"], ledger=host["ledger"], client=client, evidence_id=run.evidence_id)
        fake.handler = counting_handler(1, 1)
        gone = await revalidate(store=host["store"], ledger=host["ledger"], client=client, evidence_id=run.evidence_id)
        unknown = await revalidate(store=host["store"], ledger=host["ledger"], client=client,
                                   evidence_id="ev_20000101T000000_ffffff")
        return run, again, gone, unknown

    run, again, gone, unknown = with_fake(counting, scenario)
    assert run.success is True
    assert again["evidence_id"] == run.evidence_id and again["tool"] == "create_wall" and again["passed"] is True
    assert again["before"] == {"category": "OST_Walls", "count": 1}
    assert gone["passed"] is False and "delta 0, expected 1" in gone["checks"][0]["detail"]
    assert unknown == {"error": "unknown_evidence", "evidence_id": "ev_20000101T000000_ffffff"}

    # a transport failure propagates for the host to map
    async def unreachable(client, fake):
        dead = RevitClient(host="127.0.0.1", port=1, timeout=1, connect_timeout=0.5)
        with pytest.raises(OSError):
            await revalidate(store=host["store"], ledger=host["ledger"], client=dead, evidence_id=run.evidence_id)

    with_fake(counting, unreachable)


# -- review 6.0-1: the connection is opened before any timed probe ------------------------------

class _NeverConnects:
    """A client whose connect outlives the probe budget and then fails - or fails outright."""

    def __init__(self, delay: float, exc: Exception):
        self.delay, self.exc = delay, exc
        self.sends = 0

    async def ensure_connected(self):
        await asyncio.sleep(self.delay)
        raise self.exc

    async def send_code(self, code, parameters=None):
        self.sends += 1
        raise AssertionError("send_code must not be reached")

    async def send_command(self, method, params=None):
        self.sends += 1
        raise AssertionError("send_command must not be reached")


@pytest.mark.parametrize("exc", [ConnectionError("connect to 10.0.0.9:18080 timed out after 5.0s"),
                                 ValueError("REVIT_BRIDGE_PORT must be an integer, got 'abc'")])
def test_a_connection_that_never_opens_consumes_nothing(host, monkeypatch, exc):
    import revit_bridge.execution as execution

    monkeypatch.setattr(execution, "PRECONDITION_SNAPSHOT_TIMEOUT", 0.2)
    client = _NeverConnects(delay=0.4, exc=exc)        # slower than the probe budget

    token = wall_token(host["gate"])
    result = asyncio.run(run_pack(client=client, name="create_wall", params=dict(WALL), token=token, host="web", **host))
    assert result.success is False and result.error == str(exc) and result.refusal is None
    assert result.evidence_id is None and result.warnings == []
    assert host["gate"].peek(token).used_at is None
    assert host["ledger"].recent() == [] and client.sends == 0
    assert host["store"].load("create_wall").failure_count == 0      # nothing reached Revit (A2)

    token = code_token(host["gate"], "return 1;")
    result = asyncio.run(run_code(gate=host["gate"], ledger=host["ledger"], client=client, code="return 1;",
                                  parameters=None, token=token, host="web"))
    assert result.success is False and result.error == str(exc)
    assert result.evidence_id is None and host["gate"].peek(token).used_at is None
    assert host["ledger"].recent() == [] and client.sends == 0


# -- B3: a probe that outlives its budget does not disturb what follows ---------------------------

def test_a_snapshot_that_outlives_its_budget_leaves_the_run_its_own_replies(host, monkeypatch):
    """Revit runs one request at a time and the precondition snapshot takes longer than its budget.
    The run goes on with the warning as before; the snapshot's exchange finishes on its connection,
    the document probe (budget ended while it waited) is never sent, and the validator's read and the
    pack are written after the snapshot's reply, each getting its own."""
    import revit_bridge.execution as execution

    monkeypatch.setattr(execution, "PRECONDITION_SNAPSHOT_TIMEOUT", 0.2)
    counting = counting_handler(1, 2)

    def handler(request):
        reply = counting(request)
        if "CategoryNames" in request["params"].get("code", ""):
            return [0.5, reply]                                     # the snapshot outlives its budget
        return reply

    async def go():
        async with FakeRevit(handler, serial=True) as fake:
            client = RevitClient(host="127.0.0.1", port=fake.port, timeout=2)
            try:
                result = await run_pack(client=client, name="create_wall", params=dict(WALL),
                                        token=wall_token(host["gate"]), host="web", **host)
                return result, fake
            finally:
                await client.disconnect()

    result, fake = asyncio.run(go())
    assert result.success is True and result.result == {"Status": "Created", "ElementId": 4242}
    assert "preconditions skipped: snapshot timed out (0.2 s)" in result.warnings
    assert "document: probe timed out" in result.warnings
    codes = {r["id"]: r["params"]["code"] for r in fake.requests}
    kinds = ["snapshot" if "CategoryNames" in code else "count" if "GetElementCount" in code
             else "probe" if code == execution.DOCUMENT_PROBE else "pack" for code in codes.values()]
    assert kinds == ["snapshot", "count", "pack", "count"]
    order = [(kind, codes[rid] is next(iter(codes.values()))) for kind, rid, _ in fake.events[:3]]
    assert order == [("request", True), ("reply", True), ("request", False)]
    assert fake.connections == 1
    assert host["store"].load("create_wall").execution_count == 1


# -- A2: a pack's failure_count counts only evidence about the pack -------------------------------

def test_a_revit_that_cannot_be_reached_never_locks_the_pack(host):
    """Two attempts while Revit was not reachable: the pack stays healthy and runs on the third."""
    for _ in range(2):
        token = wall_token(host["gate"])
        refused = _NeverConnects(delay=0, exc=ConnectionRefusedError(10061, "connection refused"))
        out = asyncio.run(run_pack(client=refused, name="create_wall", params=dict(WALL), token=token,
                                   host="web", **host))
        assert out.success is False and out.evidence_id is None and refused.sends == 0
    assert host["store"].load("create_wall").failure_count == 0
    assert host["store"].health_check("create_wall")["recommendation"] == "use_tool"
    token = wall_token(host["gate"])
    ran = with_fake(counting_handler(1, 2), lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=token, host="web", **host))
    assert ran.success is True and ran.refusal is None


def test_a_failure_reply_from_revit_still_counts_and_a_success_still_resets(host):
    counting = counting_handler(1, 2)

    def fails(request):
        if request["method"] == "send_code_to_revit" and "Wall.Create" in request["params"]["code"]:
            return FakeRevit.thrown(request["id"], "ArgumentException", "the wall is too short")
        return counting(request)

    failed = with_fake(fails, lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=wall_token(host["gate"]), host="web", **host))
    assert failed.success is False and "ArgumentException" in failed.error
    assert host["store"].load("create_wall").failure_count == 1
    ran = with_fake(counting_handler(1, 2), lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=wall_token(host["gate"]), host="web", **host))
    assert ran.success is True
    tool = host["store"].load("create_wall")
    assert tool.failure_count == 0 and tool.execution_count == 1


def test_a_lost_connection_or_no_reply_after_the_token_is_recorded_but_not_counted(host):
    """Revit may or may not have run it: the ledger line stays exactly as it was; the pack's health
    does not move, because no reply said anything about the pack."""
    counting = counting_handler(1, 2)

    def dies(request):
        if request["method"] == "send_code_to_revit" and "Wall.Create" in request["params"]["code"]:
            return FakeRevit.DROP
        return counting(request)

    def silent(request):
        if request["method"] == "send_code_to_revit" and "Wall.Create" in request["params"]["code"]:
            return []                                               # no reply within the timeout
        return counting(request)

    died = with_fake(dies, lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=wall_token(host["gate"]), host="web", **host))
    assert died.success is False and "closed connection" in died.error
    assert host["ledger"].get(died.evidence_id)["error"] == died.error

    async def go():
        async with FakeRevit(silent) as fake:
            client = RevitClient(host="127.0.0.1", port=fake.port, timeout=0.5)
            try:
                return await run_pack(client=client, name="create_wall", params=dict(WALL),
                                      token=wall_token(host["gate"]), host="web", **host)
            finally:
                await client.disconnect()

    silent_run = asyncio.run(go())
    assert silent_run.success is False and silent_run.error == "Timeout after 0.5s"
    record = host["ledger"].get(silent_run.evidence_id)
    assert record["success"] is False and record["error"] == "Timeout after 0.5s"
    assert host["store"].load("create_wall").failure_count == 0
    assert host["store"].health_check("create_wall")["recommendation"] == "use_tool"


def _after_the_run(counting, answer):
    """``counting``, except that the count probes after the wall was created get ``answer(request)``:
    the read-back of ``validator.after``."""
    ran = []

    def handler(request):
        code = request["params"].get("code", "") if request["method"] == "send_code_to_revit" else ""
        if "Wall.Create" in code:
            ran.append(True)
        elif ran and "GetElementCount" in code:
            return answer(request)
        return counting(request)
    return handler


@pytest.mark.parametrize("answer,detail", [
    (lambda request: FakeRevit.DROP, "validator could not run: ConnectionError: Revit add-in closed connection"),
    (lambda request: [], "validator could not run: ValidatorError: Timeout after 0.5s"),
])
def test_a_read_back_that_cannot_reach_revit_does_not_count_against_the_pack(host, answer, detail):
    """F1: the code ran and Revit said so; the validator's read-back then lost the connection or got
    no reply. The validation and the ledger line say so as before; the pack's usage does not move."""
    async def go():
        async with FakeRevit(_after_the_run(counting_handler(1, 2), answer)) as fake:
            client = RevitClient(host="127.0.0.1", port=fake.port, timeout=0.5)
            try:
                return await run_pack(client=client, name="create_wall", params=dict(WALL),
                                      token=wall_token(host["gate"]), host="web", **host)
            finally:
                await client.disconnect()

    result = asyncio.run(go())
    assert result.success is False and result.error == "validation_failed"
    assert result.validation.passed is False and result.validation.checks[0].detail == detail
    record = host["ledger"].get(result.evidence_id)
    assert record["error"] == "validation_failed" and record["validation"]["checks"][0]["detail"] == detail
    tool = host["store"].load("create_wall")
    assert tool.failure_count == 0 and tool.execution_count == 0


def test_a_read_back_that_revit_answered_still_counts(host):
    """A validator that ran and found the assertion false, or whose probe Revit answered with a
    failure, is evidence about the pack: both count."""
    failing_probe = _after_the_run(counting_handler(1, 2), lambda request: FakeRevit.code_result(
        request["id"], None, success=False, error="no document open"))
    for handler, detail in ((counting_handler(1, 1), "OST_Walls: before 1, after 1, delta 0, expected 1"),
                            (failing_probe, "validator could not run: ValidatorError: no document open")):
        result = with_fake(handler, lambda c, f: run_pack(
            client=c, name="create_wall", params=dict(WALL), token=wall_token(host["gate"]), host="web", **host))
        assert result.error == "validation_failed" and result.validation.checks[0].detail == detail
    assert host["store"].load("create_wall").failure_count == 2


def test_revit_client_ensure_connected_opens_the_socket_once():
    async def scenario():
        async with FakeRevit() as fake:
            client = RevitClient(host="127.0.0.1", port=fake.port, timeout=2)
            try:
                assert client.connected is False
                await client.ensure_connected()
                assert client.connected is True
                await client.ensure_connected()                 # idempotent
                return await client.ping()
            finally:
                await client.disconnect()

    assert asyncio.run(scenario()) is True
    dead = RevitClient(host="127.0.0.1", port=1, timeout=1, connect_timeout=0.5)
    with pytest.raises(OSError):
        asyncio.run(dead.ensure_connected())


# -- phase 7: scope - the device an execution belongs to ----------------------------------------

DEVICE = "dev_abcdefghijkl"


def test_scope_binds_the_token_and_labels_the_ledger_line(host):
    """A token issued for a device runs only on that device; the line says which."""
    spec = TaskSpec(task="wall", action=Action(kind="run_tool", tool="create_wall"),
                    parameters=[ParamBinding(name=k, value=v, unit="mm" if isinstance(v, (int, float)) else None,
                                             source=Source.answer, evidence=f"q_{k}") for k, v in WALL.items()])
    remote = host["gate"].issue(spec, scope=DEVICE).token
    local = host["gate"].issue(spec).token

    async def scenario(client, fake):
        wrong = await run_pack(client=client, name="create_wall", params=dict(WALL), token=remote, host="web", **host)
        other = await run_pack(client=client, name="create_wall", params=dict(WALL), token=remote, host="web",
                               scope="dev_zzzzzzzzzzzz", **host)
        crossed = await run_pack(client=client, name="create_wall", params=dict(WALL), token=local, host="web",
                                 scope=DEVICE, **host)
        assert fake.requests == []                                   # refused before Revit, tokens kept
        right = await run_pack(client=client, name="create_wall", params=dict(WALL), token=remote, host="web",
                               scope=DEVICE, **host)
        return wrong, other, crossed, right

    wrong, other, crossed, right = with_fake(counting_handler(1, 2), scenario)
    for refused in (wrong, other, crossed):
        assert refused.error == "confirmation_invalid" and refused.refusal["reason"] == "mismatch"
        assert refused.refusal["message"] == "the execution does not match the confirmed spec"
        assert refused.evidence_id is None
    assert right.success is True
    record = host["ledger"].get(right.evidence_id)
    assert record["scope"] == DEVICE and record["host"] == "web" and record["token_prefix"] == remote[:6]
    assert host["gate"].peek(remote).used_at and host["gate"].peek(local).used_at is None
    assert [r["id"] for r in host["ledger"].recent(scope=DEVICE)] == [right.evidence_id]
    assert host["ledger"].recent(scope="local") == []

    # the default scope is local: a token issued with the defaults runs with the defaults
    plain = with_fake(counting_handler(1, 2), lambda c, f: run_pack(
        client=c, name="create_wall", params=dict(WALL), token=local, host="web", **host))
    assert plain.success is True and host["ledger"].get(plain.evidence_id)["scope"] == "local"
    assert [r["id"] for r in host["ledger"].recent(scope="local")] == [plain.evidence_id]
    assert [r["id"] for r in host["ledger"].recent()] == [plain.evidence_id, right.evidence_id]

    # run_code: the same binding, and a refusal after the probe still carries the scope
    code = "return 1;"
    remote_code = host["gate"].issue(TaskSpec(task="code", action=Action(kind="execute_code", code=code),
                                              parameters=[]), scope=DEVICE).token
    mismatch = with_fake(counting_handler(0, 0), lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token=remote_code, host="web"))
    assert mismatch.refusal["reason"] == "mismatch" and host["gate"].peek(remote_code).used_at is None
    ran = with_fake(counting_handler(0, 0), lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token=remote_code,
        host="web", scope=DEVICE))
    assert ran.success is True and host["ledger"].get(ran.evidence_id)["scope"] == DEVICE
    # the host bypass has no token to bind, but the line still says where it ran
    bypassed = with_fake(counting_handler(0, 0), lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token="", host="web",
        scope=DEVICE, env={"REVIT_BRIDGE_ALLOW_UNCONFIRMED": "1"}))
    assert bypassed.success is True
    assert host["ledger"].get(bypassed.evidence_id)["scope"] == DEVICE
    assert host["ledger"].get(bypassed.evidence_id)["confirmed_by"] == "host_bypass"


def test_revalidate_refuses_a_record_from_another_scope(host):
    spec = TaskSpec(task="wall", action=Action(kind="run_tool", tool="create_wall"),
                    parameters=[ParamBinding(name=k, value=v, unit="mm" if isinstance(v, (int, float)) else None,
                                             source=Source.answer, evidence=f"q_{k}") for k, v in WALL.items()])
    token = host["gate"].issue(spec, scope=DEVICE).token

    async def scenario(client, fake):
        run = await run_pack(client=client, name="create_wall", params=dict(WALL), token=token, host="web",
                             scope=DEVICE, **host)
        assert run.success is True
        same = await revalidate(store=host["store"], ledger=host["ledger"], client=client,
                                evidence_id=run.evidence_id, scope=DEVICE)
        other = await revalidate(store=host["store"], ledger=host["ledger"], client=client,
                                 evidence_id=run.evidence_id, scope="dev_zzzzzzzzzzzz")
        local = await revalidate(store=host["store"], ledger=host["ledger"], client=client,
                                 evidence_id=run.evidence_id, scope="local")
        admin = await revalidate(store=host["store"], ledger=host["ledger"], client=client,
                                 evidence_id=run.evidence_id)                       # no scope: any record
        unknown = await revalidate(store=host["store"], ledger=host["ledger"], client=client,
                                   evidence_id="ev_20000101T000000_ffffff", scope=DEVICE)
        return run, same, other, local, admin, unknown

    run, same, other, local, admin, unknown = with_fake(counting_handler(1, 2), scenario)
    assert same["passed"] is True and same["evidence_id"] == run.evidence_id
    assert other == {"error": "scope_mismatch", "evidence_id": run.evidence_id}
    assert local == {"error": "scope_mismatch", "evidence_id": run.evidence_id}
    assert admin["passed"] is True
    assert unknown == {"error": "unknown_evidence", "evidence_id": "ev_20000101T000000_ffffff"}


# -- the document of a ledger line carries the snapshot fingerprint -----------------------------------

def test_the_execution_records_the_fingerprint_get_project_snapshot_reports(host):
    code = "return 1;"
    token = code_token(host["gate"], code)

    async def scenario(client, fake):
        ran = await run_code(gate=host["gate"], ledger=host["ledger"], client=client, code=code, parameters=None,
                             token=token, host="web")
        codes = [req["params"]["code"] for req in fake.requests]
        return ran, await take_snapshot(client), codes

    ran, snapshot, codes = with_fake(counting_handler(0, 0), scenario)
    assert ran.success is True and ran.warnings == []
    record = host["ledger"].get(ran.evidence_id)
    assert record["document"] == PROJECT1 == {"title": "Project1", "revit_version": "2026",
                                              "fingerprint": snapshot.fingerprint}
    assert codes[1:] == [LEVELS_CODE, code]                    # one more read-only round trip, before the code


def test_a_failed_levels_read_leaves_the_fingerprint_null_and_the_execution_runs(host):
    counting = counting_handler(0, 0)

    def levels_fail(request):
        if request["method"] == "send_code_to_revit" and request["params"]["code"] == LEVELS_CODE:
            return FakeRevit.code_result(request["id"], None, success=False, error="no levels today")
        return counting(request)

    code = "return 1;"
    ran = with_fake(levels_fail, lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None,
        token=code_token(host["gate"], code), host="web"))
    assert ran.success is True and ran.error is None
    assert ran.warnings == ["document: fingerprint skipped: RevitQueryError: no levels today"]
    record = host["ledger"].get(ran.evidence_id)
    assert record["document"] == {"title": "Project1", "revit_version": "2026", "fingerprint": None}
    assert record["warnings"] == ran.warnings and record["success"] is True

    # a document the probe cannot name gets no fingerprint and no levels read at all
    async def unnamed(client, fake):
        out = await run_code(gate=host["gate"], ledger=host["ledger"], client=client, code=code, parameters=None,
                             token=code_token(host["gate"], code), host="web")
        return out, [req["params"]["code"] for req in fake.requests]

    out, codes = with_fake(FakeRevit.default_handler, unnamed)
    assert out.success is True and LEVELS_CODE not in codes
    assert host["ledger"].get(out.evidence_id)["document"] == {"title": None, "revit_version": None,
                                                              "fingerprint": None}


def test_a_snapshot_that_could_not_read_the_levels_gives_no_fingerprint():
    from revit_bridge.execution import snapshot_document
    from tests.test_spec import snapshot

    assert snapshot_document(snapshot()) == {"title": "Project1", "revit_version": "2026", "fingerprint": "abc"}
    for warning in ("levels: no view", "document: no document", "snapshot code failed: CS0103",
                    "snapshot: unparseable result (empty object)"):
        assert snapshot_document(snapshot(warnings=[warning]))["fingerprint"] is None, warning
    assert snapshot_document(snapshot(warnings=["links: no permission"]))["fingerprint"] == "abc"


# -- phase 7: ad-hoc code asks the designer on the device; packs, probes and reads do not ----------

def _confirm_fields(fake: FakeRevit) -> list:
    return [req["params"].get("confirm") for req in fake.requests if req["method"] == "send_code_to_revit"]


def test_run_code_carries_confirm_and_run_pack_does_not(host):
    code = "var a = 1;\nreturn a;"
    spec = TaskSpec(task="two lines", action=Action(kind="execute_code", code=code, code_parameters=[7]),
                    parameters=[])
    token = host["gate"].issue(spec).token
    assert host["gate"].peek(token).card == spec.card()

    async def scenario(client, fake):
        assert await client.ping() is True                                   # a probe
        ran = await run_code(gate=host["gate"], ledger=host["ledger"], client=client, code=code, parameters=[7],
                             token=token, host="web")
        confirms = _confirm_fields(fake)
        assert ran.success is True
        # the ping, the document probe and its levels read carry nothing; the execution carries the card
        assert confirms[:-1] == [None, None, None] and fake.requests[-1]["params"]["code"] == code
        assert confirms[-1] == {"kind": "execute_code", "title": "revit-bridge", "message": spec.card()}
        assert fake.requests[-1]["params"]["parameters"] == [7]
        assert spec.card().startswith("Task: two lines\nCode: execute_code (2 lines)")
        fake.requests.clear()
        fake.handler = counting_handler(1, 2)                                # a fresh count for the pack
        # a capability pack: snapshot, count probes and the execution - none asks the device
        wall = wall_token(host["gate"])
        pack = await run_pack(client=client, name="create_wall", params=dict(WALL), token=wall, host="web", **host)
        assert pack.success is True
        assert len(fake.requests) >= 3 and all(c is None for c in _confirm_fields(fake))
        fake.requests.clear()
        # the host bypass has no card: the code head is the message
        long_code = "return 1; // " + "x" * 400
        bypassed = await run_code(gate=host["gate"], ledger=host["ledger"], client=client, code=long_code,
                                  parameters=None, token="", host="web", env={"REVIT_BRIDGE_ALLOW_UNCONFIRMED": "1"})
        assert bypassed.success is True
        assert _confirm_fields(fake)[-1] == {"kind": "execute_code", "title": "revit-bridge",
                                            "message": long_code[:200]}
        return ran

    with_fake(counting_handler(1, 2), scenario)


def test_a_no_on_the_device_is_declined_on_device_with_the_token_consumed(host):
    code = "return 1;"
    token = code_token(host["gate"], code)
    counting = counting_handler(0, 0)

    def declines(request):
        if request["method"] == "send_code_to_revit" and request["params"].get("confirm"):
            return FakeRevit.error(request["id"], -32001, "declined on device")
        return counting(request)

    result = with_fake(declines, lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token=token, host="web"))
    assert result.success is False and result.error == "declined_on_device" and result.result is None
    assert result.refusal is None and result.evidence_id
    record = host["ledger"].get(result.evidence_id)
    assert record["success"] is False and record["error"] == "declined_on_device"
    assert record["action"] == "execute_code" and record["token_prefix"] == token[:6]
    assert host["gate"].peek(token).used_at                          # the designer confirmed; the device said no
    again = with_fake(declines, lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None, token=token, host="web"))
    assert again.error == "confirmation_invalid" and again.refusal["reason"] == "used"

    # any other add-in error keeps its message
    def fails(request):
        if request["method"] == "send_code_to_revit" and request["params"].get("confirm"):
            return FakeRevit.error(request["id"], -32603, "compile error CS1002")
        return counting(request)

    failed = with_fake(fails, lambda c, f: run_code(
        gate=host["gate"], ledger=host["ledger"], client=c, code=code, parameters=None,
        token=code_token(host["gate"], code), host="web"))
    assert failed.success is False and failed.error == "compile error CS1002"


def test_a_request_with_confirm_waits_for_the_designer():
    """The one request that carries ``confirm`` waits max(REVIT_BRIDGE_TIMEOUT, 180) s."""
    from revit_bridge.revit.client import CONFIRM_TIMEOUT_SECONDS, DECLINED_ON_DEVICE, RevitResponse

    assert CONFIRM_TIMEOUT_SECONDS == 180 and DECLINED_ON_DEVICE == -32001
    seen = []

    async def scenario(timeout: float):
        client = RevitClient(host="127.0.0.1", port=1, timeout=timeout)

        async def fake_send_command(method, params=None, timeout=None):
            seen.append((method, params, timeout))
            return RevitResponse(success=True, result={"success": True, "result": "1"})

        client.send_command = fake_send_command
        await client.send_code("return 1;")
        await client.send_code("return 1;", [1], confirm={"kind": "execute_code", "title": "t", "message": "m"})

    asyncio.run(scenario(2))
    asyncio.run(scenario(300))
    plain, confirmed, plain_long, confirmed_long = seen
    assert plain == ("send_code_to_revit", {"code": "return 1;", "parameters": []}, None)
    assert confirmed == ("send_code_to_revit", {"code": "return 1;", "parameters": [1],
                                                "confirm": {"kind": "execute_code", "title": "t", "message": "m"}}, 180)
    assert plain_long[2] is None and confirmed_long[2] == 300


def test_the_client_reports_the_json_rpc_error_code():
    async def scenario():
        def handler(request):
            rid = request["id"]
            if request["params"].get("code") == "declined":
                return FakeRevit.error(rid, -32001, "declined on device")
            if request["params"].get("code") == "failed":
                return FakeRevit.code_result(rid, None, success=False, error="boom")
            return FakeRevit.default_handler(request)

        async with FakeRevit(handler) as fake:
            client = RevitClient(host="127.0.0.1", port=fake.port, timeout=2)
            try:
                ok = await client.send_code("return document.Title;")
                declined = await client.send_code("declined", confirm={"kind": "execute_code", "title": "t", "message": "m"})
                failed = await client.send_code("failed")
                unknown = await client.send_command("no_such_method")
                return ok, declined, failed, unknown
            finally:
                await client.disconnect()

    ok, declined, failed, unknown = asyncio.run(scenario())
    assert ok.success is True and ok.error_code is None
    assert declined.success is False and declined.error == "declined on device" and declined.error_code == -32001
    assert failed.success is False and failed.error == "boom" and failed.error_code is None
    assert unknown.success is False and unknown.error_code == -32601


# -- a pack's refusal ----------------------------------------------------------------------------

FAILED = FakeRevit.THROWN_PREFIX                     # the add-in's prefix for a snippet that threw


@pytest.mark.parametrize("error, expected", [
    # add-in 0.3.0 and later: the full type name
    (FAILED + "System.InvalidOperationException: REFUSED: Nothing is selected.", "Nothing is selected."),
    # earlier add-ins: the short type name
    (FAILED + "InvalidOperationException: REFUSED: Nothing is selected.", "Nothing is selected."),
    # an inner exception after the refusal is not part of the designer's text
    (FAILED + "System.InvalidOperationException: REFUSED: Nothing is selected. ---> System.Exception: x",
     "Nothing is selected."),
    ("System.InvalidOperationException: REFUSED: two\nlines", "two\nlines"),
])
def test_refusal_message_reads_the_thrown_exceptions_own_message(error, expected):
    assert REFUSAL_MARKER == "REFUSED: "
    assert refusal_message(error) == expected


@pytest.mark.parametrize("error", [
    None, "", FAILED + "System.InvalidOperationException: Sequence contains no elements",
    FAILED + "System.InvalidOperationException: Sequence contains no elements REFUSED: x",      # in the middle
    FAILED + "System.ArgumentException: REFUSED: x",                                             # another type
    FAILED + "Autodesk.Revit.Exceptions.InvalidOperationException: REFUSED: x",                  # Revit's own type
    FAILED + "System.Exception: outer ---> System.InvalidOperationException: REFUSED: x",       # on an inner one
    FAILED + "System.InvalidOperationException: refused: x",                                    # the marker is exact
    FAILED + "System.InvalidOperationException: REFUSED:",                                      # no text after it
    "\u6267\u884c\u5931\u8d25: \u4ee3\u7801\u7f16\u8bd1\u9519\u8bef:\nLine 1: REFUSED: x",       # a compile error
])
def test_anything_else_is_not_a_refusal(error):
    assert refusal_message(error) is None


def test_refused_is_in_the_result_only_when_true():
    plain = ExecutionResult(success=False, tool="t", error="boom")
    assert "refused" not in plain.model_dump() and '"refused"' not in plain.model_dump_json()
    refused = ExecutionResult(success=False, tool="t", error="input", refused=True)
    assert refused.model_dump()["refused"] is True and '"refused":true' in refused.model_dump_json()


@pytest.mark.parametrize("error, expected", [
    # a pre-0.3.0 add-in named the reflection wrapper's inner exception - the snippet's own - by short type
    (FAILED + "InvalidOperationException: REFUSED: Pick a wall from the list.", "Pick a wall from the list."),
    # an arrow in the designer's own text stays; only an inner-exception separator is cut
    (FAILED + 'System.InvalidOperationException: REFUSED: A level named "A ---> B" already exists.',
     'A level named "A ---> B" already exists.'),
    (FAILED + "System.InvalidOperationException: REFUSED: a ---> b: c", "a ---> b: c"),
    (FAILED + "System.InvalidOperationException: REFUSED: a ---> Autodesk.Revit.Exceptions.ArgumentException: in",
     "a"),
])
def test_refusal_message_keeps_the_designers_text_whole(error, expected):
    assert refusal_message(error) == expected


@pytest.mark.parametrize("error", [
    FAILED + "ArgumentException: REFUSED: x",                   # pre-0.3.0 shape, another type
    FAILED + "TargetInvocationException: REFUSED: x",           # the wrapper itself, never the snippet's
])
def test_pre_0_3_shapes_of_other_exceptions_are_not_refusals(error):
    assert refusal_message(error) is None


def test_the_ledger_keeps_refused_only_when_it_is_exactly_true(tmp_path):
    ledger = Ledger(tmp_path / "evidence")
    written = [(value, ledger.append({"action": "run_tool", "tool": "t", "refused": value}))
               for value in (True, 1, "true", False, None)]
    for value, evidence_id in written:
        line = ledger.get(evidence_id)
        if value is True:
            assert line["refused"] is True and list(line) == list(RECORD_FIELDS) + ["refused"]
        else:
            assert "refused" not in line and list(line) == list(RECORD_FIELDS), value


def test_a_refused_record_is_not_executed_for_revalidate_and_verify(tmp_path, host):
    refused = host["ledger"].append({"action": "run_tool", "tool": "create_wall", "success": False, "params": WALL,
                                     "error": "Pick a level.", "refused": True})
    failed = host["ledger"].append({"action": "run_tool", "tool": "create_wall", "success": False, "params": WALL,
                                    "error": "boom"})

    async def scenario():
        return (await revalidate(store=host["store"], ledger=host["ledger"], client=None, evidence_id=refused),
                await verify(VerificationStore(tmp_path / "plans"), host["ledger"], None, refused, "v_0123456789abcdef"),
                await revalidate(store=host["store"], ledger=host["ledger"], client=None, evidence_id=failed))

    again, checked, other = asyncio.run(scenario())
    assert again == {"error": "not_executed", "evidence_id": refused,
                     "message": "the pack refused the input; nothing was kept"}
    assert checked["error"] == "not_executed" and checked["verified"] is False
    # an ordinary failure is re-checked as before (here: no count was sampled, so the assertion fails)
    assert "error" not in other and other["validator"] == "count_delta" and other["passed"] is False
