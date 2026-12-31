"""Budget and reconcile short-context OpenAI Responses API token usage in USD."""

from collections import Counter
from math import isfinite

ROLES = ("small", "frontier")


def validate_settings(settings):
    models = settings["models"]
    if set(models) != set(ROLES) or len({models[role]["id"] for role in ROLES}) != 2:
        raise ValueError("Supply distinct small and frontier models.")
    for model in models.values():
        provider, _, name = model["id"].partition(":")
        if provider != "openai" or not name or any(c.isspace() for c in name):
            raise ValueError("The priced comparison requires openai:MODEL_ID for both roles.")
        rates = model["usd_per_million"]
        if any(type(rates[k]) not in (float, int) or not isfinite(rates[k]) or rates[k] < 0
               for k in ("input", "cached_input", "output")):
            raise ValueError("The three token rates must be finite and nonnegative.")
    if settings["reasoning_effort"] not in ("low", "medium", "high"):
        raise ValueError("Choose a common reasoning effort of low, medium or high.")
    counts = [settings["estimated_input_tokens"][k] for k in ("extract", "verify", "recheck", "final")]
    if (any(type(n) is not int or n < 1 for n in (*counts, settings["estimated_output_tokens"],
                                                 settings["max_output_tokens"]))
            or settings["estimated_output_tokens"] > settings["max_output_tokens"]):
        raise ValueError("Use positive token counts and keep estimated output within the cap.")


def price(rates, inputs, outputs, cached=0):
    return ((inputs - cached) * rates["input"] + cached * rates["cached_input"]
            + outputs * rates["output"]) / 1_000_000


def forecast(settings, slots, cases, repeats):
    """Project all scheduled calls once, without cache hits or early terminations."""
    per_arm = cases * repeats
    counts = Counter(stage for stages in slots.values() for stage in (*stages, "final"))
    calls = sum(counts.values()) * per_arm
    inputs = sum(settings["estimated_input_tokens"][k] * n for k, n in counts.items()) * per_arm
    outputs = calls * settings["estimated_output_tokens"]
    by_model = {}
    for role, model in settings["models"].items():
        rates = model["usd_per_million"]
        by_model[role] = {
            "calls": calls, "input_tokens": inputs, "output_tokens": outputs,
            "estimated_usd": round(price(rates, inputs, outputs), 6),
            "at_output_cap_usd": round(price(rates, inputs, calls * settings["max_output_tokens"]), 6),
        }
    return {
        "trajectories": len(slots) * per_arm * len(by_model),
        "calls": calls * len(by_model), "by_model": by_model,
        **{k: round(sum(m[k] for m in by_model.values()), 6)
           for k in ("estimated_usd", "at_output_cap_usd")},
    }


def usage_cost(attempts, rates):
    """The output token count already includes reasoning. Missing cache detail assumes no discount."""
    cost = 0.0
    priced = cache_unknown = 0
    for attempt in attempts:
        provider = attempt.get("provider") or {}
        usage = provider.get("usage")
        if provider.get("provider") != "openai" or not isinstance(usage, dict):
            continue
        inputs, outputs = usage.get("input_tokens"), usage.get("output_tokens")
        details = usage.get("input_tokens_details") or {}
        cached = details.get("cached_tokens") if isinstance(details, dict) else None
        if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
            continue
        if cached is None:
            cache_unknown += 1
            cached = 0
        if type(cached) is not int or not 0 <= cached <= inputs:
            continue
        cost += price(rates, inputs, outputs, cached)
        priced += 1
    return {
        "attempts": len(attempts), "priced": priced, "unknown_cache": cache_unknown,
        "unpriced": len(attempts) - priced,
        "reported_usage_usd": round(cost, 8) if priced else None,
    }
