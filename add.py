import os
import sys
import time

import requests

# ================= CONFIGURATION (from environment) =================
# These are loaded from the environment. Use a .env file + direnv to set them.
KARAKEEP_URL = os.environ.get("KARAKEEP_URL", "").rstrip("/")
KARAKEEP_API_KEY = os.environ.get("KARAKEEP_API_KEY", "")

# Set GITHUB_TOKEN (recommended) to import your own stars (incl. private),
# or just GITHUB_USERNAME to import a user's public stars.
GITHUB_USERNAME = os.environ.get("GITHUB_USERNAME", "")
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

REQUEST_DELAY_SECONDS = 0.5
# ====================================================================


def validate_config():
    errors = []
    if not KARAKEEP_URL:
        errors.append("KARAKEEP_URL is not set.")
    if not KARAKEEP_API_KEY:
        errors.append("KARAKEEP_API_KEY is not set.")
    if not GITHUB_TOKEN and not GITHUB_USERNAME:
        errors.append("Set either GITHUB_TOKEN (recommended) or GITHUB_USERNAME.")

    if errors:
        print("Configuration error:")
        for err in errors:
            print(f"  - {err}")
        print("\nSet these in your .env file (loaded via direnv). See README.md.")
        sys.exit(1)


def get_starred_repos():
    headers = {"Accept": "application/vnd.github+json"}

    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
        url = "https://api.github.com/user/starred?per_page=100"
    else:
        url = f"https://api.github.com/users/{GITHUB_USERNAME}/starred?per_page=100"

    repos = []

    while url:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            print(
                f"Error fetching GitHub stars: {response.status_code} - {response.text}"
            )
            break

        repos.extend(response.json())

        # Handle GitHub API pagination link headers
        url = response.links.get("next", {}).get("url")

        # Simple throttle between paginated GitHub requests.
        if url:
            time.sleep(REQUEST_DELAY_SECONDS)

    return repos


def karakeep_headers():
    return {
        "Authorization": f"Bearer {KARAKEEP_API_KEY}",
        "Content-Type": "application/json",
    }


def is_already_bookmarked(target_url):
    """Return True if the URL already exists in Karakeep.

    Uses the /bookmarks/check-url endpoint. If that endpoint is unavailable
    (older Karakeep), we assume it's not bookmarked and let creation proceed.
    """
    endpoint = f"{KARAKEEP_URL}/api/v1/bookmarks/check-url"
    try:
        res = requests.get(
            endpoint, headers=karakeep_headers(), params={"url": target_url}
        )
    except requests.RequestException:
        return False

    if res.status_code == 200:
        data = res.json()
        return bool(data.get("bookmarked"))

    # 404 -> endpoint not supported; anything else -> be safe and try to create.
    return False


def create_karakeep_bookmark(target_url):
    endpoint = f"{KARAKEEP_URL}/api/v1/bookmarks"
    payload = {"type": "link", "url": target_url}
    return requests.post(endpoint, json=payload, headers=karakeep_headers())


def resolve_target_url(repo):
    homepage = repo.get("homepage")
    repo_url = repo.get("html_url")

    if homepage and isinstance(homepage, str) and homepage.strip():
        target_url = homepage.strip()
        if not target_url.startswith(("http://", "https://")):
            target_url = f"https://{target_url}"
        return target_url

    return repo_url


def main():
    validate_config()

    print("Fetching starred repositories from GitHub...")
    repos = get_starred_repos()
    print(f"Found {len(repos)} starred repositories.\n")

    added = 0
    skipped = 0
    failed = 0

    for repo in repos:
        repo_name = repo.get("full_name")
        target_url = resolve_target_url(repo)

        if not target_url:
            print(f"Skipping {repo_name}: no usable URL.")
            skipped += 1
            continue

        if is_already_bookmarked(target_url):
            print(f"Skipping (already exists): {repo_name} -> {target_url}")
            skipped += 1
            continue

        print(f"Importing: {repo_name} -> {target_url}")
        res = create_karakeep_bookmark(target_url)

        if res.status_code in (200, 201):
            print("  \u2713 Added successfully")
            added += 1
        else:
            print(f"  \u2717 Failed ({res.status_code}): {res.text}")
            failed += 1

        # Small delay to let Karakeep's background crawling/tagging breathe.
        time.sleep(REQUEST_DELAY_SECONDS)

    print(
        f"\nFinished! Added {added}, skipped {skipped}, failed {failed} "
        f"(of {len(repos)} starred repos)."
    )


if __name__ == "__main__":
    main()
