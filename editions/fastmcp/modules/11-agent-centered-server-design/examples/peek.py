import json

import anyio

import orders_designed
import orders_naive
from harness import flatten
from fastmcp import Client


async def main() -> None:
    async with Client(orders_naive.mcp) as naive:
        users = (await naive.call_tool("list_users", {})).structured_content["result"]
        print("NAIVE list_users, first customer:")
        print(json.dumps(users[0])[:300], "...\n")
        orders = (await naive.call_tool("list_orders", {"user_id": users[0]["id"]})).structured_content["result"]
        print("NAIVE list_orders, first order:")
        print(json.dumps(orders[0])[:300], "...\n")

    async with Client(orders_designed.mcp) as designed:
        for tool, args in [
            ("orders_find", {"customer_name": "Alice Khan", "limit": 3}),
            ("orders_find", {"customer_name": "Alise Khan"}),
            ("orders_get", {"order_number": "ORD-1006"}),
        ]:
            result = await designed.call_tool(tool, args, raise_on_error=False)
            print(f"DESIGNED {tool} {args}  (is_error={result.is_error})")
            print(flatten(result), "\n")


anyio.run(main)
