"""Example Anthropic API request using its hosted MCP connector.

Requires a public HTTPS MCP server and an Anthropic API key.
"""
from anthropic import Anthropic


def main() -> None:
    client = Anthropic()
    response = client.beta.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": "What tools do you have available?"}],
        mcp_servers=[
            {
                "type": "url",
                "url": "https://your-server.example.com/mcp",
                "name": "example-mcp",
                "authorization_token": "YOUR_TOKEN",
            }
        ],
        tools=[{"type": "mcp_toolset", "mcp_server_name": "example-mcp"}],
        betas=["mcp-client-2025-11-20"],
    )
    print(response)


if __name__ == "__main__":
    main()
