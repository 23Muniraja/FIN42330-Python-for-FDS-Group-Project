"""
Choices for the profile fields, shared by the profile cards and the "My profile" pop-up, and the
goal rules (v1.14): which goals have a target, how a regular investment plan (SIP) is stored.
Plain Python, no Streamlit, so it can be tested.
"""

OCCUPATIONS = ["Student", "Employed full-time", "Employed part-time", "Self-employed",
               "Looking for work", "Retired", "Other"]
GENDERS = ["Prefer not to say", "Female", "Male", "Non-binary", "Other"]
GOALS = ["Building general savings", "House or rent deposit", "Further education", "Retirement", "Not sure yet"]
TARGET_GOALS = ("House or rent deposit", "Further education", "Retirement")   # only these ask for a target
SIP_FREQUENCIES = ["Monthly", "Annual"]
LEGACY_GOALS = {"Travel or a big purchase": "Not sure yet"}                   # removed in v1.14
GOAL_KEYS = ("goal", "start_amount", "sip", "sip_frequency", "sip_amount", "target_amount", "target_year", "monthly")


def index_of(options: list, value, default: int = 0) -> int:
    return options.index(value) if value in options else default


def current_goal(profile: dict | None) -> str | None:
    """The saved goal, with a removed goal mapped to its replacement."""
    goal = (profile or {}).get("goal")
    return LEGACY_GOALS.get(goal, goal)


def goal_has_target(goal: str | None) -> bool:
    return goal in TARGET_GOALS


def profile_has_target(profile: dict | None) -> bool:
    """True only for a goal that has a target AND a saved target value and year."""
    p = profile or {}
    return (goal_has_target(current_goal(p)) and p.get("target_amount") is not None
            and p.get("target_year") is not None)


def sip_settings(profile: dict | None) -> dict:
    """
    The regular investment plan as {"sip": bool, "frequency": "Monthly"|"Annual", "amount": float}.
    An older profile only has "monthly": it becomes a monthly plan (or "No" when that was 0).
    """
    p = profile or {}
    if "sip" in p:
        yes = p["sip"] == "Yes"
        return {"sip": yes, "frequency": p.get("sip_frequency", "Monthly") if yes else "Monthly",
                "amount": float(p.get("sip_amount", 0) or 0) if yes else 0.0}
    old = float(p.get("monthly", 0) or 0)
    return {"sip": old > 0, "frequency": "Monthly", "amount": old}


def monthly_equivalent(profile: dict | None) -> float:
    """The regular amount per month (an annual amount is spread over 12 months)."""
    s = sip_settings(profile)
    if not s["sip"]:
        return 0.0
    return s["amount"] / 12 if s["frequency"] == "Annual" else s["amount"]


def goal_fields(goal: str, start: float, sip: bool, frequency: str = "Monthly", amount: float = 0.0,
                target: float | None = None, year: int | None = None) -> dict:
    """The goal part of a profile. Target fields only for a goal with a target; SIP fields only when SIP is Yes."""
    fields = {"goal": goal, "start_amount": float(start), "sip": "Yes" if sip else "No"}
    if sip:
        fields.update(sip_frequency=frequency, sip_amount=float(amount))
    if goal_has_target(goal):
        fields.update(target_amount=float(target), target_year=int(year))
    return fields


def goal_error(goal: str, start: float, target: float | None) -> str | None:
    """A message if the goal cannot be saved. The target rule only applies where a target exists."""
    if goal_has_target(goal) and target is not None and target <= start:
        return "Your target should be bigger than the amount you start with."
    return None


def merge_goal(profile: dict | None, fields: dict) -> dict:
    """The profile with its old goal fields removed (so no stale target or SIP stays) and the new ones added."""
    kept = {k: v for k, v in (profile or {}).items() if k not in GOAL_KEYS}
    return {**kept, **fields}


def top_up_default(profile: dict | None) -> float:
    """A starting value for 'new money to add': the regular amount if there is one, else 100."""
    s = sip_settings(profile)
    return s["amount"] if s["sip"] and s["amount"] > 0 else 100.0
