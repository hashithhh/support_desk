from __future__ import annotations

import uuid

from supportdesk_openenv.models import (
    Action,
    EpisodeState,
    GradeBreakdown,
    GradeResponse,
    KnowledgeArticle,
    Observation,
    OpenTicketAction,
    Priority,
    ResolveTicketAction,
    ResetResponse,
    ResolutionCode,
    RouteTicketAction,
    SearchPolicyAction,
    SendReplyAction,
    SetPriorityAction,
    StepResponse,
    Team,
)
from supportdesk_openenv.tasks import TASKS


def _match_query(article: KnowledgeArticle, query: str) -> bool:
    haystack = " ".join([article.title, article.body, " ".join(article.tags)]).lower()
    return any(token for token in query.lower().split() if token in haystack)


def _keyword_group_covered(reply: str, group: list[str]) -> bool:
    lowered = reply.lower()
    return any(keyword.lower() in lowered for keyword in group)


def _strict_score(value: float) -> float:
    return round(min(max(value, 0.01), 0.99), 4)


class SupportDeskEnvManager:
    def __init__(self) -> None:
        self.episodes: dict[str, EpisodeState] = {}

    def reset(self, task_id: str | None = None) -> ResetResponse:
        selected_task_id = task_id or next(iter(TASKS))
        task = TASKS[selected_task_id]
        episode_id = str(uuid.uuid4())
        state = EpisodeState(episode_id=episode_id, task=task)
        self.episodes[episode_id] = state
        return ResetResponse(
            episode_id=episode_id,
            observation=self._build_observation(state),
            info={"message": f"Loaded task {task.task_id}."},
        )

    def step(self, episode_id: str, action: Action) -> StepResponse:
        state = self.episodes[episode_id]
        if state.done:
            return StepResponse(
                observation=self._build_observation(state),
                reward=0.0,
                done=True,
                truncated=False,
                info={"warning": "Episode already completed."},
            )

        previous_score = self._score_state(state).total
        self._apply_action(state, action)
        state.steps_taken += 1

        truncated = state.steps_taken >= state.task.max_steps and not state.done
        if truncated:
            state.done = True

        breakdown = self._score_state(state)
        state.total_reward = breakdown.total
        reward_delta = round(breakdown.total - previous_score, 4)

        return StepResponse(
            observation=self._build_observation(state),
            reward=reward_delta,
            done=state.done,
            truncated=truncated,
            info={
                "score": breakdown.total,
                "components": breakdown.model_dump(),
            },
        )

    def grade(self, episode_id: str) -> GradeResponse:
        state = self.episodes[episode_id]
        breakdown = self._score_state(state)
        notes: list[str] = []
        if breakdown.used_required_knowledge < 0.1:
            notes.append("Relevant policy was not consulted.")
        if breakdown.reply < 0.2:
            notes.append("Customer reply missed required policy details.")
        if breakdown.total >= 0.85:
            notes.append("Episode handled to production-ready quality.")
        return GradeResponse(
            episode_id=episode_id,
            task_id=state.task.task_id,
            score=breakdown.total,
            passed=breakdown.total >= 0.7,
            breakdown=breakdown,
            notes=notes,
        )

    def _apply_action(self, state: EpisodeState, action: Action) -> None:
        if isinstance(action, OpenTicketAction):
            if action.ticket_id == state.task.ticket.ticket_id:
                state.opened_ticket_id = action.ticket_id
                state.action_log.append(f"Opened ticket {action.ticket_id}.")
            else:
                state.action_log.append(f"Tried to open unknown ticket {action.ticket_id}.")
            return

        if isinstance(action, SearchPolicyAction):
            matches = [article for article in state.task.knowledge_base if _match_query(article, action.query)]
            state.last_search_results = matches
            state.search_history.append(action.query)
            for article in matches:
                if article.article_id in state.task.required_article_ids and article.article_id not in state.matched_article_ids:
                    state.matched_article_ids.append(article.article_id)
            state.action_log.append(f"Searched policy for '{action.query}'.")
            return

        if isinstance(action, SetPriorityAction):
            state.priority = action.priority
            state.action_log.append(f"Set priority to {action.priority.value}.")
            return

        if isinstance(action, RouteTicketAction):
            state.routed_team = action.team
            state.action_log.append(f"Routed ticket to {action.team.value}.")
            return

        if isinstance(action, SendReplyAction):
            state.drafted_reply = action.message
            state.action_log.append("Drafted customer reply.")
            return

        if isinstance(action, ResolveTicketAction):
            state.resolution_code = action.resolution_code
            state.done = True
            state.action_log.append(f"Resolved ticket with {action.resolution_code.value}.")
            return

    def _build_observation(self, state: EpisodeState) -> Observation:
        active_ticket = state.task.ticket if state.opened_ticket_id == state.task.ticket.ticket_id else None
        return Observation(
            task_id=state.task.task_id,
            instruction=state.task.instruction,
            available_ticket_ids=[state.task.ticket.ticket_id],
            active_ticket=active_ticket,
            search_results=state.last_search_results,
            recent_actions=state.action_log[-5:],
            score_so_far=round(state.total_reward, 4),
            steps_remaining=max(state.task.max_steps - state.steps_taken, 0),
        )

    def _score_state(self, state: EpisodeState) -> GradeBreakdown:
        opened_ticket = 0.05 if state.opened_ticket_id == state.task.ticket.ticket_id else 0.0

        if not state.task.required_article_ids:
            used_required_knowledge = 0.1
        else:
            matched = len(set(state.matched_article_ids) & set(state.task.required_article_ids))
            used_required_knowledge = round(0.1 * (matched / len(state.task.required_article_ids)), 4)

        priority = 0.15 if state.priority == state.task.expected_priority else 0.0
        routing = 0.2 if state.routed_team == state.task.expected_team else 0.0

        reply_score = 0.0
        if state.drafted_reply:
            covered = sum(
                1
                for group in state.task.reply_keyword_groups
                if _keyword_group_covered(state.drafted_reply, group)
            )
            if state.task.reply_keyword_groups:
                reply_score = round(0.2 * (covered / len(state.task.reply_keyword_groups)), 4)

        resolution = 0.3 if state.resolution_code == state.task.expected_resolution else 0.0
        total = round(opened_ticket + used_required_knowledge + priority + routing + reply_score + resolution, 4)
        return GradeBreakdown(
            opened_ticket=opened_ticket,
            used_required_knowledge=used_required_knowledge,
            priority=priority,
            routing=routing,
            reply=reply_score,
            resolution=resolution,
            total=_strict_score(total),
        )


