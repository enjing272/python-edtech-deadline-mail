import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.edtech_service import DeadlineNotice, InfraiClient, deliver_notice


def main() -> None:
    recipient = os.environ.get("DEMO_EMAIL_TO")
    domain = os.environ.get("SENDING_DOMAIN")
    if not recipient or not domain:
        raise SystemExit("Set DEMO_EMAIL_TO and SENDING_DOMAIN")
    client = InfraiClient()
    notice = DeadlineNotice(recipient, "A learner", "Python Foundations", "Friday 18:00 UTC")
    print(deliver_notice(client, notice, domain))


if __name__ == "__main__":
    main()
