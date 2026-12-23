"""Hybrid alert triage: deterministic filter, bounded loop, fixed fallback."""

MAX_TURNS = 3          # Atlan runs about three reasoning cycles before escalating
BUDGET_USD = 0.10      # spend ceiling per alert
COST_PER_TURN = 0.02   # replace with real usage figures from your API responses

ALERTS = [
    {"id": 1, "source": "cron", "message": "nightly backup finished OK"},
    {"id": 2, "source": "api", "message": "TimeoutError in /sync after 30s"},
    {"id": 3, "source": "api", "message": "intermittent 502 from payments"},
]

def prefilter(alert):
    """Deterministic, costs nothing. Returns a verdict, or None for the loop."""
    message = alert["message"].lower()
    if alert["source"] == "cron" or "finished ok" in message:
        return {"cause": "known-benign pattern", "next_step": "close", "via": "filter"}
    return None

def checker(diagnosis):
    """External judge: a diagnosis must name a cause and a concrete next step."""
    return bool(diagnosis.get("cause")) and bool(diagnosis.get("next_step"))

def model_next_step(alert, history):
    """Stub standing in for the model call. Swap in a real API call here."""
    if "timeout" in alert["message"].lower():
        return {"cause": "client timeout on /sync", "next_step": "raise limit to 60s"}
    return {"cause": "", "next_step": ""}   # the stub cannot close this one

def fallback_workflow(alert):
    """Fixed path, no model: always produces a defensible answer."""
    return {"cause": "unresolved by agent", "next_step": "page on-call with raw alert",
            "via": "fallback"}

def triage(alert):
    verdict = prefilter(alert)
    if verdict is not None:
        return verdict                                   # most alerts stop here
    history, spent = [], 0.0
    for turn in range(MAX_TURNS):
        diagnosis = model_next_step(alert, history)
        history.append(diagnosis)
        spent += COST_PER_TURN
        if checker(diagnosis):
            diagnosis["via"] = "loop, turn %d" % (turn + 1)
            return diagnosis                             # exit 1: checker passed
        if len(history) >= 2 and history[-1] == history[-2]:
            break                                        # exit 2: spinning
        if spent > BUDGET_USD:
            break                                        # exit 3: over budget
    return fallback_workflow(alert)                      # every other exit lands here

if __name__ == "__main__":
    for alert in ALERTS:
        print(alert["id"], triage(alert))
