"""Notify an explicitly configured Teams Workflows webhook after a CI failure."""

import json
import os
from urllib.request import Request, urlopen


def main():
    webhook = os.environ.get("TEAMS_WORKFLOW_WEBHOOK")
    if not webhook:
        print("Teams notification is not configured. The failed CI job remains the failure signal.")
        return
    base = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    run = os.environ.get("GITHUB_RUN_ID", "")
    text = f"Factory live contract failed: {base}/{repo}/actions/runs/{run}"
    payload = {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard", "version": "1.4",
                "body": [{"type": "TextBlock", "text": text, "wrap": True}],
            },
        }],
    }
    request = Request(webhook, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=15) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError("Teams rejected the contract failure notification.")
    print("Teams received the contract failure notification.")


if __name__ == "__main__":
    main()
