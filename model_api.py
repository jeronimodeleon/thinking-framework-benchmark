"""Minimal structured-output clients for the repo's model and judge calls."""

from http.client import HTTPConnection, HTTPException
import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen


DEFAULT_OUTPUT_TOKENS = 1200
REQUEST_TIMEOUT_SECONDS = 90
ANTHROPIC_API_VERSION = "2026-10-21"


class ModelOutputError(ValueError):
    """A completed model call did not provide the requested object."""

    def __init__(self, message, *, metadata=None, raw_output=None):
        super().__init__(message)
        self.metadata = metadata
        self.raw_output = raw_output


class ModelRequestError(RuntimeError):
    """The provider request failed before a model output could be graded."""


class ModelReply(dict):
    """Keep provider metadata outside the structured response."""

    def __init__(self, value, metadata):
        super().__init__(value)
        self.metadata = metadata


def object_schema(properties):
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


def render_input(payload):
    return json.dumps(payload, ensure_ascii=False)


def local_settings():
    port = int(os.environ.get("LLAMA_CPP_PORT", "18764"))
    if not 1 <= port <= 65535:
        raise ValueError("LLAMA_CPP_PORT must be a valid TCP port.")
    return {
        "host": "127.0.0.1", "port": port, "timeout_seconds": 240,
        "sampling": {"temperature": 0.0, "seed": 2026, "cache_prompt": True, "stream": False},
    }


def local_client(model, max_tokens):
    """Require the loopback server to report the requested model alias."""
    settings = local_settings()

    def complete(payload, properties):
        body = {
            "model": model, "messages": [{"role": "user", "content": render_input(payload)}],
            "max_tokens": max_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "benchmark_reply", "strict": True, "schema": object_schema(properties)},
            },
            **settings["sampling"],
        }
        connection = HTTPConnection(settings["host"], settings["port"], timeout=settings["timeout_seconds"])
        try:
            connection.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise ModelRequestError(f"Local inference returned HTTP {response.status}.")
            result = json.loads(response.read())
            choice = result["choices"][0]
            content = choice["message"]["content"]
            if result.get("model") != model or not isinstance(content, str):
                raise ModelRequestError("The local response lacks the requested model alias or message.")
        except (OSError, HTTPException, KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
            raise ModelRequestError("Invalid or unavailable local inference response.") from error
        finally:
            connection.close()
        metadata = {
            "provider": "llama.cpp", "model": model, "response_id": result.get("id"),
            "usage": result.get("usage"), "stop_reason": choice.get("finish_reason"),
            "timings": result.get("timings"),
        }
        return parse_reply(content, metadata)

    return complete


def parse_reply(output, metadata):
    try:
        reply = json.loads(output)
    except ValueError as error:
        raise ModelOutputError(f"{metadata['provider']} did not return complete JSON for {metadata['model']}.",
                               metadata=metadata, raw_output=output) from error
    if not isinstance(reply, dict):
        raise ModelOutputError("The model must return a JSON object.", metadata=metadata, raw_output=output)
    return ModelReply(reply, metadata)


def make_client(spec, max_tokens=DEFAULT_OUTPUT_TOKENS, *, reasoning_effort=None):
    if max_tokens < 1:
        raise ValueError("The output token limit must be positive.")
    provider, separator, model = spec.partition(":")
    if reasoning_effort is not None and provider != "openai":
        raise ValueError("Explicit reasoning effort requires the OpenAI Responses API.")
    if not separator or provider not in {"openai", "anthropic", "llama.cpp"} or not model.strip():
        raise ValueError("Specify openai:MODEL_ID, anthropic:MODEL_ID or llama.cpp:ALIAS.")
    if provider == "llama.cpp":
        return local_client(model, max_tokens)

    variable = "OPENAI_API_KEY" if provider == "openai" else "ANTHROPIC_API_KEY"
    key = os.environ.get(variable)
    if not key:
        raise ValueError(f"Set {variable} for {provider} model calls.")

    def complete(payload, properties):
        schema = object_schema(properties)
        content = render_input(payload)
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        if provider == "openai":
            url = "https://api.openai.com/v1/responses"
            body = {
                "model": model, "input": content, "max_output_tokens": max_tokens, "store": False,
                "text": {"format": {"type": "json_schema", "name": "benchmark_reply",
                                    "schema": schema, "strict": True}},
            }
            if reasoning_effort is not None:
                body["reasoning"] = {"effort": reasoning_effort}
        else:
            url = "https://api.anthropic.com/v1/messages"
            headers["anthropic-version"] = ANTHROPIC_API_VERSION
            body = {
                "model": model, "messages": [{"role": "user", "content": content}],
                "max_tokens": max_tokens,
                "output_config": {"format": {"type": "json_schema", "schema": schema}},
            }
        request = Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
        try:
            with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                result = json.load(response)
        except HTTPError as error:
            raise ModelRequestError(f"{provider} returned HTTP {error.code} for {model}.") from error
        except (OSError, HTTPException) as error:
            raise ModelRequestError(f"{provider} request failed for {model}.") from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ModelRequestError(f"{provider} returned an invalid response envelope for {model}.") from error
        bad_envelope = f"{provider} returned an invalid response envelope for {model}."
        if not isinstance(result, dict) or result.get("error") or result.get("type") == "error":
            raise ModelRequestError(bad_envelope)

        details = result.get("incomplete_details") or {}
        if not isinstance(details, dict):
            raise ModelRequestError(bad_envelope)
        metadata = {
            "provider": provider, "model": result.get("model"), "response_id": result.get("id"),
            "usage": result.get("usage"), "status": result.get("status"),
            "stop_reason": result.get("stop_reason") or details.get("reason"),
        }
        if provider == "openai":
            rows = result.get("output")
            if (result.get("status") not in {"completed", "incomplete"} or not isinstance(rows, list)
                    or any(not isinstance(row, dict) for row in rows)):
                raise ModelRequestError(bad_envelope)
            parts = []
            for row in rows:
                if row.get("type") == "message":
                    content = row.get("content")
                    if not isinstance(content, list) or any(not isinstance(part, dict) for part in content):
                        raise ModelRequestError(bad_envelope)
                    parts.extend(part for part in content if part.get("type") == "output_text")
        else:
            content = result.get("content")
            if not isinstance(content, list) or any(not isinstance(part, dict) for part in content):
                raise ModelRequestError(bad_envelope)
            parts = [part for part in content if part.get("type") == "text"]
        if any(not isinstance(part.get("text"), str) for part in parts):
            raise ModelRequestError(bad_envelope)
        return parse_reply("".join(part["text"] for part in parts), metadata)

    return complete
