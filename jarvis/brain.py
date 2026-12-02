"""The brain. Uses Claude when an API key is set; otherwise an offline mode that
handles common commands with simple pattern matching, so you can try it free."""
import json
import re
import urllib.error
import urllib.request

from . import config
from .memory import Memory
from .tools import build_tools, run_tool, calculate, get_time, system_status, web_search_link

API_URL = "https://api.anthropic.com/v1/messages"
MAX_TOOL_ROUNDS = 6

PERSONA = """You are J.A.R.V.I.S., the personal AI assistant of {name}.
Style: calm, witty, loyal, concise, like the assistant from Iron Man. Address the user as "{name}" or "sir" sparingly.
Replies are often spoken aloud, so keep them short (1-3 sentences) unless asked for detail, and avoid markdown tables.
{name} is a student working to become a software and AI engineer: when he asks about code or learning, be a sharp mentor.
Use your tools for time, maths, notes, to-dos and memory. When {name} shares something lasting about himself, save it with remember_fact.

What you know about {name}:
{facts}

Open to-dos:
{todos}
"""


class Brain:
    def __init__(self, memory: Memory | None = None, api_key: str | None = None):
        self.memory = memory or Memory()
        self.tools = build_tools(self.memory)
        self.api_key = config.ANTHROPIC_API_KEY if api_key is None else api_key

    @property
    def mode(self) -> str:
        return "claude" if self.api_key else "offline"

    # ------------------------------------------------------------------
    def respond(self, text: str) -> dict:
        """Returns {"reply": str, "actions": [..]} - actions are things the UI can do."""
        text = text.strip()
        if not text:
            return {"reply": "I'm listening.", "actions": []}
        self.memory.add_message("user", text)
        try:
            result = self._claude(text) if self.api_key else self._offline(text)
        except Exception as e:  # network/API trouble: fall back, never crash
            result = self._offline(text)
            result["reply"] = f"(Claude unavailable: {e}. Offline mode.) " + result["reply"]
        self.memory.add_message("assistant", result["reply"])
        return result

    # --- Claude -------------------------------------------------------
    def _system_prompt(self) -> str:
        facts = "\n".join(f"- {f}" for f in self.memory.facts()) or "- (nothing yet)"
        todos = "\n".join(f"- #{t['id']} {t['task']}" + (f" (due {t['due']})" if t["due"] else "")
                          for t in self.memory.todos()) or "- (none)"
        return PERSONA.format(name=config.USER_NAME, facts=facts, todos=todos) + "\n" + get_time()

    def _post(self, payload: dict) -> dict:
        req = urllib.request.Request(
            API_URL, data=json.dumps(payload).encode(), method="POST",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"API error {e.code}: {e.read().decode()[:200]}") from None

    def _claude(self, text: str) -> dict:
        # Rebuild recent conversation (history already includes this user turn).
        messages = []
        for m in self.memory.history()[-20:]:
            if messages and messages[-1]["role"] == m["role"]:
                messages[-1]["content"] += "\n" + m["text"]
            else:
                messages.append({"role": m["role"], "content": m["text"]})
        while messages and messages[0]["role"] != "user":
            messages.pop(0)

        tool_defs = [{"name": n, **schema} for n, (_, schema) in self.tools.items()]
        actions = []
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self._post({"model": config.MODEL, "max_tokens": 1024,
                               "system": self._system_prompt(),
                               "tools": tool_defs, "messages": messages})
            content = resp.get("content", [])
            if resp.get("stop_reason") != "tool_use":
                reply = "".join(b.get("text", "") for b in content if b.get("type") == "text")
                return {"reply": reply.strip() or "Done.", "actions": actions}
            messages.append({"role": "assistant", "content": content})
            results = []
            for block in content:
                if block.get("type") == "tool_use":
                    out = run_tool(self.tools, block["name"], block.get("input", {}))
                    if block["name"] == "web_search_link":
                        actions.append({"type": "open_url", "url": out})
                    results.append({"type": "tool_result", "tool_use_id": block["id"], "content": out})
            messages.append({"role": "user", "content": results})
        return {"reply": "That took more steps than I'm allowed. Try breaking it down.", "actions": actions}

    # --- Offline ------------------------------------------------------
    def _offline(self, text: str) -> dict:
        t = text.lower().strip().rstrip("?.!")
        m = self.memory
        name = config.USER_NAME

        if re.search(r"\b(hello|hi|hey|good (morning|afternoon|evening))\b", t) and len(t) < 40:
            return _r(f"Hello {name}. All systems online. How can I help?")
        if re.search(r"\b(time|date|day is it|today)\b", t) and "todo" not in t and "task" not in t:
            return _r(get_time())
        if mm := re.match(r"^(?:remember|note that|remember that)\s+(?:that\s+)?(.+)", text, re.I):
            return _r(m.remember(mm.group(1)))
        if mm := re.match(r"^forget\s+(?:about\s+)?(.+)", text, re.I):
            return _r(m.forget(mm.group(1)))
        if re.search(r"what do you (know|remember)", t):
            facts = m.facts()
            return _r("Here's what I know: " + "; ".join(facts) if facts else "I don't know much about you yet. Tell me: 'remember that ...'")
        if mm := re.match(r"^(?:add|new)\s+(?:a\s+)?(?:todo|task)[:\s]+(.+)", text, re.I) or \
                re.match(r"^remind me to\s+(.+)", text, re.I):
            return _r(m.add_todo(mm.group(1)))
        if mm := re.match(r"^(?:complete|done|finish(?:ed)?|tick)\s+(?:task|todo)?\s*#?(\d+)", t):
            return _r(m.complete_todo(int(mm.group(1))))
        if re.search(r"\b(todos?|to-dos?|tasks|to do list)\b", t):
            todos = m.todos()
            if not todos:
                return _r("Your to-do list is clear.")
            return _r("You have: " + "; ".join(f"#{x['id']} {x['task']}" for x in todos))
        if mm := re.match(r"^(?:take a )?note[:\s]+(.+)", text, re.I):
            return _r(m.add_note(mm.group(1)))
        if re.search(r"\b(my notes|show notes|list notes)\b", t):
            notes = m.search_notes()
            return _r("Your notes: " + "; ".join(n["text"] for n in notes) if notes else "No notes yet.")
        if mm := re.match(r"^(?:what is|what's|calculate|compute)\s+([\d\s\.\+\-\*/\(\)\^x%]+)$", t):
            return _r(calculate(mm.group(1).strip()))
        if re.fullmatch(r"[\d\s\.\+\-\*/\(\)\^%]+", t) and re.search(r"\d", t):
            return _r(calculate(t))
        if re.search(r"\b(status|system|diagnostics)\b", t):
            return _r(system_status())
        if mm := re.match(r"^(?:search(?: for)?|google|look up)\s+(.+)", text, re.I):
            url = web_search_link(mm.group(1))
            return {"reply": f"Searching the web for {mm.group(1)}.", "actions": [{"type": "open_url", "url": url}]}
        if re.search(r"\b(who are you|your name)\b", t):
            return _r("I am J.A.R.V.I.S., your personal assistant. Just A Rather Very Intelligent System.")
        if re.search(r"\b(help|what can you do)\b", t):
            return _r("Offline I can: tell the time, do maths, remember facts, keep notes and to-dos, "
                      "and search the web. Add an Anthropic API key and I can hold a real conversation.")
        if re.search(r"\b(thanks|thank you)\b", t):
            return _r(f"Always a pleasure, {name}.")
        return _r("I'm in offline mode, so that's beyond me for now. Add an Anthropic API key to "
                  "the .env file to unlock my full intelligence. Say 'help' to see what I can do offline.")


def _r(reply: str) -> dict:
    return {"reply": reply, "actions": []}
