# Deploying Reachable (free, permanent)

This gets you a real `https://your-name.duckdns.org` URL you can hand to
friends. It needs an actual Docker daemon on a real machine (not a
serverless platform) because the fix-and-validate sandbox spins up sibling
containers via the Docker socket -- most free PaaS tiers (Render, Railway,
Vercel, Fly.io) don't allow that.

## 1. Get a free server with Docker

**Oracle Cloud "Always Free" tier** is the best option: genuinely free
forever (not a 12-month trial), and gives you a real Ubuntu VM with root
access.

1. Sign up at [cloud.oracle.com](https://cloud.oracle.com) (a card is
   required for identity verification, but the Always Free shapes are
   never charged).
2. Create an instance:
   - Image: **Ubuntu 22.04** (or newer)
   - Shape: try the **Ampere A1** shape first (4 OCPU / 24GB RAM, part of
     Always Free) -- if it fails with a capacity error (common, Oracle
     free ARM capacity is popular), fall back to the **VM.Standard.E2.1.Micro**
     AMD shape (1 OCPU / 1GB RAM -- tighter but workable for a demo).
   - Add your SSH key during creation (or let Oracle generate one for
     you to download).
3. In the instance's **Virtual Cloud Network → Security List**, add
   ingress rules for TCP ports **80** and **443** from `0.0.0.0/0` (Oracle
   blocks these by default even though the OS firewall allows them).
4. Note the instance's public IP address.

If you'd rather use a different free VM (Google Cloud's `e2-micro` Always
Free, or a VPS you already have), any Ubuntu/Debian box with a public IP
and root SSH access works the same way from step 2 onward.

## 2. Get a free domain

[DuckDNS](https://www.duckdns.org) is free and takes two minutes:

1. Sign in (GitHub login works) and create a subdomain, e.g.
   `reachable-demo` -> `reachable-demo.duckdns.org`.
2. Point it at your server's public IP from step 1.
3. Oracle Always Free IPs don't change on reboot, so you generally don't
   need DuckDNS's dynamic-IP updater script -- just set the IP once. If
   your server's IP *can* change, install their updater
   (instructions on the DuckDNS site) so the domain stays current.

## 3. Set up the server

SSH into the box, then:

```bash
# Install Docker + the Compose plugin
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker

# Clone the repo
git clone https://github.com/<your-username>/Reachable.git
cd Reachable
```

## 4. Configure production secrets

```bash
cp .env.example .env
nano .env
```

Fill in real values for everything, and set these production-specific ones:

```bash
ENVIRONMENT=production
SESSION_COOKIE_SECURE=true
GITHUB_OAUTH_REDIRECT_URI=https://reachable-demo.duckdns.org/api/v1/auth/github/callback
FRONTEND_BASE_URL=https://reachable-demo.duckdns.org
CORS_ALLOW_ORIGINS=["https://reachable-demo.duckdns.org"]
DOMAIN=reachable-demo.duckdns.org
```

`FRONTEND_BASE_URL` matters: it's where the backend sends the browser
after GitHub login finishes. Leaving it pointed at `localhost` would send
your friends' browsers to *their own* localhost after they log in.

`TOKEN_ENCRYPTION_KEY`, `SESSION_SECRET_KEY`, and `GEMINI_API_KEY` are the
same real values you're already using locally (generate fresh ones for
production if you'd rather not reuse your dev secrets -- see the comments
in `.env.example` for the exact commands).

## 5. Update the GitHub OAuth App

At [github.com/settings/developers](https://github.com/settings/developers),
open your OAuth App and update:

- **Homepage URL**: `https://reachable-demo.duckdns.org`
- **Authorization callback URL**: `https://reachable-demo.duckdns.org/api/v1/auth/github/callback`

(If you want local dev to keep working too, GitHub OAuth Apps only allow
one callback URL each -- either register a second OAuth App for local dev,
or just switch this one back and forth. A future GitHub App migration,
see `docs/github-app-migration.md`, supports multiple callback URLs.)

## 6. Build the sandbox images and start everything

```bash
docker build -t reachable-sandbox-python:latest -f docker/sandbox/python.Dockerfile docker/sandbox
docker build -t reachable-sandbox-node:latest -f docker/sandbox/node.Dockerfile docker/sandbox

docker compose -f docker-compose.prod.yml up -d --build
```

Caddy (the `web` service) automatically requests and renews a Let's
Encrypt certificate for `DOMAIN` the first time it starts -- this needs
ports 80/443 reachable from the internet (step 1.3), and can take up to a
minute on first boot.

Visit `https://reachable-demo.duckdns.org` -- you should see the app over
real HTTPS.

## Updating after a code change

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

## Logs / troubleshooting

```bash
docker compose -f docker-compose.prod.yml logs -f api
docker compose -f docker-compose.prod.yml logs -f web   # Caddy / cert issues show up here
```
