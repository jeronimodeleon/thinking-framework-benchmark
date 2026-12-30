"""Checkpoint model attempts and retain their inputs and provider measurements."""

from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from time import perf_counter

from model_api import ModelOutputError, ModelRequestError, object_schema, render_input

RECEIVED_STATUSES = {"completed", "invalid_output"}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def locked_artifact(path):
    """Serialize writes to an artifact even when its inode is replaced."""
    if path is None:
        yield
        return
    with path.with_name(path.name + ".lock").open("a+b") as file:
        try:
            if os.name == "nt":
                import msvcrt

                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError(f"Could not lock {path}. Check for another active writer.") from error
        yield


def write_artifact(path, data, *, pretty=False):
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                prefix=f".{path.name}.", delete=False) as file:
            temporary = Path(file.name)
            json.dump(data, file, ensure_ascii=False, indent=2 if pretty else None,
                      separators=None if pretty else (",", ":"))
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def checkpointer(path, artifact):
    lock = Lock()

    @contextmanager
    def checkpoint():
        with lock:
            yield
            if path is not None:
                write_artifact(path, artifact)

    return checkpoint


def decode_answer(reply, properties):
    output = {"answer": reply.get("answer")}
    if not isinstance(output["answer"], str) or not output["answer"].strip():
        raise ModelOutputError("The step must return a nonempty answer.")
    for key, schema in properties.items():
        if key == "answer":
            continue
        value = reply.get(key)
        if "enum" in schema and value not in schema["enum"]:
            raise ModelOutputError(f"The response must select an available {key}.")
        if schema["type"] == "array" and (
            not isinstance(value, list)
            or any(not isinstance(item, str) or (key == "findings" and not item.strip()) for item in value)
        ):
            raise ModelOutputError(f"The response must provide a list of {key} IDs.")
        output[key] = value
    return output


def recorded_call(complete, request, properties, decode, attempts, checkpoint, **context):
    """Reuse completed responses and retain failed or interrupted attempts on retry."""
    schema = object_schema(properties)
    if attempts:
        previous = attempts[-1]
        if previous["request"] != request or previous["schema"] != schema:
            raise ValueError("An attempted call has different frozen inputs.")
        if previous["status"] in {"completed", "invalid_output"}:
            return previous
    attempt = {
        **context,
        "status": "in_progress",
        "started_at": utc_now(),
        "request": request,
        "schema": schema,
        "input_bytes": len(render_input(request).encode("utf-8")),
    }
    with checkpoint():
        if attempts and attempts[-1]["status"] == "in_progress":
            attempts[-1]["status"] = "interrupted"
        attempts.append(attempt)

    started = perf_counter()
    reply = None
    failure = {}
    try:
        reply = complete(request, properties)
        if not isinstance(reply, dict):
            raise ModelOutputError("The model must return a JSON object.")
        decoded = {"status": "completed", "output": decode(reply)}
    except ModelOutputError as error:
        decoded = {"status": "invalid_output", "error": str(error)}
        failure = {"provider": error.metadata, "reply": error.raw_output}
    except ModelRequestError as error:
        decoded = {"status": "request_error", "error": str(error)}
    seconds = perf_counter() - started
    with checkpoint():
        attempt.update(
            **decoded,
            seconds=seconds,
            finished_at=utc_now(),
            provider=getattr(reply, "metadata", failure.get("provider")),
            reply=reply if reply is not None else failure.get("reply"),
        )
    return attempt


def attempt_totals(attempts):
    """Sum reported tokens within each provider and model with explicit coverage."""
    usage_by_model = {}
    for attempt in attempts:
        provider = attempt.get("provider")
        if not provider:
            continue
        model = provider["provider"], provider.get("model")
        totals = usage_by_model.setdefault(model, {
            "provider": model[0], "model": model[1], "responses": 0, "usage_responses": 0, "tokens": {},
        })
        totals["responses"] += 1
        usage = provider.get("usage")
        if not isinstance(usage, dict):
            continue
        totals["usage_responses"] += 1
        token_fields = {key: value for key, value in usage.items() if type(value) is int}
        for field, value in usage.items():
            if isinstance(value, dict):
                token_fields.update({f"{field}.{key}": count for key, count in value.items()
                                     if type(count) is int})
        for field, count in token_fields.items():
            tally = totals["tokens"].setdefault(field, {"total": 0, "responses": 0})
            tally["total"] += count
            tally["responses"] += 1
    return {
        "attempts": len(attempts),
        "statuses": {status: sum(attempt["status"] == status for attempt in attempts)
                     for status in ("completed", "invalid_output", "request_error", "in_progress", "interrupted")},
        "measured_call_seconds": sum(attempt.get("seconds", 0) for attempt in attempts),
        "usage_by_model": list(usage_by_model.values()),
    }


def resolved_models(attempts):
    """Count model identities only for calls with a received result."""
    models = Counter()
    for attempt in attempts:
        if attempt["status"] in RECEIVED_STATUSES:
            model = (attempt.get("provider") or {}).get("model")
            models[model if isinstance(model, str) and model else None] += 1
    return {"responses": sum(models.values()), "unknown": models.pop(None, 0), "models": dict(models)}
