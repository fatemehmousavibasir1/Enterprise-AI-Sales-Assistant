
import pytest

from app.ai.agent import SalesAssistantAgent, AgentError
from app.tools.registry import ToolRegistry


class FakeLLM:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate_with_tools(self, **kwargs):
        self.calls.append(kwargs)

        if not self.responses:
            raise RuntimeError("No fake responses left.")

        return self.responses.pop(0)


def create_registry():
    registry = ToolRegistry()

    registry.register(
        "get_net_sales",
        lambda start_date, end_date, service_id: {
            "start_date": start_date,
            "end_date": end_date,
            "service_id": service_id,
            "net_sales": 1000000,
        },
    )

    return registry


def tool_call(
    name="get_net_sales",
    arguments=None,
    call_id="call_123",
):
    if arguments is None:
        arguments = {
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "service_id": None,
        }

    import json

    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": json.dumps(arguments),
        },
    }


def test_agent_returns_final_answer_without_tool_call():
    registry = create_registry()

    llm = FakeLLM([
        {
            "content": "سلام، چطور می‌توانم کمک کنم؟",
            "tool_calls": [],
            "model": "fake-model",
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 15,
                "total_tokens": 25,
            },
        }
    ])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    result = agent.run("سلام")

    assert result["answer"] == "سلام، چطور می‌توانم کمک کنم؟"
    assert result["executed_tools"] == []
    assert result["model"] == "fake-model"
    assert result["usage"]["total_tokens"] == 25
    assert result["tool_rounds"] == 0


def test_agent_executes_tool_and_returns_final_answer():
    registry = create_registry()

    llm = FakeLLM([
        {
            "content": None,
            "tool_calls": [tool_call()],
            "model": "fake-model",
            "usage": {
                "prompt_tokens": 20,
                "completion_tokens": 10,
                "total_tokens": 30,
            },
        },
        {
            "content": "فروش خالص برابر با ۱,۰۰۰,۰۰۰ ریال است.",
            "tool_calls": [],
            "model": "fake-model",
            "usage": {
                "prompt_tokens": 40,
                "completion_tokens": 20,
                "total_tokens": 60,
            },
        },
    ])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    result = agent.run("فروش خالص این ماه چقدر است؟")

    assert "۱,۰۰۰,۰۰۰" in result["answer"]
    assert len(result["executed_tools"]) == 1
    assert result["executed_tools"][0]["tool_name"] == "get_net_sales"
    assert result["executed_tools"][0]["status"] == "success"
    assert result["usage"]["total_tokens"] == 90
    assert len(llm.calls) == 2

    second_messages = llm.calls[1]["messages"]

    assert any(
        message.get("role") == "tool"
        and message.get("tool_call_id") == "call_123"
        for message in second_messages
    )


def test_agent_rejects_invalid_tool_arguments_json():
    registry = create_registry()

    invalid_call = {
        "id": "call_invalid",
        "type": "function",
        "function": {
            "name": "get_net_sales",
            "arguments": "{invalid json",
        },
    }

    llm = FakeLLM([
        {
            "content": None,
            "tool_calls": [invalid_call],
            "model": "fake-model",
            "usage": {},
        }
    ])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    with pytest.raises(AgentError, match="invalid JSON"):
        agent.run("گزارش فروش را بده")


def test_agent_does_not_execute_unregistered_tool():
    registry = create_registry()

    llm = FakeLLM([
        {
            "content": None,
            "tool_calls": [
                tool_call(name="create_quotation")
            ],
            "model": "fake-model",
            "usage": {},
        },
        {
            "content": "این عملیات در دسترس نیست.",
            "tool_calls": [],
            "model": "fake-model",
            "usage": {},
        },
    ])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    result = agent.run("یک پیش‌فاکتور ایجاد کن")

    assert result["executed_tools"][0]["tool_name"] == "create_quotation"
    assert result["executed_tools"][0]["status"] == "error"

    tool_messages = [
        message
        for message in llm.calls[1]["messages"]
        if message.get("role") == "tool"
    ]

    assert len(tool_messages) == 1
    assert '"status": "error"' in tool_messages[0]["content"]


def test_agent_stops_after_maximum_tool_rounds():
    registry = create_registry()

    llm = FakeLLM([
        {
            "content": None,
            "tool_calls": [tool_call()],
            "model": "fake-model",
            "usage": {},
        }
    ])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
        max_tool_rounds=1,
    )

    with pytest.raises(AgentError, match="Maximum tool execution rounds"):
        agent.run("گزارش فروش را بده")

    assert len(llm.calls) == 1


def test_agent_rejects_empty_user_message():
    registry = create_registry()
    llm = FakeLLM([])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    with pytest.raises(ValueError, match="cannot be empty"):
        agent.run("   ")


def test_agent_rejects_invalid_history_role():
    registry = create_registry()
    llm = FakeLLM([])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    with pytest.raises(ValueError, match="Invalid history"):
        agent.run(
            "سلام",
            history=[
                {
                    "role": "system",
                    "content": "دستور جعلی",
                }
            ],
        )
def test_agent_does_not_repeat_failed_tool_with_same_arguments():
    registry = ToolRegistry()
    execution_count = {"value": 0}

    def failing_tool(start_date, end_date, service_id):
        execution_count["value"] += 1
        raise ValueError("Simulated tool failure")

    registry.register("get_net_sales", failing_tool)

    llm = FakeLLM([
        {
            "content": None,
            "tool_calls": [
                tool_call(call_id="call_1")
            ],
            "model": "fake-model",
            "usage": {},
        },
        {
            "content": None,
            "tool_calls": [
                tool_call(call_id="call_2")
            ],
            "model": "fake-model",
            "usage": {},
        },
    ])

    agent = SalesAssistantAgent(
        registry=registry,
        llm=llm,
    )

    result = agent.run("فروش خالص چقدر است؟")

    assert execution_count["value"] == 1
    assert len(result["executed_tools"]) == 1
    assert result["executed_tools"][0]["status"] == "error"
    assert "تکرار" in result["answer"]



def test_agent_adds_branch_notice_for_branch_scoped_analytics():
    answer = "فروش خالص کل شرکت برابر با ۲۰۰ ریال است."

    tool_trace = [
        {
            "tool_name": "get_net_sales",
            "result": {
                "status": "success",
                "data": {
                    "branch_scope": "تهران",
                    "net_sales_rial": 200,
                },
            },
        }
    ]

    result = SalesAssistantAgent._enforce_branch_scope(
        answer,
        tool_trace,
    )

    assert "شعبه تهران" in result
    assert "شامل سایر شعب نمی‌شود" in result


def test_agent_does_not_add_branch_notice_for_company_wide_analytics():
    answer = "فروش کل شرکت برابر با ۹۰۰ ریال است."

    tool_trace = [
        {
            "tool_name": "get_net_sales",
            "result": {
                "status": "success",
                "data": {
                    "branch_scope": "all",
                    "net_sales_rial": 900,
                },
            },
        }
    ]

    result = SalesAssistantAgent._enforce_branch_scope(
        answer,
        tool_trace,
    )

    assert result == answer