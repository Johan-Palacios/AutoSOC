"""Queue worker whose effects are limited to the experimental store and mock channel."""
from .http import RemoteError


def step(store, kind, *, model=None, notification=None, event_id=None):
    job = store.claim(kind, event_id=event_id)
    if not job:
        return False
    alert = job["envelope"]
    payload = alert["payload"]
    output, receipt = None, None
    try:
        if kind == "analyze":
            if model is None:
                raise RemoteError("analysis_disabled")
            evidence = {job["evidence"]["id"]: {
                "source_rule_id": payload["source_rule_id"],
                "source_level": payload["source_level"],
                "normalized_severity": payload["normalized_severity"],
            }}
            output, _ = model.analyze(payload["alert_id"], evidence)
        elif kind == "notify":
            if notification is None or not job["synthetic"]:
                raise RemoteError("no_simulated_notification_transport")
            receipt = notification.send(str(job["event_id"]), payload["normalized_severity"], "analysis_pending")
    except RemoteError as error:
        max_attempts = 2 if kind == "analyze" else 3
        retry_delay = max(error.retry_after, 2 ** job["attempts"]) if error.retryable and job["attempts"] < max_attempts else None
        store.finish(job, error=str(error), retry_delay=retry_delay)
    else:
        store.finish(job, output=output, receipt=receipt)
    return True
