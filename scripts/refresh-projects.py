"""Refresh the curated project list using public repository and release metadata."""

import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

PROJECTS = (
    (
        "roblox-vfx-animation",
        "Roblox VFX Animation",
        "A skill for Claude Code and Codex that builds effects and character animation in Roblox Studio.",
    ),
    (
        "rojo-roblox-skill",
        "Structured Rojo",
        "Project scaffolding and architecture guidance for Roblox development with Rojo.",
    ),
    (
        "Intelegent-Document-Processing",
        "DocExtract",
        "Extracts structured data from invoices, purchase orders, and receipts with a local vision model.",
    ),
    (
        "Musictify",
        "Musictify",
        "A local-first desktop music player built with Rust and Tauri.",
    ),
)

START = "<!-- projects:start -->"
END = "<!-- projects:end -->"


def github_json(endpoint, *, missing_ok=False):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "kanzero-profile-project-refresh",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/repos/KanzeroG/{endpoint}"
    try:
        with urlopen(Request(url, headers=headers), timeout=15) as response:
            return json.load(response)
    except HTTPError as error:
        if missing_ok and error.code == 404:
            return None
        raise


def release_link(repo, release):
    if not release:
        return None

    url = release.get("html_url", "")
    parsed = urlsplit(url)
    path_prefix = f"/KanzeroG/{repo}/releases/tag/".lower()
    if (
        parsed.scheme == "https"
        and parsed.netloc == "github.com"
        and parsed.path.lower().startswith(path_prefix)
        and re.fullmatch(r"[A-Za-z0-9_.%/+~-]+", parsed.path)
        and not (parsed.query or parsed.fragment)
    ):
        return f"[Latest release]({url})"
    raise ValueError(f"Unexpected release URL for {repo}")


def render_projects():
    rows = []
    for repo, title, description in PROJECTS:
        info = github_json(repo)
        if info.get("private") or info.get("full_name", "").lower() != f"kanzerog/{repo}".lower():
            raise ValueError(f"Expected a public KanzeroG repository for {repo}")

        license_id = (info.get("license") or {}).get("spdx_id")
        release = github_json(f"{repo}/releases/latest", missing_ok=True)
        language = info.get("language")
        metadata = []
        if language and re.fullmatch(r"[A-Za-z0-9 .+#-]+", language):
            metadata.append(language)
        if license_id and license_id != "NOASSERTION" and re.fullmatch(r"[A-Za-z0-9.+-]+", license_id):
            metadata.append(license_id)
        link = release_link(repo, release)
        if link:
            metadata.append(link)

        suffix = f" <sub>· {' · '.join(metadata)}</sub>" if metadata else ""
        rows.append(
            f"- **[{title}](https://github.com/KanzeroG/{repo})**{suffix}<br>\n"
            f"  {description}"
        )
    return "\n\n".join(rows)


def main():
    readme = Path(__file__).resolve().parents[1] / "README.md"
    original = readme.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("Expected exactly one pair of project markers")
    before, remainder = original.split(START)
    _, after = remainder.split(END)
    updated = f"{before}{START}\n{render_projects()}\n{END}{after}"
    if updated != original:
        readme.write_text(updated, encoding="utf-8")
        print("Updated the selected projects in README.md.")
    else:
        print("Selected projects are up to date.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(f"Project refresh failed: {error}")
