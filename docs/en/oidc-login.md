# Sign-in with OIDC

[Italiano](../it/oidc-login.md)

If you already have a self-hosted login system, users can sign in with it, without another password. It works with Authentik, Authelia, Keycloak, Pocket ID and the other OpenID Connect providers. Everything is configured from the app, in **Administration → OIDC sign-in**, without restarting.

**It doesn't replace local accounts.** The administrator created at the first start and the invited users keep signing in with username and password; the provider only adds the «Sign in with …» button. A typical setup: a local administrator, for emergencies, and your everyday user from the provider, which you make an administrator from **Administration → Users and invitations → Make administrator**.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/oidc.en-dark.svg">
  <img alt="The user taps Sign in with, Galactic Feed prepares state, nonce and PKCE and sends them to the provider; after the login the provider comes back with a code, which Galactic Feed exchanges for a signed ID token, checks and uses to open the session" src="../img/diagrams/oidc.en-light.svg">
</picture>

Sign-in uses the *authorization code* flow with PKCE, `state` and `nonce`; the ID token is checked with the provider's keys (signature, issuer, audience, expiry, nonce). The client secret is stored encrypted and the app never shows it.

## Setup

1. In the provider create a **confidential** application (client) with the *authorization code* flow. As the return address (redirect URI) register the one shown in the panel: `https://<your address>/api/auth/oidc/callback`.
2. In the panel write the **issuer** (the app reads `/.well-known/openid-configuration` by itself), the **client ID**, the **client secret** and the button text, for example «Sign in with Authentik». Then press **Test the configuration**.
3. Choose how to handle users: create them at the first sign-in, or link the existing ones by verified email or username. Without automatic creation an invitation is still needed; then everyone links their account from **Settings → Linked accounts**.
4. Optional: a provider group for administrators (`groups` claim, value for example `galactic-admin`). The group grants the permissions and only removes the ones it granted: whoever you make an administrator by hand stays one.

Automatic linking (same verified email or same username) never touches an administrator: if your provider user has the same name as the local administrator, a separate account is created. To use the provider with the local account too, link it by hand from **Settings → Linked accounts**.

## Where to find the issuer

| Provider | Issuer |
|---|---|
| Authentik | `https://auth.example.org/application/o/<application slug>/` |
| Authelia | `https://auth.example.org` |
| Keycloak | `https://auth.example.org/realms/<realm>` |
| Pocket ID | `https://id.example.org` |

## From the Android app

The [Android app](android-app.md#signing-in-with-the-provider) opens sign-in in the phone's browser and then returns to the app. Nothing more needs registering in the provider: the redirect address stays the same. Turn it off with **Sign in from the phone's browser**.

## Provider only

In «Avanzate» (Advanced) password sign-in can be turned off, but only after linking at least one administrator to the provider.

## Emergency access

If password sign-in is off and the provider doesn't answer:

```bash
docker compose exec galactic-feed python -m app.emergency
```

This command turns password sign-in back on; with `--reset <username>` it also prints a link to choose a new one. Alternatively, the `EMERGENCY_PASSWORD_LOGIN=true` variable keeps password sign-in on as long as it is set (see [Configuration](configuration.md#environment-variables)).
