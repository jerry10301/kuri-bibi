"""
Stop a Google Cloud project's spending at its budget.

A budget alone only sends email. This function listens to the budget's Pub/Sub
notifications and, once the month's cost reaches the budget, unlinks the project from
its billing account, which stops every paid service in it (Cloud Run included). Link
billing again in the console to bring the project back.

Cost data reaches the budget a few hours late, so the final spend can pass the budget a
little before this runs.
"""

import base64
import json
import os

import functions_framework
from google.cloud import billing_v1

PROJECT = os.environ["PROJECT_ID"]


@functions_framework.cloud_event
def stop_billing(event) -> None:
    """Unlink billing when a budget notification says the cost reached the budget."""
    data = json.loads(base64.b64decode(event.data["message"]["data"]).decode())
    cost, budget = float(data.get("costAmount", 0)), float(data.get("budgetAmount", 0))
    if budget <= 0 or cost < budget:
        print(f"cost {cost} of budget {budget}: nothing to do")
        return
    client = billing_v1.CloudBillingClient()
    name = f"projects/{PROJECT}"
    if not client.get_project_billing_info(name=name).billing_enabled:
        print("billing already disabled")
        return
    client.update_project_billing_info(name=name, project_billing_info=billing_v1.ProjectBillingInfo(billing_account_name=""))
    print(f"cost {cost} reached budget {budget}: billing disabled for {PROJECT}")
