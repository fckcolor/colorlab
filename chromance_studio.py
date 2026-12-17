"""Chromance — Real-Time Helmholtz-Kohlrausch Broadcast Monitor & Color Science Studio.

Thin CLI launcher forwarding to the modular `colorlab.studio` package.

Run with:
    .venv/bin/python chromance_studio.py
"""

from __future__ import annotations

from colorlab.studio import (
    HTML_STUDIO,
    INIT_PAYLOAD,
    build_studio_html,
    compute_validated_state,
    main,
    parse_semver,
)

__all__ = [
    "HTML_STUDIO",
    "INIT_PAYLOAD",
    "build_studio_html",
    "compute_validated_state",
    "main",
    "parse_semver",
]

if __name__ == "__main__":
    main()
