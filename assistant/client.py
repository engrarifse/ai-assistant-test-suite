"""Talks to a language model over HTTP.

Works with every server that offers the OpenAI chat format, for example Ollama
on your own computer. No API key and no extra package are needed.
"""
import json
import os
import urllib.error
import urllib.request

DEFAULT_URL = "http://localhost:11434/v1"  # Ollama


class ModelError(RuntimeError):
    pass


class ModelClient:
    def __init__(self, model, url=None, timeout=180, max_tokens=200):
        self.model, self.timeout, self.max_tokens = model, timeout, max_tokens
        self.url = (url or os.environ.get("MODEL_URL") or DEFAULT_URL).rstrip("/")

    def __call__(self, system, user, seed=1):
        body = {"model": self.model, "temperature": 0.2, "seed": seed, "max_tokens": self.max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        headers = {"Content-Type": "application/json"}
        if os.environ.get("MODEL_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["MODEL_API_KEY"]
        request = urllib.request.Request(self.url + "/chat/completions", json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as reply:
                return json.load(reply)["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as error:
            raise ModelError(f"The server answered {error.code}: {error.read().decode(errors='replace')[:300]}") from None
        except (urllib.error.URLError, TimeoutError) as error:
            raise ModelError(f"No answer from {self.url} ({error}). Is Ollama running?") from None
