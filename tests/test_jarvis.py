import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from jarvis import server
from jarvis.brain import Brain
from jarvis.memory import Memory
from jarvis.tools import calculate


@pytest.fixture
def brain(tmp_path):
    return Brain(memory=Memory(tmp_path / "mem.json"), api_key="")


def test_calculator_is_safe():
    assert calculate("(12+3)*4/2") == "(12+3)*4/2 = 30"
    assert "couldn't" in calculate("__import__('os')")
    assert "couldn't" in calculate("1/0")


def test_memory_persists(tmp_path):
    m = Memory(tmp_path / "m.json")
    m.remember("I study computer science")
    m.add_todo("finish essay", "Friday")
    m2 = Memory(tmp_path / "m.json")
    assert m2.facts() == ["I study computer science"]
    assert m2.todos()[0]["task"] == "finish essay"


def test_offline_commands(brain):
    assert brain.mode == "offline"
    assert "Noted" in brain.respond("Remember that my favourite language is Python")["reply"]
    assert "Python" in brain.respond("what do you know about me?")["reply"]
    assert "#1" in brain.respond("remind me to revise linear algebra")["reply"]
    assert "linear algebra" in brain.respond("what are my tasks")["reply"]
    assert "done" in brain.respond("done 1")["reply"]
    assert "= 42" in brain.respond("what is 6*7")["reply"]
    r = brain.respond("search for python tutorials")
    assert r["actions"][0]["url"].startswith("https://www.google.com/search")
    assert "It's" in brain.respond("what time is it")["reply"]


def test_claude_tool_loop(brain, monkeypatch):
    brain.api_key = "test"
    calls = []
    replies = iter([
        {"stop_reason": "tool_use", "content": [
            {"type": "tool_use", "id": "t1", "name": "add_todo", "input": {"task": "gym"}}]},
        {"stop_reason": "end_turn", "content": [{"type": "text", "text": "Added gym."}]},
    ])
    monkeypatch.setattr(brain, "_post", lambda p: calls.append(p) or next(replies))
    assert brain.respond("add gym to my list")["reply"] == "Added gym."
    assert brain.memory.todos()[0]["task"] == "gym"
    assert calls[1]["messages"][-1]["content"][0]["type"] == "tool_result"


def test_claude_failure_falls_back(brain, monkeypatch):
    brain.api_key = "bad"
    monkeypatch.setattr(brain, "_post", lambda p: (_ for _ in ()).throw(RuntimeError("401")))
    assert "Offline mode" in brain.respond("hello")["reply"]


def test_server_endpoints(brain):
    server.brain = brain
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_port}"
    try:
        assert b"J.A.R.V.I.S." in urllib.request.urlopen(base + "/").read()
        req = urllib.request.Request(base + "/api/chat", data=json.dumps({"text": "hi"}).encode(),
                                     headers={"Content-Type": "application/json"})
        assert "Hello" in json.loads(urllib.request.urlopen(req).read())["reply"]
        state = json.loads(urllib.request.urlopen(base + "/api/state").read())
        assert state["mode"] == "offline" and len(state["history"]) == 2
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(base + "/../jarvis/config.py")
    finally:
        httpd.shutdown()
