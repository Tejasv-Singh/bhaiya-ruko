"""Stands in for Sarvam, so the tests are free. It "hears" whatever text it is told to."""
import base64
import json

import httpx

hears = {"text": "कबाड़ी वाला, रद्दी पेपर"}
calls = []
BEEP = base64.b64encode(b"ID3fake").decode()


def answer(request):
    path = request.url.path
    calls.append(path)
    if path.endswith("/speech-to-text"):
        return httpx.Response(200, json={"request_id": "x", "transcript": hears["text"], "language_code": "hi-IN"})
    if path.endswith("/text-to-speech"):
        return httpx.Response(200, json={"request_id": "x", "audios": [BEEP]})
    body = json.loads(request.content)
    if "asked0" in body.get("questions", {}):
        return httpx.Response(200, json={"id": "x", "model": "sarvam-prism", "object": "decision", "created": 0, "answers": {
            q: {"type": "noul", "noul": 0.1 if "Milk" in v["instructions"] else 0.95} for q, v in body["questions"].items()},
            "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}})
    if "questions" in body:
        text = body["state"]["heard_at_the_window"]
        calling = 0.05 if "था क्या" in text or "नहीं आई" in text else 0.97
        top = "sabzi" if "आलू" in text else "kabadi"
        options = list(body["questions"]["who"]["criteria"])
        chances = {k: 0.9 if k == top else 0.1 / (len(options) - 1) for k in options}
        return httpx.Response(200, json={"id": "x", "model": "sarvam-prism", "object": "decision", "created": 0, "answers": {
            "calling": {"type": "noul", "noul": calling},
            "who": {"type": "choice", "choice": top, "confidence": 0.9, "probabilities": chances}},
            "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}})
    said = body["messages"][-1]["content"]
    tasks = [] if "mom" in said else [{"who": "kabadi", "what": "Old newspapers", "means": "Kabadi brother, please wait! We have old newspapers.",
                                       "line": "कबाड़ी वाले भैया, रुकिए! पुराने अख़बार देने हैं!"},
                                      {"who": "doodh", "what": "Milk", "means": "Never asked for.", "line": "दूध वाले भैया, रुकिए! दूध चाहिए!"}]
    return httpx.Response(200, json={"id": "x", "object": "chat.completion", "created": 0, "model": "sarvam-105b", "choices": [
        {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps({"tasks": tasks})}}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})


def connection():
    return httpx.AsyncClient(transport=httpx.MockTransport(answer))
