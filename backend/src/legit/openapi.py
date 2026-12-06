"""Prints the OpenAPI schema. Run with: python -m legit.openapi > ../openapi.json"""

from __future__ import annotations

import json

from legit.main import create_app

if __name__ == "__main__":
    print(json.dumps(create_app().openapi(), indent=2))
