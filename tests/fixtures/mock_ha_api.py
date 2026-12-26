"""
Mock Home Assistant API for comprehensive testing

Provides realistic HA API responses for testing MCP tools without
requiring a live HA instance.
"""

from datetime import datetime
from typing import Any

import jinja2

from home_assistant_mcp.core.ha_client import HomeAssistantClient


class MockHomeAssistantAPI(HomeAssistantClient):
    """
    The real client with its network methods replaced by in-memory data.

    Only methods that would send a request are overridden, so light, climate, automation
    and scene control run the production code down to call_service(). The methods below
    "Advanced orchestration methods" do not exist on the real client yet, see
    tests/test_ha_client_http.py.

    Supports all operations needed for testing the MCP server including:
    - Entity state management
    - Service calls
    - Event handling
    - Configuration access
    - Template rendering
    """

    def __init__(self):
        self.session = None
        self.websocket = None
        self.states = {}
        self.config = {}
        self.events = []
        self.services = {}
        self.templates = {}
        self._setup_mock_data()

    def _setup_mock_data(self):
        """Initialize mock HA data."""
        # Mock configuration
        self.config = {
            "version": "2024.12.0",
            "location_name": "Test Home",
            "time_zone": "America/New_York",
            "unit_system": {"length": "mi", "mass": "lb", "temperature": "°F", "volume": "gal"},
        }

        # Mock entities
        self.states = {
            "light.living_room": {
                "entity_id": "light.living_room",
                "state": "on",
                "attributes": {
                    "friendly_name": "Living Room Light",
                    "brightness": 255,
                    "rgb_color": [255, 255, 255],
                    "supported_features": 63,
                },
                "last_updated": "2026-01-16T10:00:00Z",
                "last_changed": "2026-01-16T10:00:00Z",
            },
            "light.bedroom": {
                "entity_id": "light.bedroom",
                "state": "off",
                "attributes": {"friendly_name": "Bedroom Light", "brightness": 0, "supported_features": 63},
                "last_updated": "2026-01-16T09:30:00Z",
                "last_changed": "2026-01-16T09:30:00Z",
            },
            "climate.living_room": {
                "entity_id": "climate.living_room",
                "state": "heat",
                "attributes": {
                    "friendly_name": "Living Room Climate",
                    "temperature": 72.0,
                    "current_temperature": 70.0,
                    "hvac_modes": ["off", "heat", "cool", "auto"],
                    "preset_modes": ["home", "away", "boost"],
                    "supported_features": 7,
                },
                "last_updated": "2026-01-16T10:15:00Z",
                "last_changed": "2026-01-16T10:15:00Z",
            },
            "sensor.temperature": {
                "entity_id": "sensor.temperature",
                "state": "72.5",
                "attributes": {
                    "friendly_name": "Temperature",
                    "unit_of_measurement": "°F",
                    "device_class": "temperature",
                },
                "last_updated": "2026-01-16T10:20:00Z",
                "last_changed": "2026-01-16T10:20:00Z",
            },
            "automation.morning_routine": {
                "entity_id": "automation.morning_routine",
                "state": "on",
                "attributes": {
                    "friendly_name": "Morning Routine",
                    "id": "morning_routine",
                    "last_triggered": "2026-01-16T07:00:00Z",
                },
                "last_updated": "2026-01-16T07:00:00Z",
                "last_changed": "2026-01-16T07:00:00Z",
            },
            "scene.movie_night": {
                "entity_id": "scene.movie_night",
                "state": "scened",
                "attributes": {"friendly_name": "Movie Night"},
                "last_updated": "2026-01-16T08:00:00Z",
                "last_changed": "2026-01-16T08:00:00Z",
            },
        }

        # Mock events
        self.events = [
            {
                "event": "state_changed",
                "data": {"entity_id": "light.living_room", "old_state": {"state": "off"}, "new_state": {"state": "on"}},
            },
            {"event": "automation_triggered", "data": {"entity_id": "automation.morning_routine"}},
        ]

        # Mock services
        self.services = {
            "light": {
                "turn_on": {"description": "Turn on light"},
                "turn_off": {"description": "Turn off light"},
                "toggle": {"description": "Toggle light"},
            },
            "climate": {
                "set_temperature": {"description": "Set temperature"},
                "set_hvac_mode": {"description": "Set HVAC mode"},
            },
            "automation": {"trigger": {"description": "Trigger automation"}},
            "scene": {"turn_on": {"description": "Activate scene"}},
        }

    async def get_states(self, entity_filter: str | None = None) -> list[dict[str, Any]]:
        """Get all entity states with optional filtering."""
        states = list(self.states.values())

        if entity_filter:
            # Simple string matching filter
            states = [
                s
                for s in states
                if entity_filter.lower() in s["entity_id"].lower()
                or entity_filter.lower() in s.get("attributes", {}).get("friendly_name", "").lower()
            ]

        return states

    async def get_state(self, entity_id: str) -> dict[str, Any] | None:
        """Get specific entity state."""
        return self.states.get(entity_id)

    async def call_service(self, domain: str, service: str, entity_id: str | None = None, **service_data) -> bool:
        """Call a HA service."""
        try:
            # Simulate service execution
            if domain == "light" and service in ["turn_on", "turn_off", "toggle"]:
                if entity_id and entity_id.startswith("light.") and entity_id in self.states:
                    current_state = self.states[entity_id]["state"]
                    if service == "toggle":
                        new_state = "off" if current_state == "on" else "on"
                    else:
                        new_state = "on" if service == "turn_on" else "off"

                    self.states[entity_id]["state"] = new_state
                    self.states[entity_id]["last_changed"] = "2026-01-16T10:30:00Z"

                    # Update attributes based on service data
                    if service_data.get("brightness"):
                        self.states[entity_id]["attributes"]["brightness"] = service_data["brightness"]
                    if service_data.get("brightness_pct"):
                        brightness = round(service_data["brightness_pct"] * 255 / 100)
                        self.states[entity_id]["attributes"]["brightness"] = brightness
                    if service_data.get("rgb_color"):
                        self.states[entity_id]["attributes"]["rgb_color"] = service_data["rgb_color"]

                    return True

            elif domain == "climate" and service == "set_temperature":
                if entity_id and entity_id in self.states:
                    temperature = service_data.get("temperature", 72.0)
                    self.states[entity_id]["attributes"]["temperature"] = temperature
                    return True

            elif domain == "climate" and service == "set_hvac_mode":
                if entity_id and entity_id in self.states:
                    self.states[entity_id]["state"] = service_data["hvac_mode"]
                    return True

            elif domain == "automation" and service == "trigger":
                if entity_id and entity_id in self.states:
                    # Simulate automation trigger
                    self.states[entity_id]["attributes"]["last_triggered"] = "2026-01-16T10:30:00Z"
                    return True

            elif domain == "scene" and service == "turn_on":
                if entity_id and entity_id in self.states:
                    # Scenes don't change state but can be "activated"
                    return True

            return False
        except Exception:
            return False

    async def get_config(self) -> dict[str, Any]:
        """Get HA configuration."""
        return self.config

    async def get_events(self) -> list[dict[str, Any]]:
        """Get available events."""
        return self.events

    async def render_template(self, template: str, variables: dict[str, Any] | None = None) -> Any:
        """Render Jinja2 template."""

        def states(entity_id: str) -> str:
            return self.states.get(entity_id, {}).get("state", "unknown")

        try:
            environment = jinja2.Environment(autoescape=False)  # noqa: S701 - plain text, as in Home Assistant
            return environment.from_string(template).render(states=states, **(variables or {})).strip()
        except jinja2.TemplateError:
            return None

    async def analyze_patterns(self, start: datetime) -> dict[str, Any]:
        """Analyze usage patterns (mock implementation)."""
        return {
            "peak_usage_hours": ["7-9", "18-22"],
            "energy_waste": 2.5,
            "inactive_devices": ["sensor.unused"],
            "efficiency_score": 85,
        }

    async def get_energy_usage(self, hours: int) -> dict[str, Any]:
        """Get energy usage data."""
        return {
            "total_kwh": 12.5,
            "by_device": {"light.living_room": 2.0, "climate.living_room": 4.5},
        }

    async def analyze_energy_patterns(self, hours: int) -> dict[str, Any]:
        """Analyze energy usage."""
        return {"vampire_power": 0.8, "inefficient_lighting": 2.5, "efficiency_score": 85}

    async def configure_security(
        self, mode: str, zones: list[str] | None, notify_on_events: bool, ai_anomaly_detection: bool
    ) -> None:
        """Configure the security system."""
        self.security_mode = mode

    async def get_security_status(self) -> dict[str, Any]:
        """Get security status: one door is always unlocked."""
        return {"mode": self.security_mode, "doors_unlocked": ["lock.back_door"]}

    async def get_system_health(self) -> dict[str, Any]:
        """Get system health information."""
        return {
            "uptime_seconds": 86400,  # 1 day
            "database_size_mb": 45.2,
            "memory_usage_mb": 120.5,
            "cpu_usage_percent": 15.3,
        }

    # Advanced orchestration methods
    async def create_emergency_response(self, scenario: str) -> dict[str, Any]:
        """Create emergency response plan."""
        return {
            "scenario": scenario,
            "actions": ["activate_alarm", "send_notifications", "secure_doors"],
            "safety_measures": ["evacuation_routes", "emergency_contacts"],
            "execution_time": 5.2,
        }

    async def execute_emergency_plan(self, plan: dict[str, Any]) -> dict[str, Any]:
        """Execute emergency response plan."""
        return {
            "success": True,
            "actions": plan["actions"],
            "systems": ["alarm", "notifications", "locks"],
            "execution_time": 1.5,
        }

    async def start_energy_optimization(
        self, mode: str, duration: int, learn_patterns: bool, zones: list[str] | None
    ) -> dict[str, Any]:
        """Start energy optimization."""
        return {
            "mode": mode,
            "duration": duration,
            "actions": ["dim_unused_lights", "adjust_thermostat"],
            "estimated_savings_kwh": 2.1,
        }

    async def get_optimization_results(self) -> dict[str, Any]:
        """Get optimization results."""
        return {"estimated_savings_kwh": 2.1, "actions_applied": 3, "efficiency_improved": True}

    async def plan_multi_zone_orchestration(self, zones: list[str], scenario: str) -> dict[str, Any]:
        """Plan multi-zone orchestration."""
        zone_actions = {}
        for zone in zones:
            zone_actions[zone] = [f"adjust_lighting_{zone}", f"control_climate_{zone}"]

        return {"scenario": scenario, "zone_actions": zone_actions, "energy_savings": {"estimated_kwh": 1.0}}

    async def execute_multi_zone_orchestration(self, plan: dict[str, Any]) -> dict[str, Any]:
        """Execute multi-zone orchestration."""
        return {
            "success": True,
            "execution_time": 2.0,
            "details": {
                "zones_coordinated": len(plan["zone_actions"]),
                "actions_completed": sum(len(actions) for actions in plan["zone_actions"].values()),
            },
        }

    async def parse_natural_command(self, command: str) -> dict[str, Any]:
        """Parse a command into one action per keyword found."""
        command = command.lower()
        actions = []
        if "light" in command:
            action = "on" if "turn on" in command else "off"
            actions.append({"intent": "control_light", "entities": ["light.living_room"], "action": action})
        if "temperature to" in command:
            actions.append({"intent": "control_climate", "entities": ["climate.living_room"], "temperature": 72.0})
        elif "temperature" in command:
            actions.append({"intent": "query", "entities": ["sensor.temperature"]})
        if "automation" in command:
            actions.append({"intent": "trigger_automation", "entities": ["automation.morning_routine"]})
        return {"actions": actions, "confidence": 0.9 if actions else 0.3}

    async def execute_natural_command(self, parsed_command: dict[str, Any]) -> dict[str, Any]:
        """Execute the parsed actions."""
        details = {}
        for action in parsed_command["actions"]:
            entity_id = action["entities"][0]
            if action["intent"] == "control_light":
                details[entity_id] = await self.control_light(entity_id, action["action"])
            elif action["intent"] == "control_climate":
                details[entity_id] = await self.control_climate(
                    entity_id, "set_temperature", temperature=action["temperature"]
                )
            elif action["intent"] == "trigger_automation":
                details[entity_id] = await self.execute_automation(entity_id)
            else:
                details[entity_id] = await self.get_state(entity_id) is not None
        return {"success": bool(details) and all(details.values()), "details": details}

    async def generate_predictions(self, anticipate: str, timeframe: int) -> dict[str, Any]:
        """Generate predictive automation suggestions."""
        return {
            "target": anticipate,
            "timeframe_minutes": timeframe,
            "events": [
                {"event": "return_home", "time_estimate": "18:30"},
                {"event": "dinner_time", "time_estimate": "19:00"},
            ],
            "confidence": {"return_home": 0.8, "dinner_time": 0.7},
            "learning_enabled": True,
        }

    async def setup_predictive_automation(self, predictions: dict[str, Any]) -> dict[str, Any]:
        """Setup predictive automation."""
        return {
            "automations": [f"automation.{event['event']}" for event in predictions["events"]],
            "triggers_setup": ["time_based", "location_based"],
            "monitoring_active": True,
        }

    async def create_smart_schedule(self, name: str, activities: list[str]) -> dict[str, Any]:
        """Create smart schedule."""
        return {
            "schedule_name": name,
            "activities": activities,
            "timing": {activity: f"{7 + i:02d}:00" for i, activity in enumerate(activities)},
            "automations": [f"automation.{activity}" for activity in activities],
        }

    async def debug_automation(self, entity_id: str) -> dict[str, Any]:
        """Debug automation."""
        return {
            "issues": ["trigger_condition", "missing_variable"],
            "recommendations": ["Add condition validation", "Use template variables"],
            "tests": {"syntax_check": True, "logic_validation": False},
        }

    async def perform_maintenance_check(self) -> dict[str, Any]:
        """Perform maintenance check."""
        return {
            "overall_health": "warning",
            "issues": [{"severity": "warning", "message": "Database size growing"}],
            "maintenance_tasks": ["backup_database", "clean_old_logs"],
            "performance": {"response_time": 0.15, "memory_usage": 85.2},
        }
