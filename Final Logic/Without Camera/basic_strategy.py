# basic_strategy.py
# Basic strategy for 4–8 decks with H17/S17 toggle, DAS toggle, and late surrender.
# With card counting deviations (Illustrious 18, Hi-Lo system).

TEN_SET = {"10", "Jack", "Queen", "King"}

def upcard_value(rank: str) -> int:
    if rank == "Ace":
        return 11
    if rank in TEN_SET:
        return 10
    return {"Two":2, "Three":3, "Four":4, "Five":5, "Six":6,
            "Seven":7, "Eight":8, "Nine":9}[rank]

def hand_total_and_soft(hand) -> tuple[int, bool]:
    total = sum(card[2] for card in hand)
    aces = sum(1 for card in hand if card[0] == "Ace")
    soft = False
    while total > 21 and aces:
        total -= 10
        aces -= 1
    raw = sum(11 if c[0] == "Ace" else c[2] for c in hand)
    if raw == total and any(c[0] == "Ace" for c in hand):
        soft = True
    return total, soft

def is_pair(hand) -> bool:
    return len(hand) == 2 and hand[0][2] == hand[1][2]

def pair_rank(hand) -> int:
    r = hand[0][0]
    return 11 if r == "Ace" else (10 if r in TEN_SET else upcard_value(r))

def _surrender_recommendation(total: int, dealer_val: int, rules: dict) -> bool:
    if not rules.get("late_surrender", False):
        return False
    if total == 16 and dealer_val in (9, 10, 11):
        return True
    if total == 15 and dealer_val == 10:
        return True
    return False

def _hard_total_action(total: int, dealer_val: int):
    if total <= 8: return "HIT"
    if total == 9: return "DOUBLE" if 3 <= dealer_val <= 6 else "HIT"
    if total == 10: return "DOUBLE" if 2 <= dealer_val <= 9 else "HIT"
    if total == 11: return "DOUBLE"
    if total == 12: return "STAND" if 4 <= dealer_val <= 6 else "HIT"
    if 13 <= total <= 16: return "STAND" if 2 <= dealer_val <= 6 else "HIT"
    return "STAND"

def _soft_total_action(total: int, dealer_val: int, h17: bool):
    if total in (13, 14):
        return "DOUBLE" if 5 <= dealer_val <= 6 else "HIT"
    if total in (15, 16):
        return "DOUBLE" if 4 <= dealer_val <= 6 else "HIT"
    if total == 17:
        return "DOUBLE" if 3 <= dealer_val <= 6 else "HIT"
    if total == 18:
        if 3 <= dealer_val <= 6: return "DOUBLE"
        if dealer_val in (2, 7, 8): return "STAND"
        if dealer_val in (9, 10): return "HIT"
        return "HIT" if h17 else "STAND"
    return "STAND"

def _pair_action(pair_v: int, dealer_val: int, rules: dict):
    das = rules.get("double_after_split", True)
    if pair_v == 11: return "SPLIT"
    if pair_v == 10: return "STAND"
    if pair_v == 9: return "SPLIT" if dealer_val in (2,3,4,5,6,8,9) else "STAND"
    if pair_v == 8: return "SPLIT"
    if pair_v == 7: return "SPLIT" if 2 <= dealer_val <= 7 else "HIT"
    if pair_v == 6: return "SPLIT" if 3 <= dealer_val <= 6 else "HIT"
    if pair_v == 5: return "DOUBLE" if 2 <= dealer_val <= 9 else "HIT"
    if pair_v == 4:
        if das and dealer_val in (5,6): return "SPLIT"
        return "HIT"
    if pair_v in (2,3):
        if das and 4 <= dealer_val <= 7: return "SPLIT"
        return "HIT" if dealer_val in (2,3,8,9,10,11) else "SPLIT"
    return "HIT"

