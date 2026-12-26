"""ha_tool through a real MCP client: with a real Context every call used to fail."""

import pytest
from fastmcp import Client

from home_assistant_mcp import client as ha_client
from home_assistant_mcp.server import mcp


@pytest.mark.asyncio
async def test_ha_tool_runs_with_real_context(monkeypatch):
    monkeypatch.setattr(ha_client, "is_configured", lambda: False)
    async with Client(mcp) as client:
        r = await client.call_tool("ha_tool", {"operation": "get_states"})
    assert "HA_TOKEN not set" in r.content[0].text
