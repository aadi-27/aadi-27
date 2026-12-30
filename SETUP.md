# Install your interactive GitHub profile

This package replaces the earlier static design. It is configured for **aadi-27** and should be uploaded to the public repository **aadi-27/aadi-27** (not a new arbitrary repository).

## 1. Put the files in your GitHub profile repository

If you do not already have it, create a public repository named `aadi-27` at https://github.com/new. Initialize it with a README if you prefer.

**Recommended on your Ubuntu machine:** extract this ZIP into a temporary directory, then copy its contents into a clone of your profile repository.

```bash
# Replace this with the path to your downloaded ZIP.
unzip aadi-27-interactive-profile.zip -d ~/profile-files
git clone https://github.com/aadi-27/aadi-27.git ~/aadi-27-profile
cd ~/aadi-27-profile
cp -a ~/profile-files/aadi-profile/. .
git status
git add README.md SETUP.md profile.json assets scripts docs tests .github .gitignore
git commit -m "Build animated interactive security profile"
git push origin main
```

If the repository already exists locally, use that clone instead. Review and back up any existing README or other files before copying over them. The package intentionally contains hidden directories (`.github`), so use `cp -a source/. .` rather than `cp source/* .`.

If using the GitHub web interface, upload the files preserving exactly the directory structure shown below, including `.github/workflows/profile.yml`. A single uploaded ZIP will not work. GitHub may require a credential with workflow-file write permission to push the workflow over HTTPS; prefer SSH or the GitHub CLI (`gh auth login`). Never put credentials in this repo.

## 2. Enable GitHub Pages

Open https://github.com/aadi-27/aadi-27/settings/pages

- In **Build and deployment → Source**, select **GitHub Actions** (not Deploy from a branch).
- Open **Settings → Actions → General** and confirm Actions is enabled. In **Workflow permissions**, allow Read and write permissions if the workflow cannot push generated files; the job already requests contents: write.
- If you use branch protection, ensure the automation can commit to the default branch, or change the workflow to commit via an approved pull-request process.

## 3. Run the first sync

Open https://github.com/aadi-27/aadi-27/actions, select **Refresh profile and publish terminal**, then **Run workflow** on the main branch.

Once both refresh and deploy jobs finish:

- Profile: https://github.com/aadi-27
- Interactive terminal: https://aadi-27.github.io/aadi-27/
- The workflow repeats once daily (04:17 UTC / 09:47 IST). GitHub may delay scheduled runs.

The terminal can also be opened locally: double-click `docs/index.html`. The supplied data snapshot deliberately says **Awaiting sync** until the generator fetches real GitHub data. No API keys are exposed in the browser.

If GitHub GraphQL or REST returns a token permission error, add an optional repository Actions secret called `PROFILE_TOKEN` (Settings → Secrets and variables → Actions). Use a token limited to public GitHub read access, with no access to private repositories and no write scope; the built-in Actions token is still used for commits. Do not create an unrestricted token. If the optional token is not necessary, leave it unset.

## Commands

| Command | What it does |
|---|---|
| help | Complete command list |
| whoami / neofetch | Bio and research focus |
| experience | Professional experience |
| skills | Toolkit |
| projects | Curated security projects |
| repos [filter] | All owned public repositories, search by name/description/language; use repos originals for non-fork projects |
| repo NAME | One repository's details |
| stats | Actual GitHub telemetry |
| languages | Source-byte language percentages |
| prs [open/merged/closed] | Recent external PRs, verified merged/open/closed status |
| activity | Contribution calendar summary |
| contact | GitHub and LinkedIn links |
| challenge | Small Base64 challenge |
| answer WORD | Submit flag |
| history / clear | Command history, clear screen |

Use Up/Down arrows for history, Tab for completion. The buttons run commands too. This is a simulated shell, **not** a remote terminal.

## What updates, and what doesn't?

- Daily: all owned public repositories are enumerated. The terminal's complete public repository list, selected recent README repos, language distribution, star/fork sums, contribution calendar, external PR counts, and the 20 most recently updated external PRs all regenerate from GitHub APIs. PR filters apply to those 20 displayed PRs; totals use the public search count.
- The public repository count and default terminal repository list include forks and the profile repo. Original project list, stars, forks and language percentages exclude forks and the profile repository, so this website does not skew your languages. Language data is based on repository language bytes, not skill level.
- Contribution totals are the rolling-year GitHub contribution calendar; if you share private contribution counts on your public profile, the calendar can include those aggregate counts. Private repo names/content are not fetched or published by this project.
- Static: professional bio, skills, curated project notes and animated header. Edit `profile.json` for terminal information; edit the manual sections of `README.md` for text. The generator only replaces the area between the PROFILE markers. If you change the name or handle, update the banner, workflow links, site HTML and profile settings as needed.
- Every generation is committed by the Actions bot; these commits are not presented as your own activity. Pages is deployed in the same workflow because bot-token pushes don't independently trigger branch-based Pages builds.
- The black-and-violet dashboard image is generated from the GitHub snapshot. The terminal, dashboard and README GIF use a fixed black-and-violet palette. GitHub itself controls the surrounding Markdown background.
- On API failure, the job fails before publishing changes; the last successful profile remains intact. GitHub may cache images; a fresh README visit may not immediately show a new asset.

## Local testing or regeneration

The generator uses only Python's standard library. For real data:

```bash
# Use a read-only token via environment (do not paste it into source code).
read -rs GITHUB_TOKEN
export GITHUB_TOKEN
python scripts/update_profile.py
unset GITHUB_TOKEN
```

To test offline: `python -m unittest discover -s tests -v` and `node tests/test_terminal.cjs` (optional Node.js test).
The animated banner is already included as a GIF; optionally regenerate with Pillow and DejaVu fonts using `python scripts/banner.py`.
Please do not run `--initialize` on a live profile, since that deliberately replaces current stats with an empty state.

## Troubleshooting

- **404 on terminal:** enable Pages with GitHub Actions, run workflow, and wait for the deploy job. Check the URL shown in Pages settings, especially if you have a custom domain.
- **403 / GraphQL error:** check Actions permissions, then the optional read-only secret above.
- **Git push rejected:** confirm the default branch is main, automation is permitted to write, and no concurrent manual push has changed the branch. Re-run the workflow after resolving.
- **Old image cached:** check the latest generated commit and open the profile again later.
- **Schedule not running:** GitHub may disable scheduled jobs after 60 days of inactivity on public repositories. Manually re-enable/run the workflow if required.