def _respect_constraints(base_action: str, *, can_double: bool, can_split: bool, rules: dict, hand, total: int, dealer_val: int, h17: bool):
    if base_action == "SPLIT" and not can_split:
        t, soft = hand_total_and_soft(hand)
        base_action = _soft_total_action(t, dealer_val, h17) if soft else _hard_total_action(t, dealer_val)
    if base_action == "DOUBLE" and not can_double:
        base_action = "STAND" if total >= 19 else "HIT"
    return base_action

# --------- COUNTING DEVIATIONS (Illustrious 18) ----------
def _counting_deviation(total, dealer_val, soft, true_count: float | None):
    """Return a deviation action if applicable, else None"""
    if true_count is None:
        return None

    # Insurance
    #if dealer_val == 11:
    #    return "TAKE INSURANCE" if true_count >= 3 else "DECLINE INSURANCE"

    # Hard totals
    if not soft:
        if total == 16 and dealer_val == 10 and true_count >= 0: return "STAND"
        if total == 15 and dealer_val == 10 and true_count >= 4: return "STAND"
        if total == 10 and dealer_val == 10 and true_count >= 4: return "DOUBLE"
        if total == 12 and dealer_val == 3 and true_count >= 2: return "STAND"
        if total == 12 and dealer_val == 2 and true_count >= 3: return "STAND"
        if total == 11 and dealer_val == 11 and true_count >= 1: return "DOUBLE"
        if total == 9 and dealer_val == 2 and true_count >= 1: return "DOUBLE"
        if total == 10 and dealer_val == 11 and true_count >= 4: return "DOUBLE"
        if total == 10 and dealer_val == 9 and true_count >= 4: return "DOUBLE"
        if total == 9 and dealer_val == 7 and true_count >= 3: return "DOUBLE"
        if total == 16 and dealer_val == 9 and true_count >= 5: return "STAND"
        if total == 13 and dealer_val == 2 and true_count < -1: return "HIT"
        if total == 12 and dealer_val == 4 and true_count < 0: return "HIT"
        if total == 12 and dealer_val == 5 and true_count < -2: return "HIT"
        if total == 12 and dealer_val == 6 and true_count < -1: return "HIT"
        if total == 13 and dealer_val == 3 and true_count < -2: return "HIT"
        if total == 15 and dealer_val == 9 and true_count >= 5: return "STAND"

    return None

# --------- MAIN FUNCTION ----------
def get_basic_advice(hand, dealer_upcard_rank: str, rules: dict, *,
                     is_first_action: bool, can_split_now: bool, can_double_now: bool,
                     true_count: float = None) -> str:
    dealer_val = upcard_value(dealer_upcard_rank)
    total, soft = hand_total_and_soft(hand)
    h17 = rules.get("dealer_hits_soft_17", True)

    if is_first_action and _surrender_recommendation(total, dealer_val, rules):
        return "SURRENDER"

    if is_pair(hand):
        base = _pair_action(pair_rank(hand), dealer_val, rules)
        action = _respect_constraints(base_action=base, can_double=can_double_now, can_split=can_split_now,
                                      rules=rules, hand=hand, total=total, dealer_val=dealer_val, h17=h17)
    else:
        base = _soft_total_action(total, dealer_val, h17) if soft else _hard_total_action(total, dealer_val)
        action = _respect_constraints(base_action=base, can_double=can_double_now, can_split=False,
                                      rules=rules, hand=hand, total=total, dealer_val=dealer_val, h17=h17)

    # Check for deviation
    deviation = _counting_deviation(total, dealer_val, soft, true_count)

    if deviation and deviation != action:
        return f"Basic = {action}, Deviation = {deviation} (TC {true_count:+.1f})"
    else:
        return action
    
# --------- INSURANCE ADVICE (separate from main strategy) ----------
def get_insurance_advice(true_count: float) -> str:
    """
    Returns a simple insurance recommendation based on the true count (Hi-Lo system).
    +3 or higher -> TAKE INSURANCE
    Below +3 -> DECLINE INSURANCE
    """
    if true_count >= 3:
        return f"TAKE INSURANCE (TC {true_count:+.1f})"
    else:
        return f"DECLINE INSURANCE (TC {true_count:+.1f})"

