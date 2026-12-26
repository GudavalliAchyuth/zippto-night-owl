import json
import pytest
from src.chat import reply
from src.evidence import TITLES
from src.questions import FILES
from src.metrics_chat import cube


@pytest.mark.parametrize("n", range(1, 13))
def test_official(n):
    result = reply(TITLES[n - 1])
    assert result["qid"] == n and result["sql"] == reply(f"Q{n}")["sql"]
    assert result["sql"] == reply("show SQL", result)["sql"]
    assert "SELECT" in result["sql"].upper()
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize(
    "q,value",
    [
        ("How much do we lose per night order?", "−₹21.52"),
        ("total night loss", "−₹631,513.43"),
        ("Which city lost the most money at night?", "Gurugram"),
        ("net GMV since launch", "₹95,121,024.41"),
        ("Day vs night AOV", "₹575.30 vs ₹475.08"),
        ("Night orders", "29,343"),
        ("Night orders in Mumbai week 3", "1,133"),
        ("total orders all 16 weeks", "316,981"),
        ("orders before launch", "143,255"),
        ("Orders on September 28", "3,077"),
        ("orders at 12 am", "12,281"),
        ("Orders from 12 am to 4 am", "29,343"),
        ("night share", "16.89%"),
        ("night repeat rate", "85.72%"),
        ("unique night customers", "8,968"),
        ("how many users placed 2 or more night orders", "7,687"),
        ("how many customers were assigned free delivery", "21,098"),
        ("night orders per assigned user for control", "0.6501"),
        ("night conversion for free delivery", "21.53%"),
        ("night revenue per order", "₹113.71"),
        ("night cost per order", "₹135.23"),
        ("average night delivery fee", "₹11.58"),
        ("night rider cost per order", "₹58.00"),
        ("night refund rate", "2.72%"),
        ("refunded orders at night", "1,357"),
        ("day late orders", "48,247"),
        ("night on time", "80.31%"),
        ("How many orders used NIGHT15?", "5,317"),
        ("orders SAVE15", "25,832"),
        ("Top 3 night stores by orders", "SBEN01"),
        ("how many orders to break even", "42,308 orders"),
        ("Bengaluru break even", "10,431 orders"),
        ("What if we add ₹10?", "−₹338,083.43"),
        ("what if volume grows 20%", "−₹345,636.63"),
        ("forecast", "14,152 night orders"),
        ("daytime spillover", "3.439 vs 3.437"),
        ("Did free delivery work?", "+14.85% frequency"),
        ("how much did free delivery cost us", "−₹263,248"),
        ("novelty effect", "22.37% → 7.46%"),
        ("How many duplicate rows?", "3,691"),
        ("raw UTC timestamps", "102,224"),
    ],
)
def test_prompt(q, value):
    result = reply(q)
    assert result["value"] == value
    json.dumps(result, allow_nan=False)


def test_follow_up():
    one = reply("night orders in Mumbai week 3")
    two = reply("week 4 instead", one)
    assert two["value"] == "1,074"
    assert "Mumbai" in two["scope"] and "Night" in two["scope"]
    assert "Mumbai" not in reply("day AOV", two)["scope"]


def test_catalogue():
    for name in FILES:
        r = reply("Show " + name)
        assert "table" in r, name
        json.dumps(r, allow_nan=False)


@pytest.mark.parametrize(
    "q",
    [
        "orders in Delhi",
        "orders week 9",
        "Q13",
        "forecast for Mumbai",
        "orders by product",
        "customers at 2 am",
        "What is the weather?",
        "show customer id",
        "delete orders",
        "repeat rate by store",
        "orders on 2026-12-30",
    ],
)
def test_limits(q):
    assert "error" in reply(q)


def test_private_fields():
    assert not {"order_id", "customer_id", "rider_id", "customer_key"} & set(
        cube().columns
    )


def test_nested_comparison():
    result = reply("Weekly night orders by city")
    assert len(result["rows"]) == 32
    assert sum(int(row[1].replace(",", "")) for row in result["rows"]) == 29343
    assert "table" in reply("orders and GMV by city")
    assert reply("what is the night delivery fee")["value"] == "₹25 control · ₹0 free"
    assert reply("night orders in Atlantis week 3").get("error")
    assert reply("night orders at 01:15").get("error")
    assert reply("shirt orders by product").get("error")
