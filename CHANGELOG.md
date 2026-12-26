# Changelog

## [Unreleased]

### Fixed
- `home_assistant_mcp.mcp.server` never opened its HTTP session, so every tool call failed
- `control_light_advanced`, `control_climate_advanced`, `execute_automation_advanced` and `activate_scene`
  called client methods that did not exist
- `render_template` parsed Home Assistant's plain-text answer as JSON and always failed
- `monitor_energy_usage` reported the literal text `.1f` for high consumption
- Failed tool calls now always carry an `error` field
- Test suite runs again: tools are called through a real MCP client

### Known gaps
- 12 tools still fail because their client methods were never written; the methods are listed in
  `tests/test_ha_client_http.py` (`UNIMPLEMENTED`)

## [2.5.1] — 2026-07-21

### Fixed
- E501 line-too-long lint errors in `portmanteau.py` and `prompts.py`
- `ruff format` applied to `server.py`

### Packaging
- MCPB bundle rebuilt: `dist/home-assistant-mcp-2.5.0.mcpb` (29.9 kB)

## [2.5.0] — 2026-07-14

### Fixed
- CORS `["*"]` replaced with fleet-standard allowlist (localhost, Tauri, Tailscale, LAN)
- Missing glama.json added
- Missing .cursorrules added
- Missing CHANGELOG.md added
- Missing .opencode/skills/ directory added
- Ruff lint cleanup
- MCPB pack updated to match current version

### Changed
- Updated __version__ to match pyproject.toml
