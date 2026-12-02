"""Write the OpenAPI spec to apps/web/openapi.json for frontend type generation."""

import json
import os
from pathlib import Path

os.environ.setdefault("DEV_AUTH_ENABLED", "true")

from app.main import create_app  # noqa: E402

out = Path(__file__).resolve().parents[2] / "web" / "openapi.json"
out.write_text(json.dumps(create_app().openapi(), indent=2) + "\n")
print(f"wrote {out}")
