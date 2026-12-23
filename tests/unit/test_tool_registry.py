
import pytest

from app.tools.registry import ToolRegistry, ToolRegistryError


def create_registry():
    registry = ToolRegistry()

    registry.register(
        "get_net_sales",
        lambda start_date, end_date, service_id: {
            "start_date": start_date,
            "end_date": end_date,
            "service_id": service_id,
        },
    )

    registry.register(
        "preview_quotation",
        lambda customer_id, service_id, quantity, requested_discount_pct: {
            "customer_id": customer_id,
            "service_id": service_id,
            "quantity": quantity,
            "requested_discount_pct": requested_discount_pct,
        },
    )

    registry.register(
        "compare_months",
        lambda first_month, second_month: {
            "first_month": first_month,
            "second_month": second_month,
        },
    )

    return registry


def test_valid_arguments_execute_successfully():
    registry = create_registry()

    result = registry.execute(
        "get_net_sales",
        {
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "service_id": None,
        },
    )

    assert result["start_date"] == "2026-12-01"
    assert result["end_date"] == "2026-12-31"
    assert result["service_id"] is None


def test_missing_required_argument_is_rejected():
    registry = create_registry()

    with pytest.raises(ToolRegistryError, match="required property"):
        registry.execute(
            "get_net_sales",
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
            },
        )


def test_unknown_argument_is_rejected():
    registry = create_registry()

    with pytest.raises(ToolRegistryError, match="Additional properties"):
        registry.execute(
            "get_net_sales",
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
                "service_id": None,
                "branch": "تهران",
            },
        )


def test_non_dictionary_arguments_are_rejected():
    registry = create_registry()

    with pytest.raises(ToolRegistryError, match="JSON object"):
        registry.execute(
            "get_net_sales",
            "invalid arguments",
        )


def test_unregistered_tool_is_rejected():
    registry = create_registry()

    with pytest.raises(ToolRegistryError):
        registry.execute(
            "search_knowledge",
            {},
        )


def test_invalid_date_format_is_rejected():
    registry = create_registry()

    with pytest.raises(ToolRegistryError, match="date"):
        registry.execute(
            "get_net_sales",
            {
                "start_date": "2026-13-01",
                "end_date": "2026-12-31",
                "service_id": None,
            },
        )


@pytest.mark.parametrize("value", [0, -1])
def test_non_positive_customer_id_is_rejected(value):
    registry = create_registry()

    with pytest.raises(ToolRegistryError):
        registry.execute(
            "preview_quotation",
            {
                "customer_id": value,
                "service_id": 1,
                "quantity": 1,
                "requested_discount_pct": 0,
            },
        )


@pytest.mark.parametrize("value", [-1, 101])
def test_discount_out_of_range_is_rejected(value):
    registry = create_registry()

    with pytest.raises(ToolRegistryError):
        registry.execute(
            "preview_quotation",
            {
                "customer_id": 1,
                "service_id": 1,
                "quantity": 1,
                "requested_discount_pct": value,
            },
        )


def test_valid_discount_is_accepted():
    registry = create_registry()

    result = registry.execute(
        "preview_quotation",
        {
            "customer_id": 1,
            "service_id": 1,
            "quantity": 10,
            "requested_discount_pct": 10,
        },
    )

    assert result["requested_discount_pct"] == 10


def test_invalid_month_format_is_rejected():
    registry = create_registry()

    with pytest.raises(ToolRegistryError):
        registry.execute(
            "compare_months",
            {
                "first_month": "2026-13",
                "second_month": "2026-12",
            },
        )


def test_valid_month_format_is_accepted():
    registry = create_registry()

    result = registry.execute(
        "compare_months",
        {
            "first_month": "2026-11",
            "second_month": "2026-12",
        },
    )

    assert result["first_month"] == "2026-11"
    assert result["second_month"] == "2026-12"
