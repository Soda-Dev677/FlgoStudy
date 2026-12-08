"""Common serialization for experiment summaries and traces."""

import json


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=lambda x: x.item()), encoding="utf-8")
