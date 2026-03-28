from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import TypeAdapter

from supportdesk_openenv.env import SupportDeskEnvManager, baseline_actions
from supportdesk_openenv.models import (
    Action,
    BaselineResponse,
    BaselineTaskScore,
    GradeRequest,
    GradeResponse,
    ResetRequest,
    ResetResponse,
    StateResponse,
    StepRequest,
    StepResponse,
    TaskSummary,
)
from supportdesk_openenv.tasks import TASKS

app = FastAPI(
    title="SupportDesk OpenEnv",
    description="A deterministic customer support triage environment for agent evaluation.",
    version="0.1.0",
)
manager = SupportDeskEnvManager()


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": "SupportDesk OpenEnv",
        "status": "ok",
        "docs": "/docs",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/tasks", response_model=list[TaskSummary])
def tasks() -> list[TaskSummary]:
    return [
        TaskSummary(
            task_id=task.task_id,
            difficulty=task.difficulty,
            title=task.title,
            description=task.description,
        )
        for task in TASKS.values()
    ]


@app.post("/reset", response_model=ResetResponse)
def reset(request: ResetRequest | None = None) -> ResetResponse:
    task_id = request.task_id if request else None
    if task_id is not None and task_id not in TASKS:
        raise HTTPException(status_code=404, detail=f"Unknown task_id: {task_id}")
    return manager.reset(task_id=task_id)


@app.post("/step", response_model=StepResponse)
def step(request: StepRequest) -> StepResponse:
    if request.episode_id not in manager.episodes:
        raise HTTPException(status_code=404, detail="Unknown episode_id")
    return manager.step(request.episode_id, request.action)


@app.get("/state/{episode_id}", response_model=StateResponse)
def state(episode_id: str) -> StateResponse:
    if episode_id not in manager.episodes:
        raise HTTPException(status_code=404, detail="Unknown episode_id")
    return StateResponse(episode_id=episode_id, state=manager.episodes[episode_id])


@app.post("/grader", response_model=GradeResponse)
def grader(request: GradeRequest) -> GradeResponse:
    if request.episode_id not in manager.episodes:
        raise HTTPException(status_code=404, detail="Unknown episode_id")
    return manager.grade(request.episode_id)


@app.get("/action_schema")
def action_schema() -> dict[str, object]:
    return TypeAdapter(Action).json_schema()


@app.post("/baseline", response_model=BaselineResponse)
def baseline() -> BaselineResponse:
    task_scores: list[BaselineTaskScore] = []
    for task_id in TASKS:
        reset_response = manager.reset(task_id)
        episode_id = reset_response.episode_id
        steps = 0
        for action in baseline_actions(task_id):
            manager.step(episode_id, action)
            steps += 1
        grade = manager.grade(episode_id)
        task_scores.append(BaselineTaskScore(task_id=task_id, score=grade.score, steps=steps))

    average_score = round(sum(item.score for item in task_scores) / len(task_scores), 4)
    return BaselineResponse(average_score=average_score, task_scores=task_scores)
