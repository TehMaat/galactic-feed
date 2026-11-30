# Behind a reverse proxy

[Italiano](../it/reverse-proxy.md)

Galactic Feed doesn't handle HTTPS: the reverse proxy you already have does (Caddy, Traefik, Nginx, Nginx Proxy Manager, Pangolin…). You need HTTPS, because on iPhone and Android the PWA installs, the service worker works and notifications arrive only with HTTPS.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../img/diagrams/reverse-proxy.en-dark.svg">
  <img alt="The browser talks HTTPS with the reverse proxy, which forwards over HTTP to galactic-feed:8080 with the Host, X-Forwarded-Proto and X-Forwarded-For headers; if the proxy asks for a login, manifest, sw.js and icons stay open" src="../img/diagrams/reverse-proxy.en-light.svg">
</picture>

## The four things to set up

1. **Forwarding**: the proxy sends the requests to `http://<host>:8080`, or `http://galactic-feed:8080` if it is on the same Docker network. No WebSockets needed.
2. **Headers**: the proxy must pass `Host`, `X-Forwarded-Proto` and `X-Forwarded-For`. Almost all of them do it automatically. With `X-Forwarded-Proto: https` the sign-in cookie becomes `Secure`. `X-Forwarded-For` gives the real address of whoever connects, used by the limit on sign-in attempts.
3. **`FORWARDED_ALLOW_IPS`**: says which addresses to trust those headers from. The default `*` is fine if the container can be reached **only** from the proxy. In that case, in `docker-compose.yml`, publish the port as `"127.0.0.1:8080:8080"` or don't publish it and put proxy and app on the same Docker network. If port 8080 is open to others too, write the proxy's address, for example `FORWARDED_ALLOW_IPS=172.18.0.5`.
4. **`PUBLIC_URL`**: must be the full HTTPS address you use in the browser, for example `https://news.example.org`.

## Examples

**Caddy** (`Caddyfile`): HTTPS and headers automatically.

```caddyfile
news.example.org {
    reverse_proxy galactic-feed:8080
}
```

**Nginx**:

```nginx
server {
    listen 443 ssl;
    server_name news.example.org;
    # ssl_certificate and ssl_certificate_key as for the other sites

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

**Traefik** (labels in `docker-compose.yml`, with Traefik on the same Docker network and a certificate already configured):

```yaml
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.galactic-feed.rule=Host(`news.example.org`)"
      - "traefik.http.routers.galactic-feed.entrypoints=websecure"
      - "traefik.http.routers.galactic-feed.tls=true"
      - "traefik.http.services.galactic-feed.loadbalancer.server.port=8080"
```

**Nginx Proxy Manager** and similar: a «proxy host» to `galactic-feed` port `8080`, scheme `http`, with the SSL certificate on and «Force SSL».

## If the proxy asks for a login

Some proxies (Pangolin, Authelia or oauth2-proxy in front of the apps…) ask for their own login before reaching the app. Galactic Feed already has its own accounts, so that login isn't needed. If you want to keep it, leave these addresses open, otherwise the PWA doesn't install or doesn't update:

- `/manifest.webmanifest`: the browser downloads it without cookies;
- `/sw.js`: the service worker;
- `/icons/*`: the icons of the app and of the Home screen.

In proxies with per-path rules this is a «bypass» rule for each path. Remember also that on iPhone the installed app has cookies separate from Safari: the first time you'll have to do the proxy's login again inside the app.

To sign in with the same account as your login system, without another password, use [sign-in with OIDC](oidc-login.md) instead.
