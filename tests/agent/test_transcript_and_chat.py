from agent.chat import chat_turn, make_parser, run
from agent.messages import Conversation
from agent.model import ScriptedModel
from agent.transcript import Transcript


def test_transcript_only_appends(tmp_path):
    path = tmp_path / "log.jsonl"
    Transcript(path).log("request", {"n": 1})
    Transcript(path).log("reply", {"n": 2})   # a new object must not overwrite
    kinds = [r["kind"] for r in Transcript(path).read()]
    assert kinds == ["request", "reply"]


def test_chat_logs_each_request_and_reply(tmp_path):
    log = Transcript(tmp_path / "chat.jsonl")
    conv = Conversation(system="s")
    chat_turn(conv, ScriptedModel(["hello"]), "hi", transcript=log)
    records = log.read()
    assert [r["kind"] for r in records] == ["request", "reply"]
    assert records[1]["text"] == "hello"
    assert [m["role"] for m in conv.messages] == ["user", "assistant"]


def test_run_stops_cleanly_when_script_runs_out(tmp_path):
    args = make_parser().parse_args(["--transcript", str(tmp_path / "t.jsonl")])
    lines = iter(["one", "two"])
    out = []
    code = run(args, ScriptedModel(["only answer"]),
               input_fn=lambda _: next(lines), print_fn=out.append)
    assert code == 1
    assert out[-1].startswith("stopped: no answer prepared for call 2")
