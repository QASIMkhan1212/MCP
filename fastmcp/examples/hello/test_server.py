import pytest
from fastmcp import Client

from server import mcp

@pytest.mark.anyio
async def test_add_and_greeting():
    async with Client(mcp) as client:
        add_result = await client.call_tool("add", {"a": 2, "b": 3})
        assert add_result.data == 5
        resource = await client.read_resource("greeting://Ada")
        assert "Ada" in str(resource[0])
