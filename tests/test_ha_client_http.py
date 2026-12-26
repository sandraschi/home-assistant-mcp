"""The real HomeAssistantClient against a local fake Home Assistant HTTP server.

The other suites replace the client's network methods, so only these tests notice when
the client sends the wrong request or lacks a method that a tool calls.
"""

import re
from pathlib import Path

import pytest
import pytest_asyncio
from aiohttp import web
from fastmcp import Client, FastMCP

import home_assistant_mcp.mcp.tools as tools_module
from home_assistant_mcp.core import globals as ha_globals
from home_assistant_mcp.core.config import HomeAssistantConfig
from home_assistant_mcp.core.ha_client import HomeAssistantClient
from home_assistant_mcp.mcp.server import run_server

# Tools call these, but nobody has written them: the tools fail with an error in production.
# Remove a name here when the client gets the method.
UNIMPLEMENTED = {
    "analyze_energy_patterns",
    "analyze_patterns",
    "configure_security",
    "create_emergency_response",
    "create_smart_schedule",
    "debug_automation",
    "execute_emergency_plan",
    "execute_multi_zone_orchestration",
    "execute_natural_command",
    "generate_predictions",
    "get_energy_usage",
    "get_optimization_results",
    "get_security_status",
    "get_system_health",
    "parse_natural_command",
    "perform_maintenance_check",
    "plan_multi_zone_orchestration",
    "setup_predictive_automation",
    "start_energy_optimization",
}


@pytest_asyncio.fixture
async def fake_ha():
    """A fake Home Assistant on a free local port; yields (config, recorded service calls)."""
    calls = []

    async def service(request):
        calls.append((f"{request.match_info['domain']}.{request.match_info['service']}", await request.json()))
        return web.json_response([])

    async def template(request):
        return web.Response(text=f"rendered {(await request.json())['template']}")

    async def json_reply(request):
        replies = {"/api/": {"message": "API running."}, "/api/config": {"version": "2026.12.0"}}
        return web.json_response(replies.get(request.path, []))

    app = web.Application()
    app.router.add_post("/api/services/{domain}/{service}", service)
    app.router.add_post("/api/template", template)
    for path in ("/api/", "/api/config", "/api/states", "/api/events"):
        app.router.add_get(path, json_reply)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = runner.addresses[0][1]
    yield HomeAssistantConfig(url=f"http://127.0.0.1:{port}", access_token="test_token"), calls
    await runner.cleanup()


def test_client_methods_used_by_tools():
    """Tools may only call client methods that exist, apart from the known gaps."""
    source = Path(tools_module.__file__).read_text(encoding="utf-8")
    used = set(re.findall(r"\bclient\.(\w+)\(", source))
    assert len(used) > 20
    assert {name for name in used if not hasattr(HomeAssistantClient, name)} == UNIMPLEMENTED


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "args", "kwargs", "service", "data"),
    [
        (
            "control_light_advanced",
            ("light.a", "on"),
            {"brightness_pct": 70, "color_temp": 2700, "transition": 2.5},
            "light.turn_on",
            {"brightness_pct": 70, "color_temp_kelvin": 2700, "transition": 2.5},
        ),
        ("control_light_advanced", ("light.a", "off"), {}, "light.turn_off", {}),
        ("control_light_advanced", ("light.a", "dim"), {}, "light.turn_on", {"brightness_step_pct": -10}),
        ("control_light_advanced", ("light.a", "dim"), {"brightness_pct": 20}, "light.turn_on", {"brightness_pct": 20}),
        ("control_light_advanced", ("light.a", "brighten"), {}, "light.turn_on", {"brightness_step_pct": 10}),
        (
            "control_climate_advanced",
            ("climate.a", "set_temperature"),
            {"target_temp_high": 24.0, "target_temp_low": 20.0},
            "climate.set_temperature",
            {"target_temp_high": 24.0, "target_temp_low": 20.0},
        ),
        (
            "control_climate_advanced",
            ("climate.a", "set_preset_mode"),
            {"preset_mode": "away"},
            "climate.set_preset_mode",
            {"preset_mode": "away"},
        ),
        (
            "execute_automation_advanced",
            ("automation.a", {"x": 1}, True),
            {},
            "automation.trigger",
            {"variables": {"x": 1}, "skip_condition": True},
        ),
        ("activate_scene", ("scene.a", 3), {}, "scene.turn_on", {"transition": 3}),
        ("activate_scene", ("scene.a",), {}, "scene.turn_on", {}),
    ],
)
async def test_service_calls(fake_ha, method, args, kwargs, service, data):
    """Control methods send the right service and data."""
    config, calls = fake_ha
    async with HomeAssistantClient(config) as client:
        assert await getattr(client, method)(*args, **kwargs) is True
    assert calls == [(service, {"entity_id": args[0], **data})]


@pytest.mark.asyncio
async def test_render_template_reads_plain_text(fake_ha):
    """Home Assistant answers /api/template with text, not JSON."""
    config, _ = fake_ha
    async with HomeAssistantClient(config) as client:
        assert await client.render_template("{{ 1 }}") == "rendered {{ 1 }}"


@pytest.mark.asyncio
async def test_run_server_connects_the_client(fake_ha, monkeypatch):
    """Tools work once run_server is up, and the session is closed afterwards."""
    config, _ = fake_ha
    monkeypatch.delenv("MCP_BRIDGE_URLS", raising=False)
    monkeypatch.setattr(ha_globals, "_ha_client", None)
    results = []

    async def call_a_tool(self):
        async with Client(self) as client:
            results.append((await client.call_tool("get_home_status", {})).structured_content)

    monkeypatch.setattr(FastMCP, "run_stdio_async", call_a_tool)
    await run_server(config)

    assert results[0]["success"] is True
    assert results[0]["home_assistant"]["version"] == "2026.12.0"
    assert ha_globals.get_ha_client().session is None
