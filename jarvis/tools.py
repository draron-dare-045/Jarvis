"""Tools Jarvis can use. Each tool is a plain Python function plus a JSON schema
so Claude knows when and how to call it. Add your own at the bottom of TOOLS."""
import ast
import json
import operator
import platform
import urllib.parse
from datetime import datetime

from .memory import Memory

# --- safe calculator (no eval) ---------------------------------------------
_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported expression")


def calculate(expression: str) -> str:
    expr = expression.replace("^", "**").replace("x", "*").replace("×", "*").replace("÷", "/")
    try:
        result = _eval(ast.parse(expr, mode="eval").body)
    except (ValueError, SyntaxError, ZeroDivisionError) as e:
        return f"I couldn't calculate that ({e})."
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"{expression} = {result}"


def get_time() -> str:
    now = datetime.now()
    return now.strftime("It's %H:%M on %A, %d %B %Y.")


def system_status() -> str:
    return (f"Running on {platform.system()} {platform.release()}, "
            f"Python {platform.python_version()}. All systems nominal.")


def web_search_link(query: str) -> str:
    """Returns a search link the browser UI can open (no API key needed)."""
    return "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)


def build_tools(memory: Memory) -> dict:
    """name -> (function, JSON schema). Bound to a memory instance."""
    return {
        "get_time": (lambda: get_time(), {
            "description": "Get the current local date and time.",
            "input_schema": {"type": "object", "properties": {}},
        }),
        "calculate": (lambda expression: calculate(expression), {
            "description": "Evaluate an arithmetic expression, e.g. '(12+3)*4/2'.",
            "input_schema": {"type": "object", "properties": {
                "expression": {"type": "string"}}, "required": ["expression"]},
        }),
        "remember_fact": (lambda fact: memory.remember(fact), {
            "description": "Save a lasting fact about the user (preferences, goals, people, schedule). "
                           "Use whenever the user tells you something worth remembering.",
            "input_schema": {"type": "object", "properties": {
                "fact": {"type": "string"}}, "required": ["fact"]},
        }),
        "forget_fact": (lambda query: memory.forget(query), {
            "description": "Delete remembered facts containing the given text.",
            "input_schema": {"type": "object", "properties": {
                "query": {"type": "string"}}, "required": ["query"]},
        }),
        "add_note": (lambda text: memory.add_note(text), {
            "description": "Save a note for the user.",
            "input_schema": {"type": "object", "properties": {
                "text": {"type": "string"}}, "required": ["text"]},
        }),
        "search_notes": (lambda query="": json.dumps(memory.search_notes(query)), {
            "description": "Find saved notes containing text (empty string lists all).",
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}},
        }),
        "add_todo": (lambda task, due="": memory.add_todo(task, due), {
            "description": "Add a task to the user's to-do list, with optional due date.",
            "input_schema": {"type": "object", "properties": {
                "task": {"type": "string"}, "due": {"type": "string"}}, "required": ["task"]},
        }),
        "list_todos": (lambda include_done=False: json.dumps(memory.todos(include_done)), {
            "description": "List the user's to-do items.",
            "input_schema": {"type": "object", "properties": {"include_done": {"type": "boolean"}}},
        }),
        "complete_todo": (lambda id: memory.complete_todo(id), {
            "description": "Mark a to-do item done by its id.",
            "input_schema": {"type": "object", "properties": {
                "id": {"type": "integer"}}, "required": ["id"]},
        }),
        "system_status": (lambda: system_status(), {
            "description": "Report the computer/system Jarvis is running on.",
            "input_schema": {"type": "object", "properties": {}},
        }),
        "web_search_link": (lambda query: web_search_link(query), {
            "description": "Make a web search link for the user to open. Use for questions "
                           "needing live info you don't know.",
            "input_schema": {"type": "object", "properties": {
                "query": {"type": "string"}}, "required": ["query"]},
        }),
    }


def run_tool(tools: dict, name: str, args: dict) -> str:
    if name not in tools:
        return f"Unknown tool: {name}"
    try:
        return str(tools[name][0](**(args or {})))
    except Exception as e:  # tool errors go back to the model, not crash the app
        return f"Tool {name} failed: {e}"
