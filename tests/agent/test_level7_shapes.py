"""Level 7: an answer that fills in a form. Level 3's validate does the checking."""
from agent.providers.scripted import ScriptedToolModel, answer
from agent.tools.precise import box
from agent.workflows.structured import REPAIR, Shape, ask_for

BOXES = {"label": box("One of: refunds, pricing"), "order": box("The order number"),
         "units": box("How many units", "integer")}
SHAPE = Shape(BOXES, allowed={"label": ["refunds", "pricing"]})
GOOD = '{"label": "refunds", "order": "1042", "units": 1}'


def problems(text, shape=SHAPE):
    return shape.problems(text)[1]


def test_a_good_answer_has_no_problems():
    data, found = SHAPE.problems(GOOD)
    assert found == [] and data["units"] == 1


def test_words_around_the_form_are_not_json():
    assert "not JSON" in problems("Sure! Here you go: " + GOOD)[0]


def test_a_wrong_type_is_named():
    assert problems(GOOD.replace("1}", '"one"}')) == ["field 'units' must be of type integer"]


def test_a_missing_box_is_named():
    assert problems('{"label": "refunds", "units": 1}') == ["missing required field 'order'"]


def test_an_extra_box_is_refused():
    assert problems(GOOD[:-1] + ', "mood": "kind"}') == ["unknown field 'mood'"]


def test_a_value_that_is_not_on_the_list_is_named():
    found = problems(GOOD.replace("refunds", "refund"))
    assert len(found) == 1 and "not one of: refunds, pricing" in found[0]


def test_null_is_allowed_only_in_a_box_that_may_be_blank():
    may = Shape(BOXES, allowed={"label": ["refunds"]}, blank=("order",))
    text = '{"label": "refunds", "order": null, "units": 1}'
    assert problems(text, may) == []
    assert problems(text) != []                      # the strict form does not know null
    assert problems(text.replace('"units": 1', '"units": null'), may) != []


def test_a_wrong_answer_is_repaired_once_with_the_problem_as_evidence():
    model = ScriptedToolModel([answer(GOOD.replace("1}", '"one"}')), answer(GOOD)])
    got = ask_for(model, "Read the ticket.", SHAPE)
    assert got.ok and got.calls == 2 and got.data["units"] == 1
    line = REPAIR + "field 'units' must be of type integer"
    assert model.calls[1][0]["content"].count(line) == 1


def test_an_answer_that_is_still_wrong_gives_up_after_exactly_two_calls():
    model = ScriptedToolModel([answer("nope")] * 3)
    got = ask_for(model, "Read the ticket.", SHAPE)
    assert not got.ok and got.calls == 2 and len(model.calls) == 2
