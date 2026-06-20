"""
Live Slack integration test.

Sends a real message to the configured Slack channel using the credentials
in .env. Run this manually to verify the Slack integration is working:

    pytest tests/test_slack_live.py -v -s

Skipped automatically if SLACK_BOT_TOKEN is not set in the environment.
"""

from __future__ import annotations

import pytest

from app.config import settings
from app.services.slack import post_escalation_to_slack


@pytest.mark.skipif(
    not settings.slack_bot_token,
    reason="SLACK_BOT_TOKEN not set — skipping live Slack test",
)
def test_slack_live_escalation_card():
    """
    Posts a real escalation card to the Slack channel and asserts that
    Slack returned a message timestamp (ts), confirming delivery.
    """
    ts = post_escalation_to_slack(
        session_id="test-session-live-001",
        urgency="high",
        sentiment="angry",
        intent="complaint",
        handoff_summary=(
            "Customer has been waiting 3 weeks for an order that tracking shows "
            "as delivered. They are requesting an immediate refund and have "
            "threatened to dispute the charge with their bank."
        ),
        recommended_action="Issue full refund immediately and open a lost parcel investigation with the courier.",
        customer_message="I have been waiting 3 weeks and tracking says delivered but I never got it. I want a refund NOW or I'm calling my bank.",
    )

    assert ts is not None, (
        "Slack returned None — check that the bot is invited to the channel "
        f"({settings.slack_escalation_channel}) and the token is valid."
    )
    print(f"\nSlack message posted successfully. ts={ts}")
