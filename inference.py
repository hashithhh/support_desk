from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI
from pydantic import TypeAdapter

from supportdesk_openenv.env import SupportDeskEnvManager, baseline_actions
from supportdesk_openenv.models import Action
from supportdesk_openenv.tasks import TASKS


def _emit(line: str) -> None:
    print(line, flush=True)


def _build_client() -> OpenAI | None:
    api_base_url = os.getenv("API_BASE_URL")
    model_name = os.getenv("MODEL_NAME")
    api_key = os.getenv("API_KEY") or os.getenv("HF_TOKEN")

    if not (api_base_url and model_name and api_key):
        return None

    return OpenAI(base_url=api_base_url, api_key=api_key)


def _choose_action_with_llm(
    client: OpenAI | None,
    model_name: str | None,
    observation: dict[str, Any],
    fallback_action: Action,
) -> Action:
    if client is None or not model_name:
        return fallback_action

    prompt = f"""
You are controlling a customer support OpenEnv environment.
Return exactly one next action as JSON only.

Valid action types:
- open_ticket
- search_policy
- set_priority
- route_ticket
- send_reply
- resolve_ticket

Observation:
{json.dumps(observation, indent=2)}
""".strip()

    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Return only valid JSON matching the action schema for the next best action. "
                        "Do not add markdown fences or explanations."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        content = response.choices[0].message.content or ""
        parsed = json.loads(content)
        return TypeAdapter(Action).validate_python(parsed)
    except Exception:
        return fallback_action


def main() -> None:
    manager = SupportDeskEnvManager()
    client = _build_client()
    model_name = os.getenv("MODEL_NAME")

    for task_id in TASKS:
        reset_response = manager.reset(task_id)
        episode_id = reset_response.episode_id
        _emit(f"[START] task={task_id} episode_id={episode_id}")

        step_count = 0
        observation = reset_response.observation.model_dump()
        for fallback_action in baseline_actions(task_id):
            step_count += 1
            action = _choose_action_with_llm(client, model_name, observation, fallback_action)
            step_response = manager.step(episode_id, action)
            observation = step_response.observation.model_dump()
            reward = step_response.reward
            done = str(step_response.done).lower()
            action_type = action.action_type
            _emit(
                f"[STEP] task={task_id} step={step_count} action={action_type} "
                f"reward={reward:.4f} done={done}"
            )

        grade = manager.grade(episode_id)
        _emit(
            f"[END] task={task_id} score={grade.score:.4f} "
            f"steps={step_count} passed={str(grade.passed).lower()}"
        )


if __name__ == "__main__":
    main()
