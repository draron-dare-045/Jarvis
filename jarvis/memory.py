"""Long-term memory: facts about you, notes, todos, and recent conversation.

Stored as one JSON file so you can open it and see exactly what Jarvis knows.
"""
import json
import threading
from datetime import datetime
from pathlib import Path

from . import config

_EMPTY = {"facts": [], "notes": [], "todos": [], "history": []}
MAX_HISTORY = 40  # messages kept for conversation context


class Memory:
    def __init__(self, path: Path | None = None):
        self.path = Path(path or config.DATA_DIR / "memory.json")
        self._lock = threading.Lock()
        self.data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                return {**{k: list(v) for k, v in _EMPTY.items()}, **data}
            except json.JSONDecodeError:
                pass
        return {k: list(v) for k, v in _EMPTY.items()}

    def save(self) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
            tmp.replace(self.path)

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    # facts -----------------------------------------------------------
    def remember(self, fact: str) -> str:
        fact = fact.strip()
        if fact and fact not in [f["text"] for f in self.data["facts"]]:
            self.data["facts"].append({"text": fact, "at": self._now()})
            self.save()
        return f"Noted: {fact}"

    def forget(self, query: str) -> str:
        before = len(self.data["facts"])
        q = query.lower()
        self.data["facts"] = [f for f in self.data["facts"] if q not in f["text"].lower()]
        removed = before - len(self.data["facts"])
        self.save()
        return f"Forgot {removed} fact(s) matching '{query}'."

    def facts(self) -> list[str]:
        return [f["text"] for f in self.data["facts"]]

    # notes -----------------------------------------------------------
    def add_note(self, text: str) -> str:
        self.data["notes"].append({"text": text.strip(), "at": self._now()})
        self.save()
        return "Note saved."

    def search_notes(self, query: str = "") -> list[dict]:
        q = query.lower()
        return [n for n in self.data["notes"] if q in n["text"].lower()]

    # todos -----------------------------------------------------------
    def add_todo(self, task: str, due: str = "") -> str:
        next_id = max([t["id"] for t in self.data["todos"]], default=0) + 1
        self.data["todos"].append(
            {"id": next_id, "task": task.strip(), "due": due, "done": False, "at": self._now()}
        )
        self.save()
        return f"Added task #{next_id}: {task.strip()}" + (f" (due {due})" if due else "")

    def complete_todo(self, todo_id: int) -> str:
        for t in self.data["todos"]:
            if t["id"] == int(todo_id):
                t["done"] = True
                self.save()
                return f"Marked task #{todo_id} done: {t['task']}"
        return f"I couldn't find task #{todo_id}."

    def todos(self, include_done: bool = False) -> list[dict]:
        return [t for t in self.data["todos"] if include_done or not t["done"]]

    # conversation history -------------------------------------------
    def add_message(self, role: str, text: str) -> None:
        self.data["history"].append({"role": role, "text": text, "at": self._now()})
        self.data["history"] = self.data["history"][-MAX_HISTORY:]
        self.save()

    def history(self) -> list[dict]:
        return list(self.data["history"])

    def clear_history(self) -> None:
        self.data["history"] = []
        self.save()
