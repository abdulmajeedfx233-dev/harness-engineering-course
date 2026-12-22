"""An answer that fills in a form. Level 3's validate checks the shape; we add the values."""
import json
from collections import namedtuple

from agent.tools.precise import form
from agent.tools.validate import validate
from agent.workflows.step import ask_once

Answer = namedtuple("Answer", "ok data problems calls")
REPAIR = "[harness] Your last answer did not fit the form: "
NOT_JSON = "the answer is not JSON: send only the form, with no words around it"
NOT_FORM = "the answer must be a JSON object, one box for each name on the form"


class Shape:
    """boxes: name -> Level 3 box. allowed: name -> values. blank: boxes that may be null."""

    def __init__(self, boxes, allowed=None, blank=()):
        self.boxes, self.allowed, self.blank = boxes, allowed or {}, tuple(blank)

    def describe(self):
        """The form in words, for the prompt."""
        rows = [f'"{name}" ({box["type"]}): {box["description"]}'
                for name, box in self.boxes.items()]
        return "Answer with only this form, as JSON, nothing around it:\n" + "\n".join(rows)

    def problems(self, text):
        """(data, [problems]). No problems: the answer fits the form."""
        try:
            data = json.loads(text)
        except ValueError:
            return None, [NOT_JSON]
        if not isinstance(data, dict):
            return data, [NOT_FORM]
        nulls = {name for name in self.blank if name in data and data[name] is None}
        left = {name: value for name, value in data.items() if name not in nulls}
        needed = [name for name in self.boxes if name not in nulls]
        return data, validate(left, form(self.boxes, needed)) + self.off_list(left)

    def off_list(self, data):
        """The values that are not on the allowed list."""
        return [f"field '{name}' is '{data[name]}', not one of: " + ", ".join(ok)
                for name, ok in self.allowed.items() if name in data and data[name] not in ok]


def ask_for(model, prompt, shape, repairs=1, meter=None):
    """Ask for a form. A wrong answer goes back once, with the problem line as evidence."""
    asked = prompt + "\n\n" + shape.describe()
    calls = 0
    while True:
        data, problems = shape.problems(ask_once(model, asked, meter))
        calls += 1
        if not problems:
            return Answer(True, data, [], calls)
        if calls > repairs:                          # give up, and say so
            return Answer(False, data, problems, calls)
        asked = prompt + "\n\n" + REPAIR + "; ".join(problems) + ".\n" + shape.describe()
