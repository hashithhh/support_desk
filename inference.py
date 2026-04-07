from __future__ import annotations

from supportdesk_openenv.env import SupportDeskEnvManager, baseline_actions
from supportdesk_openenv.tasks import TASKS


def _emit(line: str) -> None:
    print(line, flush=True)


def main() -> None:
    manager = SupportDeskEnvManager()

    for task_id in TASKS:
        reset_response = manager.reset(task_id)
        episode_id = reset_response.episode_id
        _emit(f"[START] task={task_id} episode_id={episode_id}")

        step_count = 0
        for action in baseline_actions(task_id):
            step_count += 1
            step_response = manager.step(episode_id, action)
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
