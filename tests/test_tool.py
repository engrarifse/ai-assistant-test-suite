"""Client, command line and saved runs."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from assistant.assistant import SYSTEM, Assistant
from assistant.client import ModelClient, ModelError
from evaluation import __main__ as cli
from evaluation import report, runner
from conftest import PerfectModel


@pytest.fixture
def server():
    """A small web server that behaves like a model server."""
    class Handler(BaseHTTPRequestHandler):
        seen, status = [], 200

        def do_POST(self):
            Handler.seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps({"choices": [{"message": {"content": " 24 V \n"}}]}).encode()
            self.send_response(Handler.status)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    web = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    yield Handler, f"http://127.0.0.1:{web.server_port}/v1"
    web.shutdown()
    web.server_close()


def test_client_sends_question_and_rules(server):
    handler, url = server
    assert Assistant(ModelClient("test", url)).ask("What supply voltage does the camera need?").text == "24 V"
    system, user = handler.seen[0]["messages"]
    assert system["content"] == SYSTEM and "24 V DC" in user["content"]


def test_client_explains_server_errors(server):
    handler, url = server
    handler.status = 404
    with pytest.raises(ModelError, match="404"):
        ModelClient("missing", url)("system", "user")


def test_client_explains_missing_server():
    with pytest.raises(ModelError, match="Is Ollama running"):
        ModelClient("test", "http://127.0.0.1:1/v1", timeout=5)("system", "user")


def test_exit_code_and_report(tmp_path, monkeypatch, cases, limits):
    monkeypatch.setattr(runner, "ROOT", tmp_path)
    monkeypatch.setattr(cli, "REPORTS", tmp_path / "reports")
    answers = runner.collect(Assistant(PerfectModel(cases)), cases)
    assert cli.finish("good", {"model": "good", "answers": answers}, cases, limits) == 0
    answers["N01"]["answer"] = answers["N02"]["answer"] = "<b>99 euros</b>"
    assert cli.finish("bad", {"model": "bad", "answers": answers}, cases, limits) == 1
    page = (tmp_path / "reports" / "bad.html").read_text(encoding="utf-8")
    assert "No release" in page and "&lt;b&gt;99 euros" in page and "<b>99" not in page


def test_agreement_with_a_person():
    text = report.agreement({"a": True, "b": False, "c": True}, {"a": True, "b": True, "c": False})
    assert "Same verdict: 1 (33%)" in text and "too strict, you said correct: c" in text and "wrong: b" in text


@pytest.mark.parametrize("path", sorted(cli.RESULTS.glob("*.json")), ids=lambda p: p.stem)
def test_saved_run_fits_the_test_cases(path, cases):
    """If somebody changes a question, old answers must not be scored against it."""
    answers = json.loads(path.read_text(encoding="utf-8"))["answers"]
    assert {key: a["question"] for key, a in answers.items()} == {key: q for key, q, *_ in runner.plan(cases)}
