"""Reconstruct a scene through a multimodal HTTP or subscription transport."""
import base64
from io import BytesIO
import json
import os
import time
from threading import Event
from uuid import uuid4

from PIL import Image
import requests

from .run import build, check_sandbox, sandbox_backend, write
from . import subscription

PROMPT = """Reconstruct the observed scene as one explicit Blender 4.5 Python program.
Use metres in the OpenCV target frame (+x right, +y down, +z forward). Set an integer
semantic_id from the complete supplied vocabulary on each visible mesh or its parent.
Use procedural meshes, materials and lighting. Never project the input image, retrieve
assets, use perception models, or read evaluation data. Start from an empty scene.
When calibration is absent, write camera_estimate.json containing a 3x3 K_rgb in pixels.
Use the supplied calibration unchanged when present. End the program with:
import sys
sys.path.insert(0, '/work')
from bridge import finish
finish()
Return only a JSON object with a "code" string containing the complete program.
After inspecting the previews, return a revised program or {"done": true}."""


def image_part(path):
    with Image.open(path) as image:
        stream = BytesIO()
        image.convert("RGB").save(stream, format="PNG")
    payload = base64.b64encode(stream.getvalue()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": "data:image/png;base64," + payload}}


def add_model_arguments(parser):
    parser.add_argument("--max-rounds", type=int, help="Maximum model turns per scene (default: model stops)")
    parser.add_argument("--max-consecutive-failures", type=int, default=3,
                        help="Stop after this many consecutive invalid revisions (0 disables this guard)")
    parser.add_argument("--transport", choices=("http", "codex"), default="http")
    parser.add_argument("--model", required=True)
    parser.add_argument("--base-url", help="Chat Completions endpoint (HTTP transport)")
    parser.add_argument("--reasoning-effort", help="Explicit model reasoning level, e.g. max")


def validate_model_arguments(parser, args):
    if args.max_rounds is not None and args.max_rounds < 1:
        parser.error("--max-rounds must be positive")
    if args.max_consecutive_failures < 0:
        parser.error("--max-consecutive-failures must be nonnegative")
    if args.transport == "http" and not args.base_url:
        parser.error("--base-url is required for HTTP generation")
    if args.transport == "codex" and (args.base_url or not args.reasoning_effort):
        parser.error("Codex requires --reasoning-effort and uses the ChatGPT subscription login")


def http_turn(url, headers, payload, stop):
    """Retry explicit transient statuses only. A timed-out POST may already be billed."""
    for attempt in range(3):
        if stop.is_set():
            raise OSError("HTTP request cancelled.")
        response = requests.post(url, headers=headers, timeout=300, json=payload)
        if response.status_code not in (429, 502, 503, 504) or attempt == 2:
            response.raise_for_status()
            break
        delay = response.headers.get("Retry-After", "")
        if delay and (not delay.isdecimal() or int(delay) > 300):
            response.raise_for_status()
        if stop.wait(max(1, int(delay)) if delay else 2 ** attempt):
            raise OSError("HTTP retry cancelled.")
    try:
        result = response.json()
    except ValueError as exc:
        raise OSError("Endpoint did not return JSON.") from exc
    if not isinstance(result, dict) or result.get("error") is not None:
        raise OSError("Endpoint returned an error or an invalid response.")
    choices = result.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise OSError("Endpoint returned no usable choices.")
    choice = choices[0]
    message = choice.get("message")
    finish = choice.get("finish_reason")
    if finish == "length":
        raise OSError("Model reply truncated. Check the output and context limits.")
    if finish == "content_filter":
        raise OSError("Endpoint filtered the model reply.")
    if finish not in (None, "stop"):
        raise OSError("Unsupported model completion type.")
    if not isinstance(message, dict) or message.get("refusal"):
        raise OSError("Missing message or model refusal.")
    answer = message.get("content")
    if not isinstance(answer, str) or not answer.strip():
        raise OSError("Empty or non-text model reply.")
    return answer, result.get("usage")


def session(args, destination=None, *, stop=None):
    stop = stop if stop is not None else Event()
    failure_limit = getattr(args, "max_consecutive_failures", 3)
    # A separate file for each attempt survives cleanup of the Blender scratch
    # directory. Never write the request, response, image data or credentials.
    journal = None
    if destination is not None:
        journal = destination.parent / "usage" / f"{destination.name}-{uuid4().hex}.jsonl"

    def record(event):
        if journal is not None:
            journal.parent.mkdir(parents=True, exist_ok=True)
            with journal.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(event, allow_nan=False) + "\n")
                stream.flush()
                os.fsync(stream.fileno())

    if args.max_rounds is not None and args.max_rounds < 1:
        raise ValueError("--max-rounds must be positive.")
    headers = {}
    if key := (os.environ.get("SCFE_API_KEY") or os.environ.get("SCLE_API_KEY")):
        headers["Authorization"] = "Bearer " + key
    transport = getattr(args, "transport", "http")
    effort = getattr(args, "reasoning_effort", None)

    def generate(root, task):
        if stop.is_set():
            raise OSError("Generation cancelled.")
        check_sandbox(root, args.blender)
        # Local paths identify data on the host. Models see view order and pixels only.
        public = dict(task, views=[{k: v for k, v in view.items() if k != "rgb"}
                                   for view in task["views"]])
        parts = [{"type": "text", "text": json.dumps(public)}]
        parts.extend(image_part(args.data / view["rgb"]) for view in task["views"])
        messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": parts}]
        last = None
        index = 0
        started = time.monotonic()
        turns = []
        failures = 0
        record(dict(event="start", model=args.model, effort=effort, transport=transport,
                    max_rounds=args.max_rounds, max_consecutive_failures=failure_limit))
        reason = "max_rounds"
        while args.max_rounds is None or index < args.max_rounds:
            index += 1
            label = root.parent.parent.name
            print(f"{label} round {index}: requesting {args.model}", flush=True)
            before = time.monotonic()
            try:
                if stop.is_set():
                    raise OSError("Generation cancelled.")
                if transport == "codex":
                    answer, usage = subscription.request(args.model, effort, messages, stop=stop)
                else:
                    payload = {"model": args.model, "messages": messages}
                    if effort:
                        payload["reasoning_effort"] = effort
                    url = args.base_url.rstrip("/") + "/chat/completions"
                    answer, usage = http_turn(url, headers, payload, stop)
            except (OSError, subscription.SubscriptionError) as exc:
                record(dict(event="stop", reason="cancelled" if stop.is_set() else "transport_error",
                            error=type(exc).__name__, rounds=index, valid_build=last is not None))
                raise
            turns.append({"round": index, "request_seconds": time.monotonic() - before, "usage": usage})
            record(dict(event="response", **turns[-1]))
            if stop.is_set():
                record(dict(event="stop", reason="cancelled", rounds=index, valid_build=last is not None))
                raise OSError("Generation cancelled.")
            messages.append({"role": "assistant", "content": answer})
            try:
                reply = json.loads(answer)
                if not isinstance(reply, dict):
                    raise ValueError("Return a JSON object containing code or done.")
                if reply.get("done") is True and last is not None:
                    print(f"{label} round {index}: model finished", flush=True)
                    reason = "model_done"
                    break
                code = reply.get("code")
                if not isinstance(code, str) or not code.strip():
                    raise ValueError("Supply a complete program before stopping.")
                attempt = root / f"round-{index}"
                attempt.mkdir()
                build(attempt, public, code, args.blender, isolated=True)
                previews = [image_part(attempt / "checks" / f"view_{i}.png")
                            for i in range(len(public["views"]))]
                failures = 0
                last = attempt
                print(f"{label} round {index}: preview ready", flush=True)
                feedback = [{"type": "text", "text": "Inspect these rendered views in input order."}, *previews]
            except (ValueError, RuntimeError, FileNotFoundError) as error:
                print(f"{label} round {index}: revision needed ({type(error).__name__})", flush=True)
                failures += 1
                if failure_limit and failures >= failure_limit:
                    reason = "consecutive_failures"
                    break
                feedback = [{"type": "text", "text": str(error)}]
            messages.append({"role": "user", "content": feedback})
        record(dict(event="stop", reason=reason, rounds=index, valid_build=last is not None))
        if last is None:
            raise RuntimeError(f"No valid scene was built in {index} rounds ({reason}).")
        if reason == "consecutive_failures":
            print(f"{label}: stopped after {failures} invalid revisions, using {last.name}", flush=True)
        write(last / "generation.json", dict(transport=transport, sandbox=sandbox_backend(), model_requested=args.model,
                                            reasoning_requested=effort, rounds=turns, stop=reason,
                                            max_rounds=args.max_rounds, max_consecutive_failures=failure_limit,
                                            usage_log=journal.name if journal else None,
                                            seconds=time.monotonic() - started))
        return last

    return generate
