# How it's made

[Italiano](../it/how-its-made.md)

[![Full Vibe Coded](https://img.shields.io/badge/Full-Vibe%20Coded-8a2be2)](#full-vibe-coded)

## Full Vibe Coded

Galactic Feed is **Full Vibe Coded**: code, tests, workflows, documentation, diagrams and screenshots are written by AI (Claude Code). A person decides what to do, tries the app, reads the pull requests and approves them. Not a single line is written by hand.

This doesn't mean «without rules». Quite the opposite: precisely because the code is written by AI, the rules are written down and checked by machines.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/release.en-dark.svg">
  <img alt="From the issue to the branch and the pull request written with AI; tests, version and docs must be green; after the merge come the Docker images, the tag and the release, new screenshots and the deletion of the branch" src="../img/diagrams/release.en-light.svg">
</picture>

## What makes it reliable

- **Every change starts from an issue** and arrives as a pull request: you can always see what changes and why. When the person proposes something, Claude opens the issue with an analysis; the work starts only after the okay, and the pull request closes the issue.
- **Automated tests** on every pull request: pytest for the server (with fake feeds and sites, without calls to the Internet), vitest for the PWA logic, Playwright in the browser with the real server, a test of the Docker container and, when the Android app changes, the build of the APK.
- **Every pull request that changes the app is a new version**, with its notes in the [CHANGELOG](../../CHANGELOG.md): the «versione» job fails if they are missing. Images, tags and releases are published only by the workflow, never by hand.
- **The documentation changes with the app**, in the same pull request, in English and Italian, and the «documenti» job checks that it doesn't fall behind (see [Development](development.md#always-up-to-date-documentation)).
- **The rules for the AI** are in [`CLAUDE.md`](../../CLAUDE.md), in the repository: anyone can read them. The ones shared by all the projects come from the [shared standard](https://github.com/TehMaat/unified-docs) and update themselves, with a pull request.
- **Dependencies** are updated by Dependabot, with a pull request a month that goes through the same tests.
- **Made-up data** in the examples, screenshots and tests: no real names, addresses or keys.

## Disclaimer

It is a personal project, meant for a family or a group of friends. It works, it is tested and it is updated often, but nobody guarantees support or timing. Use it knowing how it's made, keep a [copy of the data](upgrade-and-backup.md#copying-the-data) and, if you find a problem, open an issue.
