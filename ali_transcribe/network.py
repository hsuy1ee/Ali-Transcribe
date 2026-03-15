from __future__ import annotations

import os

PROXY_ENV_KEYS = (
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
)


def apply_proxy_policy(bypass_proxy: bool) -> None:
    if not bypass_proxy:
        return

    for key in PROXY_ENV_KEYS:
        os.environ.pop(key, None)

    # requests reads env proxy vars, so force local process direct connection.
    os.environ["NO_PROXY"] = "*"
    os.environ["no_proxy"] = "*"