def baseline_actions(task_id: str) -> list[Action]:
    if task_id == "billing_duplicate_charge":
        return [
            OpenTicketAction(action_type="open_ticket", ticket_id="T-1001"),
            SearchPolicyAction(action_type="search_policy", query="duplicate charge refund policy"),
            SetPriorityAction(action_type="set_priority", priority=Priority.normal),
            RouteTicketAction(action_type="route_ticket", team=Team.billing),
            SendReplyAction(
                action_type="send_reply",
                message=(
                    "We confirmed the duplicate extra charge and approved a refund for the second payment. "
                    "The refund should settle in 5 to 7 business days."
                ),
            ),
            ResolveTicketAction(
                action_type="resolve_ticket",
                resolution_code=ResolutionCode.refund_approved,
            ),
        ]

    if task_id == "security_compromised_account":
        return [
            OpenTicketAction(action_type="open_ticket", ticket_id="T-2408"),
            SearchPolicyAction(action_type="search_policy", query="account takeover urgent security ops mfa"),
            SetPriorityAction(action_type="set_priority", priority=Priority.urgent),
            RouteTicketAction(action_type="route_ticket", team=Team.security_ops),
            SendReplyAction(
                action_type="send_reply",
                message=(
                    "We are treating this as urgent. We have initiated a password reset, will revoke sessions, "
                    "and our security team is validating MFA on the account."
                ),
            ),
            ResolveTicketAction(
                action_type="resolve_ticket",
                resolution_code=ResolutionCode.force_reset_and_escalate,
            ),
        ]

    return [
        OpenTicketAction(action_type="open_ticket", ticket_id="T-7712"),
        SearchPolicyAction(action_type="search_policy", query="premium vip missing delivery replacement shipping credit"),
        SetPriorityAction(action_type="set_priority", priority=Priority.high),
        RouteTicketAction(action_type="route_ticket", team=Team.logistics),
        SendReplyAction(
            action_type="send_reply",
            message=(
                "We are dispatching a replacement order with expedited same-day shipping and adding a shipping credit "
                "because this missed delivery puts your event at risk."
            ),
        ),
        ResolveTicketAction(
            action_type="resolve_ticket",
            resolution_code=ResolutionCode.replacement_and_shipping_credit,
        ),
    ]
