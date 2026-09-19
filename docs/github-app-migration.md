# Migrating from GitHub OAuth App to a GitHub App

The MVP authenticates users and acts on their repositories with a standard
GitHub OAuth App (`app/services/github`). This is intentionally isolated
behind a `GitHubClient` interface so it can be swapped for a proper GitHub
App without touching callers.

## Why OAuth App first

- Faster to stand up for a single-user/dev flow.
- Same REST/GraphQL surface as a GitHub App for the calls Reachable needs
  (read contents, create branch, create commit, open PR).

## What changes for a GitHub App

- **Auth**: JWT signed with the App's private key (RS256) exchanged for a
  short-lived installation access token per `installation_id`, instead of a
  long-lived per-user OAuth token. Implement as `AppGitHubClient`
  implementing the same `GitHubClient` interface; select via config/factory.
- **Permissions to request**: Contents (read/write), Pull requests (write),
  Metadata (read).
- **Webhook events to subscribe**: `push`, `pull_request`,
  `installation`, `installation_repositories` — enables auto-scan-on-push
  instead of only manual/scheduled scans.
- **Data model**: `repositories.installation_id` already exists for this;
  `users.access_token_encrypted` becomes optional/legacy once the App path
  is live for a given repo.
- **Multi-tenant**: a GitHub App install is org/repo-scoped and not tied to
  a single user's OAuth grant, which is what makes team usage (the actual
  target audience) sane — this is the main reason to do the migration
  before charging teams, not just solo developers.

## Not part of the MVP

Webhook-triggered scans, org-wide installs, and billing are explicitly out
of scope until this migration happens (see project plan, "MVP milestones").
