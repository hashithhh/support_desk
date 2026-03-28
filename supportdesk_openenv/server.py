from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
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


def _homepage_html() -> str:
    task_rows = "".join(
        f"""
        <article class="task-card task-{task.difficulty}">
          <div class="task-meta">
            <span class="task-difficulty">{task.difficulty}</span>
            <span class="task-id">{task.task_id}</span>
          </div>
          <h3>{task.title}</h3>
          <p>{task.description}</p>
        </article>
        """
        for task in TASKS.values()
    )
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>SupportDesk OpenEnv</title>
    <style>
      :root {{
        --bg: #07111f;
        --bg-soft: #0d1b2d;
        --panel: rgba(8, 17, 31, 0.78);
        --panel-border: rgba(115, 210, 255, 0.22);
        --text: #f2f7ff;
        --muted: #9cb2cf;
        --line: rgba(255,255,255,0.1);
        --accent: #6ee7ff;
        --accent-2: #8bffb0;
        --accent-3: #ffc36b;
        --shadow: 0 24px 80px rgba(0, 0, 0, 0.35);
      }}
      * {{ box-sizing: border-box; }}
      html {{ scroll-behavior: smooth; }}
      body {{
        margin: 0;
        font-family: Georgia, "Times New Roman", serif;
        color: var(--text);
        background:
          radial-gradient(circle at top left, rgba(110, 231, 255, 0.14), transparent 28%),
          radial-gradient(circle at 85% 15%, rgba(139, 255, 176, 0.13), transparent 22%),
          linear-gradient(180deg, #08111e 0%, #07101b 44%, #050b14 100%);
      }}
      body::before {{
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        background-image:
          linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px),
          linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px);
        background-size: 52px 52px;
        mask-image: linear-gradient(180deg, rgba(255,255,255,0.35), transparent 78%);
      }}
      a {{ color: inherit; text-decoration: none; }}
      .shell {{
        width: min(1180px, calc(100vw - 32px));
        margin: 0 auto;
      }}
      .topbar {{
        position: sticky;
        top: 0;
        z-index: 20;
        backdrop-filter: blur(18px);
        background: rgba(6, 12, 22, 0.72);
        border-bottom: 1px solid rgba(255,255,255,0.08);
      }}
      .topbar-inner {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 18px;
        padding: 18px 0;
      }}
      .brand {{
        display: flex;
        align-items: center;
        gap: 14px;
      }}
      .brand-mark {{
        width: 14px;
        height: 14px;
        border-radius: 999px;
        background: linear-gradient(135deg, var(--accent), var(--accent-2));
        box-shadow: 0 0 22px rgba(110, 231, 255, 0.75);
      }}
      .brand-copy strong {{
        display: block;
        font-size: 0.82rem;
        letter-spacing: 0.22em;
        text-transform: uppercase;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .brand-copy span {{
        color: var(--muted);
        font-size: 0.92rem;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .nav-links {{
        display: flex;
        gap: 12px;
        flex-wrap: wrap;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .nav-links a {{
        padding: 10px 14px;
        border: 1px solid var(--line);
        border-radius: 999px;
        color: var(--muted);
        transition: transform 160ms ease, border-color 160ms ease, color 160ms ease, background 160ms ease;
      }}
      .nav-links a:hover {{
        transform: translateY(-2px);
        color: var(--text);
        border-color: rgba(110, 231, 255, 0.35);
        background: rgba(255,255,255,0.03);
      }}
      .hero {{
        min-height: calc(100svh - 73px);
        display: grid;
        align-items: center;
        padding: 56px 0 48px;
      }}
      .hero-grid {{
        display: grid;
        grid-template-columns: minmax(0, 1.15fr) minmax(290px, 0.85fr);
        gap: 32px;
        align-items: end;
      }}
      .eyebrow {{
        display: inline-flex;
        align-items: center;
        gap: 10px;
        padding: 10px 14px;
        border-radius: 999px;
        border: 1px solid rgba(110, 231, 255, 0.22);
        background: rgba(110, 231, 255, 0.08);
        color: var(--accent);
        font-size: 0.86rem;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        font-family: Arial, Helvetica, sans-serif;
      }}
      h1 {{
        margin: 18px 0 18px;
        font-size: clamp(3.2rem, 8vw, 7rem);
        line-height: 0.95;
        letter-spacing: -0.05em;
        max-width: 10ch;
      }}
      .hero-copy p {{
        margin: 0;
        max-width: 38rem;
        color: var(--muted);
        font-size: 1.1rem;
        line-height: 1.7;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .cta-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        margin-top: 28px;
      }}
      .cta {{
        padding: 14px 18px;
        border-radius: 999px;
        font-family: Arial, Helvetica, sans-serif;
        font-weight: 700;
        letter-spacing: 0.02em;
        transition: transform 180ms ease, box-shadow 180ms ease, background 180ms ease;
      }}
      .cta-primary {{
        color: #031019;
        background: linear-gradient(135deg, var(--accent), var(--accent-2));
        box-shadow: 0 16px 32px rgba(110, 231, 255, 0.22);
      }}
      .cta-secondary {{
        border: 1px solid var(--line);
        color: var(--text);
        background: rgba(255,255,255,0.03);
      }}
      .cta:hover {{
        transform: translateY(-3px);
      }}
      .signal-panel {{
        border: 1px solid var(--panel-border);
        background: linear-gradient(180deg, rgba(9, 20, 37, 0.88), rgba(8, 16, 28, 0.8));
        border-radius: 28px;
        padding: 26px;
        box-shadow: var(--shadow);
      }}
      .signal-panel small {{
        display: block;
        color: var(--muted);
        font-size: 0.78rem;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .score {{
        display: flex;
        justify-content: space-between;
        align-items: end;
        margin-top: 18px;
        margin-bottom: 24px;
      }}
      .score strong {{
        font-size: clamp(3rem, 8vw, 4.8rem);
        line-height: 1;
      }}
      .score span {{
        color: var(--accent-2);
        font-family: Arial, Helvetica, sans-serif;
        font-weight: 700;
      }}
      .metric-list {{
        display: grid;
        gap: 14px;
      }}
      .metric {{
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 8px;
        align-items: center;
        font-family: Arial, Helvetica, sans-serif;
        color: var(--muted);
      }}
      .metric-bar {{
        grid-column: 1 / -1;
        height: 8px;
        border-radius: 999px;
        background: rgba(255,255,255,0.06);
        overflow: hidden;
      }}
      .metric-fill {{
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, var(--accent), var(--accent-2));
      }}
      section {{
        padding: 44px 0;
      }}
      .section-kicker {{
        color: var(--accent);
        font-family: Arial, Helvetica, sans-serif;
        font-size: 0.8rem;
        letter-spacing: 0.18em;
        text-transform: uppercase;
      }}
      .section-heading {{
        display: grid;
        gap: 12px;
        margin-bottom: 24px;
      }}
      .section-heading h2 {{
        margin: 0;
        font-size: clamp(2rem, 4vw, 3.2rem);
        line-height: 1;
      }}
      .section-heading p {{
        margin: 0;
        color: var(--muted);
        max-width: 46rem;
        line-height: 1.7;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .proof-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 18px;
      }}
      .proof-block {{
        padding: 24px 0 18px;
        border-top: 1px solid rgba(255,255,255,0.1);
      }}
      .proof-block strong {{
        display: block;
        font-size: 2.5rem;
        margin-bottom: 10px;
      }}
      .proof-block p {{
        margin: 0;
        color: var(--muted);
        line-height: 1.6;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .task-grid {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 18px;
      }}
      .task-card {{
        padding: 22px;
        border-radius: 24px;
        background: rgba(255,255,255,0.025);
        border: 1px solid rgba(255,255,255,0.08);
        transition: transform 180ms ease, border-color 180ms ease, background 180ms ease;
      }}
      .task-card:hover {{
        transform: translateY(-4px);
        border-color: rgba(110, 231, 255, 0.25);
        background: rgba(255,255,255,0.045);
      }}
      .task-meta {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        align-items: center;
        margin-bottom: 16px;
        font-family: Arial, Helvetica, sans-serif;
        font-size: 0.82rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}
      .task-difficulty {{
        padding: 8px 10px;
        border-radius: 999px;
      }}
      .task-easy .task-difficulty {{ background: rgba(139, 255, 176, 0.14); color: var(--accent-2); }}
      .task-medium .task-difficulty {{ background: rgba(110, 231, 255, 0.14); color: var(--accent); }}
      .task-hard .task-difficulty {{ background: rgba(255, 195, 107, 0.14); color: var(--accent-3); }}
      .task-id {{ color: var(--muted); }}
      .task-card h3 {{
        margin: 0 0 10px;
        font-size: 1.4rem;
      }}
      .task-card p {{
        margin: 0;
        color: var(--muted);
        font-family: Arial, Helvetica, sans-serif;
        line-height: 1.7;
      }}
      .detail-layout {{
        display: grid;
        grid-template-columns: 1.08fr 0.92fr;
        gap: 18px;
      }}
      .detail-panel, .endpoint-panel {{
        border-radius: 28px;
        border: 1px solid rgba(255,255,255,0.08);
        background: rgba(255,255,255,0.025);
        padding: 24px;
      }}
      .detail-panel ul, .endpoint-panel ul {{
        list-style: none;
        padding: 0;
        margin: 18px 0 0;
        display: grid;
        gap: 12px;
        font-family: Arial, Helvetica, sans-serif;
      }}
      .detail-panel li, .endpoint-panel li {{
        display: flex;
        justify-content: space-between;
        gap: 12px;
        padding-bottom: 12px;
        border-bottom: 1px solid rgba(255,255,255,0.08);
        color: var(--muted);
      }}
      .detail-panel li strong, .endpoint-panel li strong {{
        color: var(--text);
      }}
      .footer-cta {{
        margin: 32px 0 72px;
        padding: 28px;
        border-radius: 30px;
        background:
          linear-gradient(135deg, rgba(110, 231, 255, 0.14), rgba(139, 255, 176, 0.1)),
          rgba(255,255,255,0.03);
        border: 1px solid rgba(110, 231, 255, 0.18);
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 18px;
      }}
      .footer-cta p {{
        margin: 6px 0 0;
        color: var(--muted);
        font-family: Arial, Helvetica, sans-serif;
      }}
      .reveal {{
        opacity: 0;
        transform: translateY(16px);
        animation: reveal 700ms ease forwards;
      }}
      .delay-1 {{ animation-delay: 100ms; }}
      .delay-2 {{ animation-delay: 180ms; }}
      .delay-3 {{ animation-delay: 260ms; }}
      @keyframes reveal {{
        to {{
          opacity: 1;
          transform: translateY(0);
        }}
      }}
      @media (max-width: 980px) {{
        .hero-grid, .proof-grid, .task-grid, .detail-layout {{
          grid-template-columns: 1fr;
        }}
        .hero {{
          min-height: auto;
          padding-top: 36px;
        }}
        h1 {{ max-width: 12ch; }}
        .footer-cta {{
          flex-direction: column;
          align-items: flex-start;
        }}
      }}
      @media (max-width: 640px) {{
        .shell {{
          width: min(100vw - 20px, 1180px);
        }}
        .topbar-inner {{
          align-items: flex-start;
          flex-direction: column;
        }}
        .nav-links {{
          width: 100%;
        }}
        .nav-links a {{
          flex: 1 1 140px;
          text-align: center;
        }}
        .signal-panel, .detail-panel, .endpoint-panel, .task-card {{
          border-radius: 22px;
        }}
      }}
    </style>
  </head>
  <body>
    <header class="topbar">
      <div class="shell topbar-inner">
        <a class="brand" href="/">
          <span class="brand-mark"></span>
          <span class="brand-copy">
            <strong>SupportDesk OpenEnv</strong>
            <span>Customer support triage environment</span>
          </span>
        </a>
        <nav class="nav-links">
          <a href="#tasks">Tasks</a>
          <a href="#design">Design</a>
          <a href="/docs">Open API Docs</a>
          <a href="/tasks">Live Tasks JSON</a>
        </nav>
      </div>
    </header>

    <main class="shell">
      <section class="hero">
        <div class="hero-grid">
          <div class="hero-copy">
            <div class="eyebrow reveal">Real-world agent evaluation</div>
            <h1 class="reveal delay-1">Support operations, scored like an environment.</h1>
            <p class="reveal delay-2">
              This Space turns customer support triage into a deterministic OpenEnv-style workflow:
              inspect tickets, consult policy, assign urgency, route ownership, draft the response,
              and resolve with the right outcome code.
            </p>
            <div class="cta-row reveal delay-3">
              <a class="cta cta-primary" href="/docs">Launch Docs</a>
              <a class="cta cta-secondary" href="/baseline">Run Baseline Endpoint</a>
            </div>
          </div>

          <aside class="signal-panel reveal delay-2">
            <small>Verified signal</small>
            <div class="score">
              <strong>1.00</strong>
              <span>average baseline</span>
            </div>
            <div class="metric-list">
              <div class="metric">
                <span>Task coverage</span>
                <strong>3/3</strong>
                <div class="metric-bar"><div class="metric-fill" style="width:100%"></div></div>
              </div>
              <div class="metric">
                <span>Reward shaping</span>
                <strong>dense</strong>
                <div class="metric-bar"><div class="metric-fill" style="width:92%"></div></div>
              </div>
              <div class="metric">
                <span>Deployment state</span>
                <strong>live</strong>
                <div class="metric-bar"><div class="metric-fill" style="width:100%"></div></div>
              </div>
            </div>
          </aside>
        </div>
      </section>

      <section>
        <div class="section-heading">
          <span class="section-kicker">Hackathon readiness</span>
          <h2>Built for judging, not just for demos.</h2>
          <p>
            The environment uses typed actions, deterministic graders, and partial-progress rewards so an
            agent can be evaluated on observable decision quality rather than vague free-form output.
          </p>
        </div>
        <div class="proof-grid">
          <article class="proof-block">
            <strong>3</strong>
            <p>Tasks spanning easy, medium, and hard operational cases across billing, security, and logistics.</p>
          </article>
          <article class="proof-block">
            <strong>6</strong>
            <p>Typed actions covering ticket opening, policy retrieval, priority assignment, routing, reply, and resolution.</p>
          </article>
          <article class="proof-block">
            <strong>1.0</strong>
            <p>Deterministic baseline score with reproducible grading and transparent component breakdowns.</p>
          </article>
        </div>
      </section>

      <section id="tasks">
        <div class="section-heading">
          <span class="section-kicker">Task suite</span>
          <h2>Three production-style support scenarios.</h2>
          <p>
            Each task supplies the ticket, knowledge snippets, expected decisions, and response requirements
            needed for objective scoring.
          </p>
        </div>
        <div class="task-grid">
          {task_rows}
        </div>
      </section>

      <section id="design">
        <div class="detail-layout">
          <article class="detail-panel">
            <div class="section-heading">
              <span class="section-kicker">Environment design</span>
              <h2>Clear state, useful rewards, deterministic grading.</h2>
              <p>
                Episodes track the open ticket, knowledge usage, selected priority, routed team,
                drafted customer reply, final resolution, and reward accumulation.
              </p>
            </div>
            <ul>
              <li><strong>Observation space</strong><span>instruction, active ticket, search results, action log, score, steps</span></li>
              <li><strong>Reward shaping</strong><span>partial credit for correct ticket, knowledge, priority, routing, reply, resolution</span></li>
              <li><strong>State lifecycle</strong><span>fresh reset, stepwise transition, explicit terminal resolution</span></li>
              <li><strong>Grader quality</strong><span>0.0–1.0 breakdown with reproducible rule-based scoring</span></li>
            </ul>
          </article>

          <aside class="endpoint-panel">
            <div class="section-heading">
              <span class="section-kicker">Live surface</span>
              <h2>Everything is reachable now.</h2>
              <p>
                Use the website for overview, the docs for interaction, and the JSON endpoints for direct evaluation.
              </p>
            </div>
            <ul>
              <li><strong>GET /tasks</strong><span>enumerate all tasks</span></li>
              <li><strong>POST /reset</strong><span>create a fresh episode</span></li>
              <li><strong>POST /step</strong><span>apply one typed action</span></li>
              <li><strong>GET /state/{'{'}episode_id{'}'}</strong><span>inspect current state</span></li>
              <li><strong>POST /grader</strong><span>compute the final score</span></li>
              <li><strong>POST /baseline</strong><span>run the heuristic baseline</span></li>
            </ul>
          </aside>
        </div>
      </section>

      <section class="footer-cta">
        <div>
          <span class="section-kicker">Next move</span>
          <h2>Inspect the environment or run it like a judge would.</h2>
          <p>Open the interactive docs, inspect the action schema, or call the baseline endpoint directly from this live Space.</p>
        </div>
        <div class="cta-row">
          <a class="cta cta-primary" href="/docs">Open Docs</a>
          <a class="cta cta-secondary" href="/action_schema">Action Schema</a>
        </div>
      </section>
    </main>
  </body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def root() -> HTMLResponse:
    return HTMLResponse(_homepage_html())


@app.get("/api")
def api_root() -> dict[str, str]:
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
