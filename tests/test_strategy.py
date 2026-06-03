from kalshi_bitcoin_index_mm.index_replication import replicate_index
from kalshi_bitcoin_index_mm.models import Contract, ContractType, InventoryState
from kalshi_bitcoin_index_mm.momentum import momentum_state
from kalshi_bitcoin_index_mm.quoting import build_quote_plan, inventory_shift, z_signal_shift
from kalshi_bitcoin_index_mm.risk import RiskConfig


def test_positive_momentum_creates_positive_signal_shift():
    state = momentum_state([100, 101, 102, 103, 105, 108], short_span=2, long_span=5)
    assert state.z_score > 0
    assert z_signal_shift(state) > 0


def test_inventory_shift_reduces_more_yes_buying():
    cfg = RiskConfig(max_inventory=10)
    long_yes = InventoryState(yes_inventory=8, no_inventory=0)
    assert inventory_shift(long_yes, cfg) > 0


def test_index_replication_uses_contract_hints():
    contracts = [
        Contract("A", ContractType.ABOVE, 0.70, 0.74, lower=100000, depth=2.0),
        Contract("B", ContractType.BELOW, 0.25, 0.30, upper=100000, depth=2.0),
    ]
    index = replicate_index(contracts, anchor_level=100000)
    assert index.level > 100000
    assert index.confidence > 0


def test_quote_plan_halts_on_inventory_limit():
    contract = Contract("A", ContractType.ABOVE, 0.40, 0.45, lower=100000, expiry_minutes=60)
    index = replicate_index([contract], anchor_level=101000)
    momentum = momentum_state([100000, 100200, 100500])
    inventory = InventoryState(yes_inventory=50, no_inventory=0)
    plan = build_quote_plan(contract, index, momentum, inventory, RiskConfig(max_inventory=50))
    assert plan.status == "halt"
    assert "inventory" in plan.reason
