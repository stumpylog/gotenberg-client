# SPDX-FileCopyrightText: 2023-present Trenton H <rda0128ou@mozmail.com>
#
# SPDX-License-Identifier: MPL-2.0
"""
MkDocs hooks for the documentation build.

docs/index.md pulls in README.md as a snippet. The README links to the published docs with absolute URLs, so those
links also work on PyPI and GitHub. Inside the docs site they should stay local, otherwise `mkdocs serve` sends you
to the deployed site, which may not have the page yet. This hook rewrites them into relative links.

It works on the rendered HTML because the snippet is only expanded during the Markdown conversion.
"""

from typing import Any

_PUBLISHED_DOCS = 'href="https://stumpylog.github.io/gotenberg-client/latest/'


def on_page_content(html: str, page: Any, **kwargs: Any) -> str:  # noqa: ARG001
    if page.file.src_uri != "index.md":
        return html
    return html.replace(_PUBLISHED_DOCS, 'href="./')
