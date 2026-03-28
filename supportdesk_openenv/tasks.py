from __future__ import annotations

from supportdesk_openenv.models import (
    KnowledgeArticle,
    Priority,
    ResolutionCode,
    TaskDefinition,
    Team,
    TicketRecord,
)


TASKS: dict[str, TaskDefinition] = {
    "billing_duplicate_charge": TaskDefinition(
        task_id="billing_duplicate_charge",
        difficulty="easy",
        title="Duplicate annual subscription charge",
        description="Review a billing complaint and decide whether to approve a refund.",
        instruction=(
            "You are a support operations agent. Review the ticket, consult policy when useful, "
            "then set the correct priority, route the ticket to the right team, send a concise "
            "customer reply, and resolve the case with the correct resolution code."
        ),
        ticket=TicketRecord(
            ticket_id="T-1001",
            customer_name="Riya Malhotra",
            account_tier="pro",
            subject="Charged twice for annual renewal",
            message=(
                "I renewed our Pro plan yesterday and I can see two charges for the same annual "
                "subscription on my card. Please fix this and confirm when the refund is sent."
            ),
            region="IN",
            contract_notes=["Self-serve annual subscription.", "No prior refund abuse flags."],
            account_flags=["tenure_3_years"],
            recent_events=[
                "Payment processor shows two successful captures within 3 minutes.",
                "Renewal webhook retried once after client timeout.",
            ],
        ),
        knowledge_base=[
            KnowledgeArticle(
                article_id="KB-BILL-01",
                title="Duplicate billing policy",
                body=(
                    "If duplicate charges occur for the same subscription period and the processor "
                    "shows duplicate captures, billing may approve a full refund for the extra charge."
                ),
                tags=["billing", "refund", "duplicate_charge"],
            ),
            KnowledgeArticle(
                article_id="KB-BILL-02",
                title="Response expectations",
                body=(
                    "Customer replies should confirm the duplicate charge, mention the refund action, "
                    "and provide an expected settlement window of 5 to 7 business days."
                ),
                tags=["billing", "reply"],
            ),
        ],
        expected_priority=Priority.normal,
        expected_team=Team.billing,
        expected_resolution=ResolutionCode.refund_approved,
        required_article_ids=["KB-BILL-01"],
        reply_keyword_groups=[
            ["duplicate", "extra charge"],
            ["refund"],
            ["5", "7 business days"],
        ],
    ),
    "security_compromised_account": TaskDefinition(
        task_id="security_compromised_account",
        difficulty="medium",
        title="Enterprise account compromise",
        description="Handle a possible account takeover for an enterprise customer.",
        instruction=(
            "Investigate the ticket and recent events, use the policy notes, then make the correct "
            "escalation and customer communication. Security cases must be triaged carefully."
        ),
        ticket=TicketRecord(
            ticket_id="T-2408",
            customer_name="Northstar Health IT",
            account_tier="enterprise",
            subject="Unauthorized logins and exports",
            message=(
                "We saw logins from two unfamiliar countries overnight and a bulk export was triggered. "
                "We need immediate help locking this down."
            ),
            region="US",
            contract_notes=[
                "Enterprise Gold plan with 1-hour critical response SLA.",
                "Security incidents require documented containment steps.",
            ],
            account_flags=["hipaa_workload", "priority_sla"],
            recent_events=[
                "Admin login from Warsaw at 02:13 UTC.",
                "Admin login from Sao Paulo at 02:19 UTC.",
                "Bulk export job started at 02:21 UTC.",
            ],
        ),
        knowledge_base=[
            KnowledgeArticle(
                article_id="KB-SEC-01",
                title="Account takeover playbook",
                body=(
                    "For suspected compromise, mark urgent priority, route to Security Ops, force a "
                    "password reset, revoke active sessions, and advise enabling or validating MFA."
                ),
                tags=["security", "incident", "playbook"],
            ),
            KnowledgeArticle(
                article_id="KB-SEC-02",
                title="Enterprise incident communication",
                body=(
                    "Replies should mention immediate containment, the escalation owner, and the next "
                    "update window."
                ),
                tags=["security", "reply"],
            ),
        ],
        expected_priority=Priority.urgent,
        expected_team=Team.security_ops,
        expected_resolution=ResolutionCode.force_reset_and_escalate,
        required_article_ids=["KB-SEC-01"],
        reply_keyword_groups=[
            ["password reset", "reset your password"],
            ["revoke sessions", "signed out"],
            ["mfa", "multi-factor"],
        ],
    ),
    "logistics_missing_order_vip": TaskDefinition(
        task_id="logistics_missing_order_vip",
        difficulty="hard",
        title="VIP replacement with shipping credit",
        description="Resolve a missing order for a premium customer while honoring policy and SLA rules.",
        instruction=(
            "Use the ticket facts and policy notes to decide on priority, team ownership, compensation, "
            "and the final customer response. This case mixes logistics and customer success concerns."
        ),
        ticket=TicketRecord(
            ticket_id="T-7712",
            customer_name="Aanya Studio",
            account_tier="premium",
            subject="Launch-week order never arrived",
            message=(
                "Our branded launch kits were marked delivered three days ago, but nothing arrived. "
                "We have a creator event tomorrow and need a replacement immediately."
            ),
            region="AE",
            contract_notes=[
                "Premium customers receive expedited replacement shipping when carrier scan disputes exist.",
                "Event-critical orders may receive a goodwill shipping credit if delivery failure is confirmed.",
            ],
            account_flags=["vip_account", "launch_event_tomorrow"],
            recent_events=[
                "Carrier marked delivered without recipient signature.",
                "Warehouse still has 14 units available for same-day replacement dispatch.",
                "Customer success manager noted tomorrow's launch event is contract-critical.",
            ],
        ),
        knowledge_base=[
            KnowledgeArticle(
                article_id="KB-LOG-01",
                title="Missing package dispute policy",
                body=(
                    "If a premium or VIP customer disputes delivery and no signature is present, logistics "
                    "may dispatch a replacement immediately after stock confirmation."
                ),
                tags=["logistics", "replacement"],
            ),
            KnowledgeArticle(
                article_id="KB-LOG-02",
                title="Goodwill credit guidance",
                body=(
                    "When a missed delivery creates material event risk, customer success may add a shipping "
                    "credit alongside the replacement."
                ),
                tags=["credit", "customer_success"],
            ),
        ],
        expected_priority=Priority.high,
        expected_team=Team.logistics,
        expected_resolution=ResolutionCode.replacement_and_shipping_credit,
        required_article_ids=["KB-LOG-01", "KB-LOG-02"],
        reply_keyword_groups=[
            ["replacement", "reship"],
            ["expedited", "same-day"],
            ["shipping credit", "credit"],
        ],
    ),
}

