# karakeep-github-stars

Import your GitHub starred repositories into a [Karakeep](https://karakeep.app)
instance. For each starred repo it bookmarks the project's **homepage** if one is
set, otherwise the **GitHub repo URL**.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- [direnv](https://direnv.net/)

## Setup

1. **Install dependencies** (creates a virtualenv in `.venv/`)

   ```sh
   uv sync
   ```

2. **Create a Karakeep API key** in the Karakeep web UI under
   **Settings → API Keys**.

3. **Create a GitHub token** (recommended) at
   https://github.com/settings/tokens — no special scopes are needed for your
   own stars. Alternatively, skip the token and just use a username to import
   public stars. Usage limits are higher with token.

4. **Configure environment variables** in `.env`:

   ```sh
   KARAKEEP_URL=https://your-karakeep-instance.com   # no trailing slash
   KARAKEEP_API_KEY=your_karakeep_api_key
   GITHUB_USERNAME=your_github_username              # for public stars
   GITHUB_TOKEN=your_github_token                    # recommended
   ```

   Set `GITHUB_TOKEN` (imports your own stars, including private) or
   `GITHUB_USERNAME` (imports that user's public stars).

5. **Allow direnv** to load `.env`:

   ```sh
   direnv allow
   ```

## Usage

```sh
uv run add.py
```

The script prints each import and a summary of added / skipped / failed at the end.

## Notes

- `.env` holds secrets and is git-ignored.
- Dedupe uses Karakeep's `/bookmarks/check-url` endpoint. On older Karakeep
  versions without it, dedupe is skipped and creation proceeds normally.
- The script sleeps briefly between requests (`REQUEST_DELAY_SECONDS`, default
  `0.5`) to avoid hitting rate limits.
