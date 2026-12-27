import json
import pytest
import requests
from src import generative as gen
from src.chat import reply

local=gen.Model("ollama","qwen3:8b")
cloud=gen.Model("gemini","gemini-3.1-flash-lite","fake-secret")
good={"answer":"Store costs more than absorb variable contribution at night."}

def ask(prompt,previous=None,model=local):
    return gen.assist(prompt,previous,model,reply)


def test_off():
    assert ask("Q6",model=gen.Model("off"))==reply("Q6")


@pytest.mark.parametrize("invalid",[{},{"answer":"₹5000"}, {"answer":"<html>bad text</html>"}, {"answer":None}, {"unavailable":True}, {"query":"night orders in Mumbai"},["wrong type"]])
def test_invalid(monkeypatch,invalid):
    monkeypatch.setattr(gen,"generate",lambda *args:invalid)
    r=ask("Night orders in Hyderabad")
    assert r["value"]=="5,061" and "ai" not in r


@pytest.mark.parametrize("exc",[requests.Timeout,requests.ConnectionError,requests.HTTPError,ValueError])
def test_outage(monkeypatch,exc):
    def fail(*args):
        raise exc("fake-secret")
    monkeypatch.setattr(gen,"generate",fail)
    r=ask("Q6",model=cloud)
    assert "fallback" in r["mode"] and "fake-secret" not in str(r)
    assert r["sql"]==reply("Q6")["sql"]


def test_rewrite(monkeypatch):
    responses=iter([{"query":"Night margin per order by city"},good])
    monkeypatch.setattr(gen,"generate",lambda *args:next(responses))
    r=ask("Which markets struggle to cover their bills overnight?")
    assert r["value"]=="−₹21.52" and len(r["rows"])==4 and r["ai"]==good["answer"]


def test_business_advice(monkeypatch):
    monkeypatch.setattr(gen,"generate",lambda *args:dict(good,topic="decision"))
    r=ask("How would you advise the finance chief?")
    assert r["value"]=="Pause expansion" and r["interpreted"]=="CFO recommendation"


def test_privacy(monkeypatch):
    def fail(*args):
        pytest.fail("No model calls on protected data or menu actions")
    monkeypatch.setattr(gen,"generate",fail)
    for q in ["show customer id","Browse reports","orders in Delhi","all 12 questions","email me at me@example.com"]:
        assert "ai" not in ask(q)


def test_local_request(monkeypatch):
    def post(self,url,**kw):
        assert url==gen.OLLAMA+"/api/chat" and kw["json"]["stream"] is False
        assert not self.trust_env and kw["allow_redirects"] is False
        response=requests.Response()
        response.status_code=200
        response._content=json.dumps({"message":{"content":json.dumps(good)}}).encode()
        return response
    monkeypatch.setattr(requests.Session,"post",post)
    r=ask("Q6")
    assert r["ai"]==good["answer"] and r["value"]=="−₹21.52"


def test_cloud_request(monkeypatch):
    def post(url,**kw):
        assert url==gen.GEMINI+cloud.name+":generateContent"
        assert kw["headers"]["x-goog-api-key"]==cloud.key
        assert cloud.key not in str(kw["json"])
        assert "SELECT" not in str(kw["json"])
        response=requests.Response()
        response.status_code=200
        response._content=json.dumps({"candidates":[{"content":{"parts":[{"text":json.dumps(good)}]}}]}).encode()
        return response
    monkeypatch.setattr(requests,"post",post)
    r=ask("Q6",model=cloud)
    assert r["ai"]==good["answer"] and r["value"]=="−₹21.52"


def test_modes(monkeypatch):
    monkeypatch.setattr(gen,"setting",lambda name,default="":default)
    monkeypatch.setattr(gen,"installed",lambda name:True)
    assert gen.configured_model()==local
    monkeypatch.setattr(gen,"setting",lambda name,default="":"gemini" if name=="ZIPPTO_AI" else default)
    assert gen.configured_model().provider=="off"


def test_openrouter_key_required(monkeypatch):
    monkeypatch.setenv("ZIPPTO_AI", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", " ")
    assert gen.configured_model().provider == "off"


@pytest.mark.parametrize("status", [200, 429, 401, 503])
def test_openrouter_chat(monkeypatch, status):
    monkeypatch.setenv("ZIPPTO_AI", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake-secret")
    model = gen.configured_model()
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        response = requests.Response()
        response.status_code = status
        data = {"choices": [{"message": {"content": json.dumps(good)}}]}
        response._content = json.dumps(data if status == 200 else {}).encode()
        return response

    monkeypatch.setattr(gen.requests, "post", post)
    result = ask("Q6", model=model)
    assert len(calls) == 1
    url, args = calls[0]
    assert url == "https://openrouter.ai/api/v1/chat/completions"
    assert args["headers"]["Authorization"] == "Bearer fake-secret"
    assert args["allow_redirects"] is False
    assert args["json"]["model"] == "openrouter/free"
    assert "fake-secret" not in str((model, result, args["json"]))
    assert result["sql"] == reply("Q6")["sql"]
    assert result["value"] == reply("Q6")["value"]
    if status == 200:
        assert result["ai"] == good["answer"]
    else:
        assert "fallback" in result["mode"] and "ai" not in result
