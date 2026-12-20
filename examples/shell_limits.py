"""Four commands, four ways it could go wrong."""
from agent.schema import tool_call
from agent.tools.command import Command
from agent.tools.precise import precise_tools

tools = precise_tools(".")
tools.tools["run_command"].func = Command(".", timeout=5).run_command   # a short wait, for the demo
commands = [
    'python -c "print(6 * 7)"',
    'python -c "print(6 * seven)"',
    'python -c "input(\'Your name? \')"',
    'python -c "while True: pass"',
]
for command in commands:
    call = tool_call("call_1", "run_command", {"command": command})
    result = tools.dispatch(call, approve=lambda call: True)
    lines = result["content"].splitlines()
    print("$", command)
    print("  error:", result["is_error"], "|", lines[0], "|", lines[-1])
