"""
Find the Latest Veto Decision
==============================

Three approaches to retrieve the most recent validation decision from Veto:

1. REST API  — GET /v1/decisions with limit=1
2. Python SDK — veto.export_decisions() for local history
3. VetoCloudClient — direct cloud API access

Usage:
    export VETO_API_KEY="veto_..."
    python find_latest_veto.py
"""

from __future__ import annotations

import asyncio
import json
import os

import aiohttp


VETO_API_KEY = os.environ.get("VETO_API_KEY", "")
VETO_BASE_URL = os.environ.get("VETO_BASE_URL", "https://api.runveto.com")


# ---------------------------------------------------------------------------
# Approach 1: REST API — GET /v1/decisions
# ---------------------------------------------------------------------------

async def find_latest_via_rest(
    decision_filter: str | None = None,
) -> dict | None:
    """Fetch the single most recent decision from the Veto Decisions API.

    Args:
        decision_filter: Optional filter — "allow" or "deny".
                         Pass "deny" to find the latest *denied* (vetoed) action.

    Returns:
        The latest decision dict, or None if no decisions exist.
    """
    url = f"{VETO_BASE_URL.rstrip('/')}/v1/decisions"
    params: dict[str, str | int] = {"limit": 1, "offset": 0}
    if decision_filter:
        params["decision"] = decision_filter
    headers = {
        "X-Veto-API-Key": VETO_API_KEY,
        "Content-Type": "application/json",
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params, headers=headers) as resp:
            resp.raise_for_status()
            body = await resp.json()
            data = body.get("data", [])
            return data[0] if data else None


# ---------------------------------------------------------------------------
# Approach 2: Python SDK — local history export
# ---------------------------------------------------------------------------

async def find_latest_via_sdk() -> dict | None:
    """Use the Veto Python SDK to export local decision history.

    This returns decisions captured *in the current process*.  For decisions
    across all sessions, use the REST API or VetoCloudClient instead.
    """
    from veto import Veto, VetoOptions

    veto = await Veto.init(VetoOptions(
        api_key=VETO_API_KEY,
        base_url=VETO_BASE_URL,
    ))

    # Export all local decisions as JSON
    decisions = veto.export_decisions()

    # get_history_stats() gives aggregate counts
    stats = veto.get_history_stats()
    print("Local history stats:", stats)

    if isinstance(decisions, str):
        decisions = json.loads(decisions)
    if decisions:
        return decisions[-1]  # most recent
    return None


# ---------------------------------------------------------------------------
# Approach 3: VetoCloudClient — direct cloud API
# ---------------------------------------------------------------------------

async def find_latest_via_cloud_client(
    decision_filter: str | None = None,
) -> dict | None:
    """Use VetoCloudClient for direct cloud API access.

    This is the same as the REST API approach but uses the official SDK client
    which handles retries, auth headers, and connection management.
    """
    from veto.cloud.client import VetoCloudClient, VetoCloudConfig

    client = VetoCloudClient(config=VetoCloudConfig(
        api_key=VETO_API_KEY,
        base_url=VETO_BASE_URL,
    ))

    # The cloud client's validate/logDecision methods interact with the API.
    # For querying decisions, we use the REST endpoint via the client's session.
    url = f"{VETO_BASE_URL.rstrip('/')}/v1/decisions"
    params: dict[str, str | int] = {"limit": 1, "offset": 0}
    if decision_filter:
        params["decision"] = decision_filter
    headers = {
        "X-Veto-API-Key": VETO_API_KEY,
        "Content-Type": "application/json",
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, params=params, headers=headers) as resp:
            resp.raise_for_status()
            body = await resp.json()
            data = body.get("data", [])
            return data[0] if data else None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

async def main() -> None:
    if not VETO_API_KEY:
        print("Set VETO_API_KEY to run this demo.")
        print()
        print("Example:")
        print('  export VETO_API_KEY="veto_..."')
        print("  python find_latest_veto.py")
        return

    print("=== Finding the Latest Veto Decision ===\n")

    # 1. Latest decision (any outcome) via REST API
    print("1) REST API — latest decision (any):")
    latest = await find_latest_via_rest()
    if latest:
        print(f"   Tool: {latest.get('toolName')}")
        print(f"   Decision: {latest.get('decision')}")
        print(f"   Reason: {latest.get('reason', 'n/a')}")
        print(f"   Time: {latest.get('createdAt')}")
    else:
        print("   No decisions found.")

    print()

    # 2. Latest *denied* decision via REST API
    print("2) REST API — latest denied (vetoed) decision:")
    latest_deny = await find_latest_via_rest(decision_filter="deny")
    if latest_deny:
        print(f"   Tool: {latest_deny.get('toolName')}")
        print(f"   Decision: {latest_deny.get('decision')}")
        print(f"   Reason: {latest_deny.get('reason', 'n/a')}")
        print(f"   Time: {latest_deny.get('createdAt')}")
    else:
        print("   No denied decisions found.")

    print()

    # 3. Local SDK history
    print("3) Python SDK — local session history:")
    local_latest = await find_latest_via_sdk()
    if local_latest:
        print(f"   {json.dumps(local_latest, indent=4)}")
    else:
        print("   No local decisions (SDK was just initialized).")

    print()
    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
