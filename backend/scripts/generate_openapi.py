from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("HALO__APP_ENV", "dev")

with patch("halo.api.app._init_dbos"):
    from halo.api.app import create_app

    app = create_app()

output = Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"
with open(output, "w") as f:
    json.dump(app.openapi(), f, indent=2)

print(f"OpenAPI spec written to {output}")
