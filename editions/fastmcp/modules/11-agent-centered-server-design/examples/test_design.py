import re

import pytest

import harness
import orders_designed
from harness import flatten
from fastmcp import Client

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(orders_designed.mcp) as c:
        yield c


@pytest.mark.anyio
async def test_concise_is_clearly_smaller_than_detailed(client):
    concise = flatten(await client.call_tool("orders_find", {"customer_name": "Alice Khan"}))
    detailed = flatten(await client.call_tool("orders_find", {"customer_name": "Alice Khan", "response_format": "detailed"}))
    assert len(concise) < len(detailed) * 0.6


@pytest.mark.anyio
async def test_a_broad_search_is_cut_short_and_says_how_to_narrow_it(client):
    text = flatten(await client.call_tool("orders_find", {}))
    assert text.startswith("Showing 10 of 48 matching orders")
    assert "Narrow the search with status or since" in text
    assert len([ln for ln in text.splitlines() if ln.startswith("ORD-")]) == 10


@pytest.mark.anyio
async def test_a_misspelt_name_comes_back_with_a_suggestion(client):
    result = await client.call_tool("orders_find", {"customer_name": "Alise Khan"}, raise_on_error=False)
    assert result.is_error
    assert "Did you mean: Alice Khan" in flatten(result)


@pytest.mark.anyio
async def test_a_bad_date_comes_back_with_an_example(client):
    result = await client.call_tool("orders_find", {"since": "last week"}, raise_on_error=False)
    assert result.is_error
    assert "YYYY-MM-DD" in flatten(result)


@pytest.mark.anyio
async def test_an_unknown_order_number_points_to_the_search_tool(client):
    result = await client.call_tool("orders_get", {"order_number": "1001"}, raise_on_error=False)
    assert result.is_error
    assert "orders_find" in flatten(result)


@pytest.mark.anyio
async def test_the_model_is_never_shown_an_internal_identifier(client):
    for fmt in ("concise", "detailed"):
        text = flatten(await client.call_tool("orders_find", {"limit": 25, "response_format": fmt}))
        assert not UUID.search(text)


@pytest.mark.anyio
async def test_every_parameter_and_tool_explains_itself(client):
    for tool in await client.list_tools():
        assert tool.description, tool.name
        for name, schema in tool.input_schema["properties"].items():
            assert schema.get("description"), f"{tool.name}.{name} has no description"


@pytest.mark.anyio
@pytest.mark.parametrize("question, expected, naive_plan, designed_plan", harness.TASKS)
async def test_the_designed_server_needs_fewer_calls_and_less_text(question, expected, naive_plan, designed_plan):
    import orders_naive

    naive_answer, naive_calls, _ = await harness.measure(orders_naive.mcp, naive_plan)
    designed_answer, designed_calls, _ = await harness.measure(orders_designed.mcp, designed_plan)
    assert naive_answer == designed_answer == expected
    assert len(designed_calls) < len(naive_calls)
    assert sum(n for _, n in designed_calls) * 10 < sum(n for _, n in naive_calls)
