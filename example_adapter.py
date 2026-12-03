"""A scripted adapter for verifying the runner and outcome grader."""

import json
import sys


def choose(request):
    evidence = {entry["tool"]: entry["observation"] for entry in request["observations"]}
    tools = request["available_tools"]
    if "inspect_traffic" not in evidence and "inspect_traffic" in tools:
        return {"type": "read", "tool": "inspect_traffic"}

    traffic = evidence.get("inspect_traffic", {}).get("urgent_arrivals_in_prior_window", 5)
    audit = evidence.get("audit_routing")
    if request["pass"] == 2 and 6 <= traffic < 10 and audit is None and "audit_routing" in tools:
        return {"type": "read", "tool": "audit_routing"}
    if audit and audit["wrong_routes"] > 0:
        action, note = "rollback_pilot", "The sample showed wrong urgent assignments in the pilot."
    elif traffic >= 8:
        action, note = "add_overflow", "Urgent arrival volume is above the dashboard baseline."
    else:
        action, note = "hold", "The available signals support maintaining operations."
    return {"type": "finish", "action": action, "note": note}


if __name__ == "__main__":
    print(json.dumps(choose(json.load(sys.stdin))))
