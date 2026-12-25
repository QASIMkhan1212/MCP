import pytest

from mcp import Client

from server import mcp


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c


@pytest.mark.anyio
async def test_a_saved_note_can_be_found(client: Client):
    added = await client.call_tool("add_note", {"text": "buy milk", "tags": ["home"]})
    assert added.structured_content["id"] == 1

    found = await client.call_tool("search_notes", {"query": "milk"})
    notes = found.structured_content["result"]
    assert [n["text"] for n in notes] == ["buy milk"]


@pytest.mark.anyio
async def test_search_treats_the_query_as_data_not_sql(client: Client):
    await client.call_tool("add_note", {"text": "one"})
    await client.call_tool("add_note", {"text": "two"})

    found = await client.call_tool("search_notes", {"query": "' OR 1=1 --"})

    assert found.structured_content["result"] == []


@pytest.mark.anyio
async def test_deleting_a_missing_note_is_a_readable_tool_error(client: Client):
    result = await client.call_tool("delete_note", {"note_id": 99})

    assert result.is_error
    assert "No note with id 99" in result.content[0].text


@pytest.mark.anyio
async def test_export_reports_progress_in_order(client: Client):
    for text in ("a", "b", "c"):
        await client.call_tool("add_note", {"text": text})
    seen: list[float] = []

    async def record(progress: float, total: float | None, message: str | None) -> None:
        seen.append(progress)

    await client.call_tool("export_notes", {}, progress_callback=record)

    assert seen == [1, 2, 3]


@pytest.mark.anyio
async def test_the_model_never_sees_the_context_parameter(client: Client):
    tools = {t.name: t for t in (await client.list_tools()).tools}

    assert set(tools["add_note"].input_schema["properties"]) == {"text", "tags"}
    assert tools["search_notes"].annotations.read_only_hint is True
    assert tools["delete_note"].annotations.destructive_hint is True


@pytest.mark.anyio
async def test_each_connection_starts_with_an_empty_database(client: Client):
    found = await client.call_tool("search_notes", {"query": ""})

    assert found.structured_content["result"] == []
