import logging
import time

from app import config

log = logging.getLogger("uvicorn.error")


class ConsoleSender:
    def __init__(self):
        self.fail = False
        self.sent = 0

    def send(self, submission_id, widget_id):
        if self.fail:
            raise ConnectionError("mail server unreachable (forced)")
        self.sent += 1
        log.info("NOTIFY sent confirmation for submission %s (widget %s)", submission_id, widget_id)


sender = ConsoleSender()


def notify_with_retries(submission_id, widget_id, sleep=time.sleep):
    for attempt in range(1, config.NOTIFY_MAX_ATTEMPTS + 1):
        try:
            sender.send(submission_id, widget_id)
            return True
        except Exception as e:
            log.warning("notify attempt %d/%d failed for submission %s: %s",
                        attempt, config.NOTIFY_MAX_ATTEMPTS, submission_id, e)
            if attempt < config.NOTIFY_MAX_ATTEMPTS:
                sleep(config.NOTIFY_BACKOFF_SECONDS * 2 ** (attempt - 1))
    log.error("ALERT: notification permanently failed for submission %s", submission_id)
    return False