import random
import string
from datetime import datetime


def _random_suffix(length: int = 6) -> str:
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))


def unique_name(prefix: str = "AutoTest") -> str:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return f"{prefix} {timestamp}-{_random_suffix()}"


def random_contact_name() -> str:
    first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Dana", "Riley"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Davis"]
    return f"{random.choice(first_names)} {random.choice(last_names)}"


def random_description() -> str:
    templates = [
        "Auto-generated test partner for QA purposes.",
        "Test description created by automation suite.",
        "QA test entry - safe to delete.",
        "Automated test data - do not use in production.",
    ]
    return random.choice(templates)