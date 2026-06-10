import json
import types
import unittest
from unittest.mock import patch

from tools import lookup_plant, get_seasonal_conditions


class ToolFunctionTests(unittest.TestCase):
    def test_lookup_plant_matches_alias_case_insensitively(self):
        result = lookup_plant(" devil's ivy ")

        self.assertTrue(result["found"])
        self.assertEqual(result["plant"]["display_name"], "Pothos")

    def test_lookup_plant_matches_display_name_case_insensitively(self):
        result = lookup_plant("SNAKE PLANT")

        self.assertTrue(result["found"])
        self.assertEqual(result["plant"]["display_name"], "Snake Plant")

    def test_lookup_plant_returns_helpful_not_found_message(self):
        result = lookup_plant("dragon tree")

        self.assertFalse(result["found"])
        self.assertEqual(result["name"], "dragon tree")
        self.assertIn("No plant matching 'dragon tree'", result["message"])

    def test_get_seasonal_conditions_accepts_explicit_winter(self):
        result = get_seasonal_conditions("winter")

        self.assertEqual(result["name"], "Winter")
        self.assertFalse(result["detected_season"])


class FakeMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls


class FakeResponse:
    def __init__(self, message):
        self.choices = [types.SimpleNamespace(message=message)]


class FakeFunction:
    def __init__(self, name, arguments):
        self.name = name
        self.arguments = arguments


class FakeToolCall:
    def __init__(self, call_id, name, arguments):
        self.id = call_id
        self.function = FakeFunction(name, json.dumps(arguments))


class AgentLoopTests(unittest.TestCase):
    def test_run_agent_executes_tool_call_then_returns_final_content(self):
        import agent

        calls = [
            FakeResponse(
                FakeMessage(
                    tool_calls=[
                        FakeToolCall("call_1", "lookup_plant", {"plant_name": "pothos"})
                    ]
                )
            ),
            FakeResponse(FakeMessage(content="Pothos care response")),
        ]

        def fake_create(**kwargs):
            return calls.pop(0)

        fake_client = types.SimpleNamespace(
            chat=types.SimpleNamespace(
                completions=types.SimpleNamespace(create=fake_create)
            )
        )

        with patch.object(agent, "_client", fake_client):
            result = agent.run_agent("How do I care for my pothos?", [])

        self.assertEqual(result, "Pothos care response")
        self.assertEqual(calls, [])

    def test_run_agent_treats_null_tool_arguments_as_empty_dict(self):
        import agent

        calls = [
            FakeResponse(
                FakeMessage(
                    tool_calls=[
                        FakeToolCall("call_1", "get_seasonal_conditions", None)
                    ]
                )
            ),
            FakeResponse(FakeMessage(content="Seasonal response")),
        ]

        def fake_create(**kwargs):
            return calls.pop(0)

        fake_client = types.SimpleNamespace(
            chat=types.SimpleNamespace(
                completions=types.SimpleNamespace(create=fake_create)
            )
        )

        with patch.object(agent, "_client", fake_client):
            result = agent.run_agent("What should I do this time of year?", [])

        self.assertEqual(result, "Seasonal response")
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
