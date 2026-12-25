"""Send a reconstruction turn through an existing ChatGPT Codex login."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time


class SubscriptionError(RuntimeError):
    """The operator must resolve this transport failure before continuing a batch."""


def request(model, effort, messages, *, stop=None):
    # An empty cwd and explicitly disabled tools keep the benchmark files out of
    # the model context. Each turn receives the same public history as the HTTP path.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("OPENAI_") and k not in ("CODEX_API_KEY", "SCFE_API_KEY", "SCLE_API_KEY")}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        instructions = root / "instructions.txt"
        instructions.write_text(messages[0]["content"])
        answer = root / "answer.txt"
        command = ["codex", "exec", "--ignore-user-config", "--ignore-rules", "--ephemeral",
                   "--skip-git-repo-check", "--sandbox", "read-only", "--json", "--model", model,
                   "-c", 'forced_login_method="chatgpt"', "-c", 'model_provider="openai"',
                   "-c", "model_reasoning_effort=" + json.dumps(effort),
                   "-c", "model_instructions_file=" + json.dumps(str(instructions)),
                   "-c", "project_doc_max_bytes=0", "-c", 'web_search="disabled"',
                   "-c", "agents.enabled=false", "-c", "features.skip_host_skill_discovery=true",
                   "--output-last-message", str(answer)]
        for tool in ("plugins", "apps", "shell_tool", "unified_exec", "multi_agent",
                     "multi_agent_v2", "browser_use", "computer_use", "image_generation",
                     "view_image", "code_mode", "code_mode_host", "hooks", "memories"):
            command.extend(["-c", f"features.{tool}=false"])
        transcript = []
        image_count = 0
        for message in messages[1:]:
            content = message["content"]
            if isinstance(content, list):
                parts = []
                for item in content:
                    if item["type"] == "text":
                        parts.append(item["text"])
                    else:
                        image_count += 1
                        path = root / f"image-{image_count}.png"
                        path.write_bytes(base64.b64decode(item["image_url"]["url"].split(",", 1)[1],
                                                         validate=True))
                        command.extend(["--image", str(path)])
                        parts.append(f"[attached image {image_count}]")
                content = "\n".join(parts)
            transcript.append({"role": message["role"], "content": content})
        prompt = "Continue this reconstruction. Attached images are numbered in order.\n" + json.dumps(transcript)
        command.append("-")
        cwd = root / "empty"
        cwd.mkdir()
        for attempt in range(3):
            if stop is not None and stop.is_set():
                raise SubscriptionError("Codex request cancelled.")
            answer.unlink(missing_ok=True)
            try:
                result = subprocess.run(command, cwd=cwd, env=env, input=prompt, capture_output=True,
                                        text=True, timeout=3600)
            except (OSError, subprocess.TimeoutExpired) as error:
                raise SubscriptionError(f"Could not complete Codex request: {type(error).__name__}") from error
            try:
                events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
                if not all(isinstance(e, dict) for e in events):
                    raise ValueError("Expected Codex event objects")
            except ValueError as error:
                raise SubscriptionError("Invalid Codex event stream.") from error
            completed = [e for e in events if e.get("type") == "turn.completed"]
            for event in events:
                if event.get("type") in ("item.started", "item.completed"):
                    if event["item"]["type"] not in ("reasoning", "agent_message", "error"):
                        raise SubscriptionError("Unexpected Codex tool use; discarding this turn.")
            failed = any(e.get("type") == "turn.failed" for e in events)
            if result.returncode == 0 and not failed and len(completed) == 1 and answer.is_file():
                text = answer.read_text()
                if not text.strip():
                    raise SubscriptionError("Empty Codex reply.")
                return text, completed[0].get("usage")
            errors = [e.get("message") or e.get("error", {}).get("message", "")
                      for e in events if e.get("type") in ("error", "turn.failed")]
            detail = " ".join(errors) or result.stderr.strip()[-800:]
            delay = re.search(r"(?:retry|try again) (?:after|in) (\d+)\s*(second|minute)s?", detail, re.I)
            if attempt < 2 and not completed and delay and re.search(r"rate.limit|quota|429|usage limit", detail, re.I):
                seconds = max(1, int(delay[1]) * (60 if delay[2].lower() == "minute" else 1))
                if stop is None:
                    time.sleep(seconds)
                elif stop.wait(seconds):
                    raise SubscriptionError("Codex retry cancelled.")
                continue
            raise SubscriptionError(f"Codex request failed. {detail[:800]}")
