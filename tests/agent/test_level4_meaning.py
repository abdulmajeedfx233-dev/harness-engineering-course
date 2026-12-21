"""Level 4: search by meaning, read from the saved index. No model runs here."""
import os
from pathlib import Path

import pytest

from agent.cli import PROJECT, copy_project
from agent.context.meaning import (chunks, cosine, load_index, meaning_tool, saved_embedder, search,
                                   stale_chunks, text_hash)
from agent.schema import tool_call
from agent.tools.precise import precise_tools

INDEX = os.path.join(PROJECT, "agent", "context", "shop_index.json")


@pytest.fixture(scope="module")
def index():
    return load_index(INDEX)


def top(index, query, k=3):
    return [(round(score, 3), chunk["name"]) for score, chunk in search(index, saved_embedder(index)([query])[0], k)]


def test_cosine_of_a_vector_with_itself_is_one_and_of_perpendicular_vectors_zero():
    assert cosine([0.6, 0.8], [0.6, 0.8]) == pytest.approx(1.0)
    assert cosine([1, 0], [0, 1]) == 0
    assert cosine([1, 0], [2, 0]) == pytest.approx(1.0)       # only direction counts


def test_ranking_with_a_tiny_fake_embedder():
    """A test double: made-up two-number vectors, NOT search by meaning."""
    fake = {"a": [1, 0], "b": [0.8, 0.6], "c": [0, 1]}
    index = {"chunks": [{"name": n, "vector": v} for n, v in fake.items()]}
    assert [c["name"] for _, c in search(index, [1, 0], 3)] == ["a", "b", "c"]


def test_the_saved_index_has_384_numbers_per_vector_and_19_chunks(index):
    assert index["model"] == "all-MiniLM-L6-v2" and index["numbers_per_vector"] == 384
    assert len(index["chunks"]) == 19
    assert all(len(c["vector"]) == 384 for c in index["chunks"])
    assert all(len(v) == 384 for v in index["queries"].values())
    assert all(abs(cosine(c["vector"], c["vector"]) - 1) < 1e-9 for c in index["chunks"])


def test_the_smoke_test_scores_and_the_capital_letter_case(index):
    q = index["queries"]
    assert round(cosine(q["refund the customer money"], q["give the buyer their cash back"]), 3) == 0.566
    assert round(cosine(q["refund the customer money"], q["compute the shipping weight"]), 3) == 0.199
    assert round(cosine(q["Money back"], q["money back"]), 3) == 1.0


def test_the_four_demo_cases_give_the_captured_top_hits(index):
    assert top(index, "give the buyer their cash back", 1) == [(0.387, "refund_amount")]
    assert top(index, "ROUND_DOWN", 1) == [(0.424, "to_money")]
    assert top(index, "where is sales tax added", 1) == [(0.267, "Cart.subtotal")]
    price = top(index, "price of one item", 2)
    assert price == [(0.459, "Cart.add"), (0.423, "price_of")]
    assert top(index, "where is place_order called", 1) == [(0.486, "place_order")]


def test_chunks_are_one_per_function_and_class_with_path_and_line():
    found = chunks(PROJECT, ["shop", "tests/shop"])
    assert len(found) == 19
    assert {"shop/refunds.py:8", "shop/cart.py:13"} <= {c["where"] for c in found}
    assert "Cart.add" in [c["name"] for c in found]


def test_stale_chunks_finds_an_edited_chunk(index, tmp_path):
    work = copy_project(str(tmp_path / "w"))
    assert stale_chunks(index, work) == []
    path = Path(work, "shop", "refunds.py")
    path.write_text(path.read_text(encoding="utf-8").replace("Money back", "Cash back"), encoding="utf-8")
    assert stale_chunks(index, work) == ["shop/refunds.py:8 refund_amount"]
    assert text_hash("a") != text_hash("b")


def test_an_unknown_query_raises_a_clear_error(index):
    with pytest.raises(KeyError, match="needs the model"):
        saved_embedder(index)(["a question nobody saved"])


def test_the_search_meaning_tool_works_but_is_not_in_the_level_three_toolset(index, tmp_path):
    tool = meaning_tool(index, saved_embedder(index))
    out = tool.func(text="give the buyer their cash back")
    assert out.splitlines()[0].startswith("0.387") and "refund_amount" in out
    assert "search_meaning" not in precise_tools(copy_project(str(tmp_path / "w"))).tools
