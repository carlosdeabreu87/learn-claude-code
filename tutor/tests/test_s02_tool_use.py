"""s02 Tool Use: "Add a tool, add just one handler".

Pins: the five tool schemas, the TOOL_FUNCTION_MAPPING dispatch map (learner's name for TOOL_HANDLERS), the file handlers'
behaviour, and that the loop answers every tool_use, unknown or not.
No WORKDIR / safe_path (learner's decision, 2026-12-02): paths are relative to the
current directory, so the tests chdir into a temp folder.
Handlers are called through TOOL_FUNCTION_MAPPING[name](**kwargs) exactly as the loop would,
so the kwarg names below ARE the schema property names.
"""
import inspect

import pytest

import my_harness.agent as agent
from fake_client import FakeClient, response, text, tool_use

TOOL_NAMES = {"run_command", "read_file", "write_file", "edit_file", "glob_pattern"}  # learner's names, 2026-12-02


@pytest.fixture
def work(tmp_path, monkeypatch):
    """Run each test inside a throwaway folder, so relative paths land there."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def call(name, **kwargs):
    return agent.TOOL_FUNCTION_MAPPING[name](**kwargs)


# --- the two tables agree -----------------------------------------------------

def test_tools_declares_the_five_tools():
    assert {t["name"] for t in agent.TOOLS} == TOOL_NAMES


def test_dispatch_map_has_a_handler_for_every_tool():
    assert set(agent.TOOL_FUNCTION_MAPPING) == {t["name"] for t in agent.TOOLS}
    assert all(callable(h) for h in agent.TOOL_FUNCTION_MAPPING.values())


def test_schema_properties_match_handler_parameters():
    """Invariant 2: handler(**block.input) only works if the names line up."""
    for tool in agent.TOOLS:
        schema = tool["input_schema"]
        params = inspect.signature(agent.TOOL_FUNCTION_MAPPING[tool["name"]]).parameters
        assert set(schema["properties"]) == set(params), tool["name"]
        assert set(schema["required"]) <= set(schema["properties"]), tool["name"]


def test_schema_property_names():
    props = {t["name"]: set(t["input_schema"]["properties"]) for t in agent.TOOLS}
    assert props == {
        "run_command": {"command"},
        "read_file": {"file_path"},  # no limit (learner's decision, 2026-12-02)
        "write_file": {"file_path", "content"},
        "edit_file": {"file_path", "old_content", "new_content"},
        "glob_pattern": {"pattern"},
    }


# --- read_file ------------------------------------------------------------------

def test_read_file_returns_contents(work):
    (work / "a.txt").write_text("hello\nworld\n")
    out = call("read_file", file_path="a.txt")
    assert "hello" in out and "world" in out


def test_read_file_missing_file_is_an_error_string(work):
    out = call("read_file", file_path="nope.txt")
    assert isinstance(out, str) and out.startswith("Error")


# --- write_file -----------------------------------------------------------------

def test_write_file_creates_file(work):
    # no parent-dir creation (learner's decision, 2026-12-02)
    out = call("write_file", file_path="new.py", content="print(1)")
    assert isinstance(out, str) and not out.startswith("Error")
    assert (work / "new.py").read_text() == "print(1)"


def test_write_file_overwrites(work):
    (work / "a.txt").write_text("old")
    call("write_file", file_path="a.txt", content="new")
    assert (work / "a.txt").read_text() == "new"


# --- edit_file ------------------------------------------------------------------

def test_edit_file_replaces_first_occurrence_only(work):
    (work / "a.txt").write_text("x = 1\nx = 1\n")
    out = call("edit_file", file_path="a.txt", old_content="x = 1", new_content="x = 2")
    assert not out.startswith("Error")
    assert (work / "a.txt").read_text() == "x = 2\nx = 1\n"


def test_edit_file_missing_text_is_an_error_and_leaves_file_alone(work):
    (work / "a.txt").write_text("abc")
    out = call("edit_file", file_path="a.txt", old_content="zzz", new_content="y")
    assert out.startswith("Error")
    assert (work / "a.txt").read_text() == "abc"


# --- glob -----------------------------------------------------------------------

def test_glob_finds_nested_files(work):
    (work / "a.txt").write_text("")
    (work / "sub").mkdir()
    (work / "sub" / "b.txt").write_text("")
    (work / "c.py").write_text("")
    out = call("glob_pattern", pattern="**/*.txt")
    assert isinstance(out, str)
    assert "a.txt" in out and "b.txt" in out
    assert "c.py" not in out


def test_glob_no_matches_is_still_a_string(work):
    out = call("glob_pattern", pattern="*.nothing")
    assert isinstance(out, str)


# --- the loop dispatches by name ------------------------------------------------

def test_loop_dispatches_tool_use_by_name(work):
    (work / "a.txt").write_text("from the file")
    read = tool_use("read_file", file_path="a.txt")
    client = FakeClient([response(read), response(text("done"))])
    messages = [{"role": "user", "content": "read a.txt"}]

    agent.agent_loop(messages, client, model="m")

    [result] = messages[2]["content"]
    assert result["type"] == "tool_result"
    assert result["tool_use_id"] == read.id
    assert "from the file" in result["content"]


def test_unknown_tool_still_gets_a_result_and_loop_continues(work):
    bad = tool_use("teleport", where="mars")
    client = FakeClient([response(bad), response(text("ok, no teleport"))])
    messages = [{"role": "user", "content": "go"}]

    agent.agent_loop(messages, client, model="m")

    assert len(client.calls) == 2, "the loop must call the model again, not crash"
    [result] = messages[2]["content"]
    assert result["tool_use_id"] == bad.id
    assert isinstance(result["content"], str) and "teleport" in result["content"]


def test_mixed_tool_calls_answered_in_order(work):
    a = tool_use("write_file", file_path="n.txt", content="42")
    b = tool_use("read_file", file_path="n.txt")
    c = tool_use("run_command", command="echo hi")
    client = FakeClient([response(a, b, c), response(text("done"))])
    messages = [{"role": "user", "content": "go"}]

    agent.agent_loop(messages, client, model="m")

    results = messages[2]["content"]
    assert [r["tool_use_id"] for r in results] == [a.id, b.id, c.id]
    assert "42" in results[1]["content"]  # b ran after a
    assert results[2]["content"] == "hi"
