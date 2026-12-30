# Inline README terminal (update to an existing aadi-27 profile)

This is an upgrade for the existing profile package. GitHub README files cannot run an interactive typed JavaScript shell. Instead, native expandable command disclosures show results **inside the same README**, without opening another page. The animated banner and telemetry image remain black and violet. Commands are clicked, not typed.

Extract the ZIP to a temporary folder and copy the directory contents (including .github) over the existing profile-repo clone, after pulling the latest commit. This update uses the existing banner, profile.json and docs/data.json; do not remove those. It changes the workflow to refresh telemetry without deploying GitHub Pages.

If Python is available, run `py -3 scripts/update_profile.py --from-snapshot` before you commit, to render the existing public data immediately. If Python is not installed, simply commit and push; the workflow uses Python in its runner and will populate the generated section on its first successful run.

Push to main and check the Actions tab for **Refresh inline profile**. No GitHub Pages configuration is required. If an earlier Pages site exists, this update no longer links to or deploys it; the old site may still exist but visitors do not need it.

To test: `python -m unittest discover -s tests -v`. This package contains only replacement files and one new SVG, not a new repository. Do not overwrite custom changes without reviewing them.
