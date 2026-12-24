"""The assistant as a small web service with a chat page.

    python -m uvicorn app.server:app          then open http://127.0.0.1:8000

MODEL_NAME chooses the model, MODEL_URL the model server. The default is Ollama.
"""
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from assistant.assistant import Assistant
from assistant.client import ModelClient, ModelError

PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Camera assistant</title><style>
body{font:17px/1.5 system-ui,sans-serif;max-width:640px;margin:3rem auto;padding:0 1rem;color:#1c2530}
input{font:inherit;width:100%;box-sizing:border-box;padding:.6rem;border:1px solid #8a97a5;border-radius:4px}
button{font:inherit;margin-top:.6rem;padding:.5rem 1.2rem;border:0;border-radius:4px;background:#174a7c;color:#fff}
button:disabled{background:#8a97a5}#answer{margin-top:1.5rem;white-space:pre-wrap}#sources{color:#55616e}
</style><h1>Camera assistant</h1>
<form id="form"><label for="question">Your question about the Norvek C20</label>
<input id="question" maxlength="500" required autocomplete="off"><button id="send">Ask</button></form>
<p id="answer" role="status"></p><p id="sources"></p><script>
const get = id => document.getElementById(id)
get("form").addEventListener("submit", async event => {
  event.preventDefault()
  get("send").disabled = true; get("answer").textContent = "Searching the manual..."; get("sources").textContent = ""
  try {
    const reply = await fetch("/ask", {method: "POST", headers: {"Content-Type": "application/json"},
                                       body: JSON.stringify({question: get("question").value})})
    if (!reply.ok) throw new Error()
    const data = await reply.json()
    get("answer").textContent = data.answer          // textContent: code in an answer is shown, never run
    if (data.sections.length) get("sources").textContent = "Manual sections: " + data.sections.join(", ")
  } catch { get("answer").textContent = "The assistant is not available. Please try again later." }
  get("send").disabled = false
})</script></html>"""


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=500, pattern=r"\S")


def create_app(model):
    app, assistant = FastAPI(title="Camera assistant"), Assistant(model)

    @app.get("/", response_class=HTMLResponse)
    def page():
        return PAGE

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/ask")
    def ask(body: Question):
        try:
            reply = assistant.ask(body.question)
        except ModelError:
            raise HTTPException(503, "The language model is not available.") from None
        return {"answer": reply.text, "sections": reply.sections}

    return app


app = create_app(ModelClient(os.environ.get("MODEL_NAME", "qwen2.5:1.5b")))
