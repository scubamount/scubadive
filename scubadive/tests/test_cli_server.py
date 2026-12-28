import json
import threading
import urllib.request

import pytest

from scubadive.cli import main
from scubadive.config import Config, ModelSpec
from scubadive.server import make_server


def test_cli_platforms(capsys):
    assert main(["platforms"]) == 0
    out = capsys.readouterr().out
    assert "macos" in out and "detected:" in out


def test_cli_models(capsys, tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        'default_model = "local"\n'
        '[[models]]\nid = "local"\nprovider = "openai-compatible"\nmodel = "qwen"\n'
        'base_url = "http://localhost:11434/v1"\n'
    )
    assert main(["--config", str(cfg), "models"]) == 0
    out = capsys.readouterr().out
    assert "local" in out and "qwen" in out


@pytest.mark.parametrize(
    "document", [[], {"models": "local"}, {"models": [{"model": "local"}]}]
)
def test_cli_reports_malformed_model_configuration(tmp_path, capsys, document):
    cfg = tmp_path / "models.json"
    cfg.write_text(json.dumps(document))
    assert main(["--config", str(cfg), "models"]) == 1
    assert "model" in capsys.readouterr().err.lower()


def test_serve_reports_invalid_port(capsys):
    assert main(["serve", "--port", "65536"]) == 1
    assert "port" in capsys.readouterr().err.lower()


def test_serve_reports_the_bound_port(tmp_path, monkeypatch, capsys):
    from scubadive.server import EngineServer

    cfg = tmp_path / "config.toml"
    with make_server(Config(), port=0) as occupied:
        cfg.write_text(f"port = {occupied.server_port}")

        def check_address(server):
            address = capsys.readouterr().out
            assert server.server_port != 0
            assert f":{server.server_port} " in address

        monkeypatch.setattr(EngineServer, "serve_forever", check_address)
        assert main(["--config", str(cfg), "serve", "--port", "0"]) == 0


def test_cli_parse(capsys):
    rc = main(["parse", "move 10,20\nclick\nscroll -5"])
    assert rc == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 3
    assert json.loads(lines[0])["name"] == "move"


def test_cli_parse_literal_newlines(capsys):
    rc = main(["parse", "move 10,20\\nclick"])
    assert rc == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 2
    assert json.loads(lines[1])["name"] == "click"


def test_cli_parse_error(capsys):
    rc = main(["parse", "move 10,20\nnope"])
    assert rc == 1
    out = capsys.readouterr().out
    assert "move" in out


def test_cli_exec_memory(capsys):
    rc = main(["exec", "--platform", "memory", "move 10,10\nclick"])
    assert rc == 0
    assert "ok\tmove 10,10" in capsys.readouterr().out


def test_cli_prompt(capsys):
    rc = main(["prompt", "--width", "100", "--height", "50"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Start each command on its own line" in out
    assert "100 x 50" in out


def test_cli_run_echo(capsys, tmp_path):
    cfg = tmp_path / "config.toml"
    cfg.write_text(
        'default_model = "echo"\n'
        '[[models]]\nid = "echo"\nprovider = "echo"\n'
        '[models.extra]\nreply = "move 12,34\\nclick"\n'
    )
    rc = main(["--config", str(cfg), "run", "--platform", "memory", "do it"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "ok    move 12,34" in out
    assert "ok    click" in out


def _http(method, url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url, data=data, method=method, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read())


@pytest.fixture
def http_server():
    cfg = Config(
        default_model="echo",
        models=[
            ModelSpec(id="echo", provider="echo", extra={"reply": "move 5,5\nclick"})
        ],
    )
    httpd = make_server(cfg, host="127.0.0.1", port=0, platform_name="memory")
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    yield base
    httpd.shutdown()
    httpd.server_close()


def test_server_endpoints(http_server):
    status, health = _http("GET", http_server + "/health")
    assert status == 200 and health["ok"] and health["platform"] == "memory"
    status, models = _http("GET", http_server + "/v1/models")
    assert models["default"] == "echo"
    assert models["models"][0]["id"] == "echo"

    status, created = _http("POST", http_server + "/v1/session", {})
    assert status == 200 and created["id"]
    sid = created["id"]

    status, out = _http(
        "POST", f"{http_server}/v1/session/{sid}/input", {"text": "click"}
    )
    assert status == 200
    names = [r["commandType"] for r in out["results"]]
    assert names == ["move", "click"]

    status, events = _http("GET", f"{http_server}/v1/session/{sid}/events")
    types = [e["type"] for e in events["events"]]
    assert "computer.commands" in types and "computer.command.results" in types

    status, _ = _http("DELETE", f"{http_server}/v1/session/{sid}")
    assert status == 200
