# E17 · Hosting public websites from one box

**Section E — fleet operations.** Back to the [catalog](../20-example-projects.md).

**What this shows:** serving **public websites** — each on its own domain, each a designed static
base plus a CMS for posts — from a single always-on machine at home, **without opening a single
inbound port**. The emphasis is on the parts that actually decide whether this works: the **DNS
migration** (where you break your own email), the **order of operations** when going public, and the
several ways this fails **silently**.

> Generic pattern, no personal config. `<placeholders>` are yours to fill.

**Status: built and verified.** Every step below was executed end to end, including the parts that went wrong — except
the private-name check in § 4 and the visitor-limit test in § 5, which as printed here have run only in tests; the
form section in § 7, whose status line says what has not been seen; and the steps to add a site in § 7, which say what
was never tried. The traps are marked ⚠ and are the reason this document is longer than the plan was.

---

## The scenario

You already run an always-on node with a container runtime and a private mesh. You want a site
public on a real domain, another later, and a third after that — without the per-site cost growing.

---

## Why not the mesh ingress you already have

If you publish services over a private mesh, that ingress **almost certainly cannot serve a custom
domain**: it serves only its own hostnames, and often gives each node exactly one clean public
address that something already uses.

| Option | Verdict |
|---|---|
| **Outbound tunnel** (Cloudflare Tunnel and similar) | **Recommended.** A daemon dials *out*; nothing is forwarded at the router. |
| **Port-forward 80/443** | Works, but puts your home connection directly in front of the internet. |
| **Mesh ingress** | Ruled out — wrong domain, usually already occupied. |

---

## The shape

```
Internet
  │  (TLS terminated at the tunnel provider's edge)
  ▼
DNS + Tunnel  ──▶  tunnel daemon (container, outbound-only)
                        │  routes by hostname
                        ▼
                   reverse proxy   (one ingress)
           ┌────────────┼────────────┐
           ▼            ▼            ▼
      site-a static  site-a CMS  site-b static  …
                        │
                        ▼
                    database   (one schema per CMS instance)
```

⚠ **The reverse proxy may bind no host port at all.** If it is reachable only inside the container
network, then **the tunnel daemon must run as a container on that same network** — a copy installed
on the host has nothing to connect to. Check before assuming:

```sh
docker inspect <proxy> --format '{{json .NetworkSettings.Ports}}'   # all null?
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:80/        # 000?
```

The host binary is still worth installing — for `tunnel login` and DNS commands — just not for
running the tunnel.

⚠ **Know how your proxy routes.** A proxy configured by **port** rather than hostname has no `Host`
matching, so the tunnel must target the right port — and the wrong port may return **200 while
serving a different site**. That failure mode is a plausible-looking wrong answer, not an error.
Derive the mapping from whatever config actually binds each site, not from comments.

---

## 1. Prove the tunnel before touching DNS

Most tunnel providers offer a **throwaway hostname** requiring no account, no token, and **no DNS
change**. Use it. It proves tunnel → proxy → site end to end while your domain stays untouched.

```sh
docker run --rm --network <net> <tunnel-image> tunnel --url http://<proxy>:<port>
```

Verify, then **prove the rollback**, which matters as much as proving the exposure:

```sh
curl -s -o /tmp/pub -w '%{http_code} tls=%{ssl_verify_result}\n' https://<throwaway>/
diff /tmp/pub <(curl -s https://<mesh-hostname>/)     # want byte-identical
docker stop <tunnel>
curl -s -o /dev/null -w '%{http_code}\n' https://<throwaway>/   # want an error, not 200
```

A rollback that depends on no DNS propagation and no third party is the property that makes
everything after this safe to attempt.

**Then make the tunnel permanent** as a container with persistent credentials — and **gate it behind
an opt-in profile** so public exposure can never be a side effect of a routine restart:

```yaml
  tunnel:
    profiles: ["public"]     # needs: docker compose --profile public up -d
    command: tunnel --config /etc/tunnel/config.yml run
    volumes:
      - ${HOME}/.<tunnel>:/creds/:ro          # NOT nested inside the config mount
      - ./tunnel/config.yml:/etc/tunnel/config.yml:ro
```

⚠ Mount credentials at their **own** path. Mounting a config file *inside* an already-read-only
directory mount fails at container init (`make mountpoint: read-only file system`).

⚠ Prefer **local config over a dashboard-managed tunnel**. Routing in a file is reviewable and
diffable; routing as web-UI clicks is not version-controlled. Declare hostnames **before** they
resolve, so cutover is a DNS change only — no config edit at the moment mistakes are most expensive.
End with a catch-all returning **404**, so an unrouted hostname fails cleanly rather than silently
serving whichever site happens to be first.

Verify it **registered**, not merely that the container is up:

```sh
docker logs <tunnel> | grep -c 'Registered tunnel connection'   # expect several
```

---

## 2. DNS — the step that breaks your email

**This is the highest-risk part of the project, and it has nothing to do with web hosting.**

```sh
dig +short NS  <domain>      # who serves DNS today
dig +short MX  <domain>      # ← your email. This is what you can break.
dig +short TXT <domain>      # SPF, DKIM, domain verification
dig +short TXT _dmarc.<domain>
dig +short A   <domain>
for h in www mail calendar docs drive sites store; do echo "$h: $(dig +short CNAME $h.<domain>)"; done
```

| Record | Action |
|---|---|
| `MX` — every entry, with priorities | **Recreate identically. Never change.** |
| `TXT` — SPF, DKIM, DMARC, verification | **Recreate identically. Never change.** |
| `A` / `CNAME` — apex and `www` | **These, and only these, get repointed** |
| Anything else | Recreate identically unless explicitly decided |

⚠ **Count your mail-carrying domains before you start — you probably have more than you think.**
Defensive registrations (`.net`, `.org`, country TLDs) are often configured as **mail aliases** of
the main domain: full MX sets and their own verification records. Their web records point at
registrar parking, so in a domain list they look like throwaways. The mail configuration is
invisible unless you query MX directly.

⚠ **An idle mail domain that breaks produces no signal.** Nothing bounces, no monitor fires, nobody
complains — because nobody is sending. It is discovered by the first person who finally uses the
address, long after the cause. Idle aliases need no urgent protection, but *"we would have noticed"*
is not available as a safety argument.

**For alias domains that only need to redirect to the main site: use registrar URL forwarding and
leave their nameservers alone.** Zero mail risk, against N× the recreation risk for a convenience
feature. The one real weakness is HTTPS — a browser asked for `https://<alias>` wants a valid
certificate for *that* name before any redirect can happen, and registrar forwarding often cannot
supply one. `http://` works. If an alias ever carries real traffic, migrate that one deliberately.

**A domain that never uses mail should say so.** Anyone can write a mail that claims to come from it. Three records
ask receiving servers to refuse those, and say that the domain takes no mail either. A server that doesn't check them
won't refuse anything:

| Name | Type | Value |
|---|---|---|
| `<domain>` | `MX` | `0 .` |
| `<domain>` | `TXT` | `v=spf1 -all` |
| `_dmarc.<domain>` | `TXT` | `v=DMARC1; p=reject` |

- **Only where it is true.** Check first that no form, newsletter or service sends mail from that name.
- **The three together, as a step of their own,** after the site is public, never with a nameserver move or any other
  DNS change.
- **Leave the domain's other `TXT` records alone.** The same name often has one that proves to a search engine who owns
  the site. Add the SPF record beside it.
- **Then watch each record.** Nothing you use would complain if one disappeared. Have your monitoring ask a public
  resolver for each: rarely, and with a few misses allowed, because a lookup can fail by itself. Look for the SPF text
  *among* the answers, since their order changes. Prove the alert by pointing the check for a minute at a domain that
  does take mail: a changed expected value would only prove that the check can fail, not that it notices this.

### The gate: diff, don't trust the import

Providers scan and import existing records automatically. **"Usually correct" is not good enough for
your email.** The scan can only find what is publicly resolvable, so it silently misses anything it
cannot guess.

**Enumerate independently and diff the two.** Query subdomains explicitly — `_dmarc` is a *subdomain*
TXT, and a bare `dig TXT <domain>` misses it, manufacturing a false discrepancy against the scan.

⚠ **Providers default imported web records to "proxied".** That breaks anything whose target requires
a direct connection — hosted-productivity CNAMEs (`mail`, `calendar`, `docs`), SaaS storefronts that
provision their own certificates. Set every one of them to **DNS-only** before activating. Mail
records default correctly, so the exposure is to the *web* names.

The goal is that after the nameserver move the new provider behaves **identically** to the old one.
Change one thing — who answers DNS — not simultaneously how traffic is served.

### The switch

Test mail **before**: send to the domain from outside and confirm receipt; send from it. If receive
is already broken, fix that first rather than migrating a broken thing and guessing afterwards.

⚠ **Do not delete the old provider's records.** Switching nameservers makes them dormant, not gone.
That dormant zone *is* your rollback; deleting it turns a five-minute revert into a reconstruction.

Verify **against public resolvers, never your local stub**:

```sh
for R in 1.1.1.1 8.8.8.8; do
  dig +short NS <domain> @$R; dig +short MX <domain> @$R | wc -l
  dig +short TXT <domain> @$R; dig +short TXT _dmarc.<domain> @$R
done
```

⚠ A stale local resolver can make a clean cutover **look broken** — reporting nameservers that were
never delegated. The machine doing the checking is a variable in its own answer.

⚠ A provider's *"this may take a few hours"* banner is a **formality, not a status**. It polls the
registry before marking a zone active regardless of what has already propagated. `dig` is the answer.

**Then re-test mail.** DNS resolving correctly is *not* the same as mail arriving. **Then stop for the
day** — no proxy toggles, no repointing. If mail misbehaves you want one variable.

---

## 3. Point the hostnames at the tunnel

⚠ Tunnel CLIs **refuse to create a DNS route when a record already exists** — correctly, since that
record is your live site. **Edit the records in place** rather than delete-and-recreate, which leaves
a resolution gap:

| Record | To | Proxy |
|---|---|---|
| apex (change type `A` → `CNAME`) | the tunnel's hostname | **Proxied** |
| `www` | same | **Proxied** |

Tunnel hostnames **must** be proxied — that is how a tunnel routes. Record the old values first.

**Add a `www` → apex redirect at the proxy.** Both hostnames reach the same backend, so without it
identical content is served at two addresses — splitting analytics and creating duplicate-content
ambiguity. Match the `Host` header the tunnel passes through, and place the redirect **first**: a
redirect that runs after a handler has served content never happens.

---

## 4. The failures that are invisible from inside

These cost the most time, because nothing errors.

### ⚠ Client-side integrations built on the mesh break the moment you go public

A site developed behind a mesh may reference **mesh hostnames** in its HTML — analytics, search, fonts.
Those resolve **only on the mesh**. Every check run *from* the mesh passes; every public visitor's
request fails silently. Analytics recording **zero** is the usual symptom, and dashboards look
healthy throughout because they are reporting on the absence of data, not an error.

**Fix: proxy those endpoints same-origin** through the site's own proxy block and reference relative
paths. Same-origin is better regardless — it survives ad-blockers and third-party-cookie
restrictions that kill cross-origin trackers.

⚠ **Proxy only the data endpoints, never the admin UI.** Verify the admin path is *not* reachable
publicly after you add the rule.

### ⚠ A CDN caches failures, including 404s

After fixing a route, static assets can keep returning the old **404 for hours** — the origin is
correct and the CDN is serving a cached failure (`cf-cache-status: HIT`, a multi-hour `max-age`). A
cache-busting query string returns 200 immediately, which is the tell.

**A fix is not complete until the cache is purged**, and this is invisible from the origin. Any deploy
that changes a static file without changing its name needs a purge.

⚠ **A long caching rule can make it a year.** Files whose names change with their content can safely say
"keep for a year". Say it only for a folder where every file has a hash in its name: a browser keeps anything
else there for a year too. And a rule that matches only the path says it on the 404 for a missing file: in the
source fleet the CDN stored that 404 and answered later requests with it. That can hide a file that was
asked for just before it was published, or one that an older build brings back.

Make the rule ask that the file exists. In Caddy, all the conditions inside one named matcher must hold, and a bare
[`file`](https://caddyserver.com/docs/caddyfile/matchers#file) means "the requested file exists", looking
under `root` (the directive at the same level as these lines, not one inside a `file_server` or `handle`
block of its own):

```
@hashed {
  path_regexp hashed ^/assets/.+\.(js|css|woff2?)$
  file
}
header @hashed Cache-Control "public, max-age=31536000, immutable"
```

Then test a made-up name as well as a real one. Use a new made-up name each time: before the fix, the test
itself stores a year-long 404 under the name it asks for.

```sh
curl -sI "https://<domain>/assets/no-such-file-$(date +%s).js" | grep -iE '^(HTTP|cache-control|cf-cache-status)'
```

The real file must say a year, and the 404 must not. With no caching header from your server, Cloudflare
[keeps a 404 for three minutes](https://developers.cloudflare.com/cache/how-to/configure-cache-status-code/)
and may tell browsers a few hours. A 404 stored before the fix can stay at the CDN for up to a year unless
you purge it. A purge does not reach the copies in visitors' browsers: if a real file was caught this way,
publish it under a new name.

### ⚠ The CDN can change your pages after they leave your server

A proxying CDN can add to your HTML on the way through: a bot-detection script, an analytics beacon.
The detection script sets a cookie when it runs, before your consent banner is answered; the one seen
was set to last a year. In the source fleet a bot protection nobody had planned was found switched on
while a site was going public, and its home page carried a script that the CDN documents as part of
that protection. Switching the protection off did not remove the script: it was still there about an
hour later. The origin was correct throughout, and the checks of the public address passed too, because
none of them looked for something added.

- **After going public, compare the public page with your own copy:**

  ```sh
  curl -fsSL https://<domain>/ -o public.html &&
  curl -fsSL https://<mesh-hostname>/ -o private.html &&
  cmp public.html private.html && echo same
  ```

  A page that differs on every request can't be compared this way: look in the public copy for scripts
  you did not write.
- **Open it in a real browser with a fresh profile** and list the cookies set before you answer the
  consent banner. `curl` runs no scripts, so it never sees a cookie that a script sets.
- **Mark the pages `Cache-Control: no-transform`** if you want them delivered as sent. Cloudflare
  [documents this](https://developers.cloudflare.com/cloudflare-challenges/challenge-types/javascript-detections/)
  as what stops its script, and in the source fleet it did, at once. It also stops Cloudflare adding its
  own analytics beacon, and compressing the page, so your proxy has to compress instead. If your CDN
  caches pages, purge them after the change. If a firewall rule of yours uses the detection's result, don't
  do this: Cloudflare then reports that result as missing.
- ⚠ **Then check that the page is still compressed.** Caddy, for one, does not compress a response
  already marked `no-transform`. The `>` below sets the header last, after compression has been decided;
  in a test without it, the page went out at more than twice the size. The matcher keeps the mark on
  pages, so your other files keep their own caching. Put all three lines in the same block, in this order:

  ```
  @pages path_regexp pages (^|/)[^./]*/?$|\.html$
  header @pages >Cache-Control "no-cache, no-transform"
  encode @pages zstd gzip
  ```

  Keep the `encode` you already have for other files. Leave out the paths of any app that sends its own
  `private` or `no-store`, such as an admin panel or an API, because this replaces its header. Your error
  page needs the same two directives inside its `handle_errors`, without the matcher.

### ⚠ Exposing an app exposes everything under its path

Proxying `/<app>*` to a CMS publishes **its admin panel too**. Check explicitly:

```sh
curl -s -o /dev/null -w '%{http_code}\n' https://<domain>/<app>/admin-path/
```

⚠ **The obvious fix is often wrong.** Many CMSes offer a separate "admin URL" setting — but pointing
it at a private hostname can move the app's **entire** admin-prefixed namespace there, *including
public read APIs* that site search depends on. Search then 404s for every visitor while the panel
looks correctly secured.

**Let the app believe everything is public and enforce the split at the proxy** — deny the admin UI
and admin API on the public hostnames, and **carve out** the public read API. The proxy is the only
component that knows which hostname a request arrived on.

⚠ **Scope the deny by host, not just path,** if one backend serves both public and mesh traffic —
otherwise you lock yourself out of the panel everywhere.

⚠ **Then check that you can still sign in from the private hostname.** If the app checks where a sign-in comes from
against its configured (public) URL, it refuses one from the private hostname. The public hostname now blocks the
panel, so no address can sign in, and that is easy to miss until the panel is next needed. **The fix:** on the private
hostname, and only on the panel's paths, have the proxy replace the private address with the public one in the
`Origin` and `Referer` headers. Then clear the app's cookie in your browser: a session that began under the old
address goes on being refused. If the app sends a sign-in code by email and can't send mail, that has to be switched
off too. *Proven by a real sign-in.*

⚠ **Replace the header only when it holds exactly your private address,** with the dots escaped in the pattern, and
pass every other value on unchanged, so that the app still refuses it. Never set the header on every request. This
check may be all that stops another web page from using a panel you are signed in to, and a proxy that always presents
the right origin switches it off.

**The same goes for a tool the site embeds.** The same-origin proxy for analytics above ("proxy only
the data endpoints") is easy to write too wide. Proxying the tool's whole path publishes its whole API,
login included. Proxy only its script and its collection endpoint, then check that the login and API
paths return `404` publicly and that the collection endpoint still answers a browser's preflight.

### ⚠ The CMS bakes its own base URL into every page

A CMS generates absolute links — canonical, `og:url`, RSS, images, embedded APIs — from **one
configured URL**. If it still names the mesh hostname after going public, every one of those links
is unreachable for visitors. **Invisible from inside the mesh**, where the hostname resolves fine.

### ⚠ Your private network's name can be in your public pages

Nothing breaks, so nothing tells you. One easy way in is any settings file that names a site's private
address and is built into its pages. The name tells a reader how you reach your machines, and two sites that
carry the same one can be seen to share an owner.

- **List only the public names** in such a file, and have the page treat any other host as private: no
  analytics, for example.
- **Refuse it at publish.** Search the built output, not the source. `<mesh-domain>` is the part that all
  your machines' private addresses end in, not one machine's full name:

  ```sh
  #!/bin/sh
  # name-check.sh <built-folder>
  rc=0
  grep -rliF '<mesh-domain>' "${1:?built folder missing}/" || rc=$?
  test "$rc" -eq 1
  ```

  It prints each file that names the network, and fails. It also fails when the folder is missing or `grep`
  can't read something, because only `grep`'s answer `1` means "searched, not found". Try it once on a folder
  that holds the name: it must refuse. Keep it on the platform side and register it as the site's production
  check ([§ 7](#when-each-site-has-its-own-session)), which passes it the built folder. A site that already
  has a check needs one small script that runs both, giving each the folder: only the end of the registered
  command gets it.
- **Search the CMS's pages too.** They are not in the built folder: fetch the home page, a post and the feed
  from the public address, and search those.
- **Keep secrets out of machine names anyway.** A machine with a public HTTPS certificate has its full name
  in the public certificate logs, as [Tailscale's own guide](https://tailscale.com/kb/1153/enabling-https)
  warns. The check does not hide the network; it keeps your sites from pointing at it.

### ⚠ A form that breaks in the browser sends your servers nothing

A contact form was completely broken in production for fifteen days. A script error fired on
submit, *before* any request was made: a disabled button, no message, no network call. The server
logs and every server-side check saw nothing, because nothing arrived.

- **You can't alert on "no messages".** Zero deliveries means either total success or total
  failure, and that ambiguity is exactly what let fifteen days pass.
- **Submit the real form from a real browser, on a schedule.** A headless browser drives the real
  page, two ways:
  - **Staging, end to end:** a copy set to discard. The submission goes all the way, and the check
    confirms the instance logged that exact one. Safe, but staging is deployed separately, so it can
    miss breakage that exists only in production.
  - **Production, up to the network edge only:** the page's own script builds and sends its request,
    the browser stops it, and the check asserts it was correct — and proves on every run that nothing
    reached production. A real submission there is a real email.
  - **Don't add a "discard if marked" mode to production** for the check's sake: anyone who learns
    the marker can get a real message silently dropped.
  - **The bot challenge** blocks a headless browser by design; don't fight it. Swap in the provider's
    documented always-pass test key **only inside the check's own browser**, and assert that the real
    page still carries the real key.
  - **In production, let the check's browser only read.** Refuse every request to the public site
    that is not a plain read, its analytics included, and every other address not on a short list of
    what the page needs. A tracker on another address is then refused without anyone remembering it;
    one added on the site's own address, under a new name, would still count the check's visits, so
    write that gap down. Stopping just the address the form is known to send to is not enough: a form
    moved to a new address would reach the real server, with only the other safety nets left to stop
    it, a filled-in trap field and the test key that the real server refuses. Test it with a page whose
    form sends to a new address: the browser must stop that too.

  *Built and running hourly in the fleet this came from, both ways, for every form on its sites. At
  switch-on, the installed check was run on a broken copy of a page, its alert mail arrived, and so did
  the all-clear; the real page was never touched. Over its first three days every hourly run happened,
  with no false alarm, none of its visits counted in the sites' analytics, and nothing reached a public
  form.*
- **Try a failed form once more before it counts**
  ([17 · Monitoring](../17-monitoring.md#a-probe-that-could-not-answer-has-not-told-you-anything)). Here the
  second try comes two minutes later. One hourly run overlapped a publish of the site: its first try failed,
  its second passed, and no alarm was sent. Keep the first failure in the run's result even so; here nothing
  counts them over time yet. **One failure should not wait for a second try:** a test message that reached
  production. Alert on that at once, because a clean second try would hide it. The check here did hide one, a
  leak planted on made-up sites, until it was changed. It still tries again when the only sign is one that a
  stranger's bot leaves too, a filled-in trap field in the real form's log.
- **Set the time limits of the check's own test suite for its busiest run.** The check has its own test
  suite, which proves it would catch a broken form. The suite ran many browsers at once and gave each
  step a few seconds. On its first night in a scheduled job, running alone, an ordinary step took longer
  than its limit and failed; it had failed the same way once before, while many suites ran side by side.
  The check itself, with a much longer limit, was not affected. A step limit is a guess about how busy
  the machine is: leave room for the busiest run you expect, the suite's own load included. That failure
  was not reproduced on demand, so its cause is taken from its error message, a time-out, and the longer
  limit has not yet been shown to fix it.
- **To test that forms take turns, check the order of events, not their times.** Forms that share one
  form server are tried one at a time, so that each finds its own line in that server's log, not a
  neighbour's. The test suite checked this by comparing when each form's run ended. With a longer step
  limit, its planted fault (both forms at once) went uncaught in one of two runs. Check instead that
  every page of one form is requested before any page of the next; after that change, the planted fault
  was caught in every run measured. And run any test that compares times once with every step slowed
  down, to see whether its answer changes ([17 · Monitoring](../17-monitoring.md), "Prove each test").
- **A clean lint run doesn't prove the page works.** The linter in use missed the undefined name.
  That was shown by planting one, and it still reported nothing
  ([17 · Monitoring](../17-monitoring.md), "Prove each test").

### ⚠ A form's mail can be accepted and never seen

A form mailed the same account it signed in with, at a `+tag` address. The mail server accepted the message
and the form logged `sent`, but with Gmail, in the one test made, it appeared only under *Sent*, never in the
inbox. Every check that stops at "accepted" passes.

- **Send from one account and deliver to another.** A `+tag` address of the sending account is still that
  account.
- **Have a person look in the inbox once,** and press *Reply*: it must go to the visitor, not back to you. Put
  the visitor's address in `Reply-To`, never in `From`: mail that claims to come from their domain can fail
  its sender checks.
- **Watch for failed sends.** The program had always written a line when a send failed, and for months nothing
  read that log. Alert on that line.

---

## 5. Monitoring must follow the traffic

⚠ **Checks against your mesh hostname do not cover the public path.** They stay green with the CDN,
the tunnel, and public DNS all completely broken.

Add **public-hostname** checks, including a certificate-expiry condition. Write them early if you
like — but be honest that a check written and left disabled is **not coverage**: a dormant check is
indistinguishable on a board from a passing one, and worse than none because the board looks
complete. Record the exact enable trigger next to it.

**Prove the alert by inducing a failure.** Stop the tunnel, confirm the alert arrives, restart, and
confirm the **resolve** notification too — a monitor that alarms but never stands down trains you to
distrust it.

⚠ **An induced failure is indistinguishable from a real one by design.** Tell whoever watches the
alerts *before* you stop the service.

⚠ **Container "started" is not application "serving".** A CMS restart reports done in seconds while
migrations and template compilation run for minutes. Measure from outside.

### Abuse on a public form: measure before you fix

Spam through a contact form invites the obvious fix: an invisible captcha, another hidden field.
One count settled it instead. The honeypot field had caught **0 of 6,219 submissions** in two days.
The bots never loaded the page; they posted straight to the endpoint, so no change to the page
could have reached them. Measure first, from your own logs:

- **How many submissions arrive, and how many trip each defence you already have.**
- **Whether a silent defence works at all.** A honeypot that discards quietly answers "success"
  whether it caught something or not, so test it from the logs, not from its responses.
- **Whether the load comes from a few addresses or many,** before tightening per-address limits. Here
  none had hit the existing limit, which was first read as "many addresses". It did not show that: the
  limit trusted an address the sender could write, and the log kept none.
- **Whether the limit counts an address the visitor can't choose.** A proxy that adds to
  `X-Forwarded-For` keeps whatever the visitor wrote in front, so a limit on the first entry is dodged by
  sending a new made-up address each time. Use the header your own proxy sets, such as Cloudflare's
  `CF-Connecting-IP` ([its docs](https://developers.cloudflare.com/fundamentals/reference/http-headers/)),
  and only when strangers can reach the program no other way, as with a tunnel. Refuse a request without that
  header, or believe another header only at an entrance strangers can't reach, such as your private hostname.
- **Whether it stops one visitor, and not all of them.** On a staging copy behind the same CDN and tunnel,
  send more requests than the limit allows, each with a different made-up `X-Forwarded-For`, and expect to be
  stopped. Then send one from another connection, such as a phone off your Wi-Fi: if it is stopped too, the
  limit counts every visitor as one.

---

## 6. Back up, and prove the restore

The CMS database is the only copy of your posts. Schedule a backup, and then **restore it**:

1. Fetch the archive **from the remote target**, not a local copy — a test that reads a file the
   origin still has proves nothing about the offsite one.
2. Verify the archive before trusting it (`gzip -t`, table count vs production).
3. Restore into a **scratch database**, never over production.
4. Compare counts **and content** — a restore can produce the right number of empty rows.
5. Drop the scratch copy; confirm production still serves.

⚠ A verification step that cannot distinguish *"bad file"* from *"no file"* reports alarming failures
for boring causes. Check existence before integrity.

---

## 7. Adding site N must be trivial

Per site: one static build, one CMS instance, one database schema, one proxy block, one tunnel
ingress rule, one DNS record. Script it so the cost does not grow — and have the script **print the
next command including any profile flag**. Omitting an opt-in profile flag leaves the public tunnel
**down while the stack looks fully up**, and a hand-off that tells the next person to do that is a
documentation bug with an operational blast radius.

**The steps, as they were done for one new site.** *You* is the owner, *AI* the session that runs the platform.

| # | Step | Who | Check | Undo |
|---|---|---|---|---|
| 1 | Make the site's repo | you | it can be cloned | *not recorded* |
| 2 | A script writes the site's entries into the platform's config | AI, and you approve the diff | the diff touches only the new site | revert the commit ⚠ *never tried* |
| 3 | The same script makes the live half: folders, private addresses for *staging* and *live* | AI | both addresses answer, on the private network only | remove them ⚠ *never tried* |
| 4 | Add the site and its staging copy to the tools that count visits | AI, and you where a tool has only a web page | both are listed | *not recorded* |
| 5 | The site's own session builds it and publishes, **privately**: staging first, then the *live* address, which nobody outside can reach yet | site's session | the pages, a wrong address gives `404`, a visit is counted | *not recorded* |
| 6 | Add the site to monitoring, and break it on purpose once | AI | **you** read the alert, and it says what to do | *not recorded* |
| 7 | Create the DNS zone. This domain had no mail and only a parking page, so its old records were left out on purpose. **A domain with mail needs every record carried over, mail first (§2)** | you | ask the new provider's nameservers directly and compare (§2) | delete the new zone; nothing uses it yet |
| 8 | Approve each public hostname, by name | you | — | — |
| 9 | Add the public checks. They are **red** until step 10 | AI | red now, green after | *not recorded* |
| 10 | Switch the nameservers | you | the registry first, then public resolvers | take the site out of the tunnel, which works at once ([rule 17](../03-governance-rules.md)); then switch back, which takes minutes to hours. *Switching back was done once, on another site* |
| 11 | Visit the site from outside, on a phone for instance, and look for that visit in each tool that counts them | you visit, AI looks; a tool that only you can sign in to, you look | the visit is there. *In two tools the same evening, in the third eight days later* | — |

- **Publish privately before you monitor.** The plan had it the other way round. But a check of the site's real
  content would have been red with no pages there, or would have passed on a placeholder. Nothing was public until the
  alert had been proven.
- **How long it took:** about three hours from step 2 to the first private publish, and less than half an hour from
  the last DNS check to green public checks. Repairs to the tools took days on top of that.

- **This order is for a domain without mail.** Here the site went public at the moment the nameservers were switched.
  If the domain has mail, change one thing and stop for the day (§2 and §3).

*Done once with these steps, for a site without a blog or mail. Not yet done with them: a second site, a site with a
blog, a domain that already has mail, and taking a site away.*

### Test the script with names no real site will have

The script in steps 2 and 3 has tests that add two made-up sites. They had been given the names and ports that the next two
real sites were going to get. It read well, and it worked, until the first of those sites was really added: about one check
in seven failed. Nothing was wrong with the script. It refused a name that was taken, as it should. The tests could pass only
as long as no new site existed.

- **Give test sites names no real one will ever have,** on a domain ending in `.example`, which is reserved for this.
- **Let the test look for free ports** in the settings it runs on, instead of naming two.
- **Run the tests on both sets of settings:** the ones in the repo, and the ones the server is using now. They differ
  between the moment you add a site and the moment it is live.

### Adding a form must not touch the others

Sites tend to grow forms: a contact form, then a quote request, then an inquiry with its own questions.
Added as special cases, each new form adds a branch to every shared step: the field checks, the subject, the
mail, the reply the visitor sees, and anything one site adds of its own. Here one form program serves every
site, with a running copy for each site and stage. Make each form one description instead:

- **One description per form:** its fields in the order they are checked, each field's rule and the words a
  visitor sees when it fails, the mail's subject and lines, and its words for a mail that could not be sent.
  A few kinds of field go a long way: single-line text, multi-line text, email address, phone number and
  choice have covered every form so far, each with its own check. The bot challenge, the honeypot field, the
  limits, the sending and the log are written once and shared by every form.
- **A page names its form in a hidden field.** A page that names none gets the site's default form, so the
  pages already live send exactly what they sent before. An unknown name is refused and logged, and nothing
  is sent.
- **Generate the shared tests from the descriptions.** For every form: each required field left empty is
  refused with that field's own words, each field one character over its limit is refused, every field at
  its limit is accepted, and optional fields left empty are accepted. These need no new test code when a
  form is added; the form's own subject, mail and reply still need tests written for them. Plant one fault
  for each new rule and see its test catch it ([17 · Monitoring](../17-monitoring.md), "Prove each test").
- **Have the program check every description when it starts,** and refuse to run if one cannot work: the
  default form missing from the site's forms, a field listed twice, no name field or no email field (the
  mail's `Reply-To` needs both), a field with the same name as a shared one (the hidden field naming the
  form, the honeypot, the bot-check token), a field with no length limit. Every running copy loads every
  site's descriptions, so the tests check exactly what production will load. The price is that a broken
  description that reaches production stops the forms on every site, so run the tests before any restart,
  including one that plants a form with no email field and expects the program to refuse to start.
- **The visitor chooses the form,** so every form must be safe for anyone to choose. A form may change what
  is asked and how the mail reads. It may never send mail to an address the visitor supplies: the recipients
  are the site's own fixed addresses, so no copy goes to the visitor. Nor may it change the limits: count
  them per visitor across all the forms a running copy serves, so a second form does not double what one
  visitor can send.
- **Catch every error the mail library can raise for an address, and still answer the visitor.** Test the
  email check with addresses the library itself rejects, not only with addresses that look wrong to a
  person. A few addresses passed the form's pattern and then made the library raise a different kind of
  error from the one the program caught, so the connection dropped with no answer. The HTML standard's rule
  for a field marked `type="email"` refuses those addresses, so a visitor's browser would not send them:
  only a direct request, such as a bot's, reached the fault, and no visitor would have reported it.

*Status: the forms already live run on this design, and the first form added through it is live too. No real
message has come through that one yet; the limits shared across forms have run only in tests; and an alert
for a program that refuses to start has not been induced.*

### Taking a feature off a live site

Say a page goes, with its own form and a small API it reads. Closing the form means that the server refuses
what it sends. Make the changes in this order, and keep the steps close together, since from step 1 the
feature is watched less:

1. **Stop the checks that look for the feature in public.** A scheduled browser test that still expects the
   page gets a 404 on its next run and raises an alarm. Keep testing the feature wherever it stays, such as on
   staging.
2. **Publish the site without the page,** and see that the page's own public address answers 404. A publish
   that leaves old files behind, or a copy at the CDN ([§ 4](#4-the-failures-that-are-invisible-from-inside)),
   can keep it up.
3. **Close what the page used:** its API route, and its form on the server. Until step 2 is done, the live page
   still needs both.
4. **Watch that it stays closed.** Check that the API's address answers 404, that the closed form is refused,
   and that the forms you kept still work. Try these checks before step 3 with their alerts off: the ones for
   what must be closed should fail while it is still open. After step 3, turn the alerts on and prove one.

⚠ **Don't put step 3's settings in place before step 2 is live,** even as a separate change, because they can
take effect without you. With Docker, a changed settings file that is mounted into a container is read at the
next restart, whatever causes it, and some programs read it as soon as it changes. A changed line in the Compose
file waits until the container is recreated (`docker compose up`). Here the API's route was in a mounted file and
the form's switch in the Compose file, so a reboot in between would have closed the API under the live page and
left the form open.

**Check the answer's words, not only its status**
([17 · Monitoring](../17-monitoring.md#check-function-not-reachability)). A check that sends an empty form
expects to be refused, but a closed form refuses it too, here with the same status, 400. On the status alone,
the check stays green when the wrong form is closed by mistake. For a form you kept, name that form in the
request and look for its own complaint about the empty field. For the closed one, look for the words that say
the form is not accepted.

*Status: done once, in this order. No check raised an alarm because of the change itself. Proving one of the
new alerts did set off a false one, from another check
([17 · Monitoring](../17-monitoring.md#prove-the-alert-path--an-induced-failure-not-a-green-page)).*

### When each site has its own session

A platform that serves several sites often ends up with one AI session per site, each working in
that site's repo. The platform must then stop one site's session from publishing over another's,
and the guardrail that holds is **structural**, not a line in each repo's rules file:

- **The site registry lives on the platform side.** One file maps each site to its repo, build
  command and output folder, and it lives beside the platform, never in a site's repo. A session
  can edit everything in its own repo without changing what the registry says about it.
- **Deploy takes no site argument.** It resolves the repo it is run from, by real path, and looks
  that up in the registry. There is no argument to point at another site, so the one action that
  reaches the live platform can only reach this site. Run it by its platform path, not from a copy
  inside a site repo, which that site's session could edit.
- **It fails closed.** A repo that is not registered, or registered twice, a name or output folder
  that could escape its directory, a failed build and an **empty** build output all refuse to
  publish. Publishing mirrors the output with `--delete`, so an empty build would otherwise delete
  the live site.
- **Production passes the site's own check first.** One build serves staging and production, so the
  build cannot know where it is headed; the deploy step is the one point that does. A registry row can
  name a production check, which runs against the exact output about to be published, before anything
  is copied, and refuses on any failure — including a dry run. Because the check lives in the
  platform's registry, a site cannot switch it off from its own repo.
- **Monitoring and backups are provisioned with the site, not after.** A health check and a backup
  do not follow a new site on their own; adding a registry row without them is adding an
  unmonitored, unbacked service ([§ 5](#5-monitoring-must-follow-the-traffic),
  [§ 6](#6-back-up-and-prove-the-restore)).

⚠ **State the limit plainly.** Sessions that run as the same OS user can still reach each other's
files. This makes cross-site damage by **accident** structurally hard and visible in history; it
does not prevent it on **purpose**. If that trade is unacceptable, the answer is a separate OS user
or container per site, a decision worth making before the first incident rather than after.

A starter with the registry template, the deploy script and its tests is in
[`skeleton/websites/`](../../skeleton/websites/README.md).

---

## 8. If you also build a status page

⚠ **Out-of-flow CSS rules belong in the global block, not inside a media query.** A `display:none` or
`position:fixed` that lives only inside a `max-width` breakpoint leaves the element **in flow** at
larger widths. In a fixed-column grid it becomes an extra grid item and shifts every sibling by one —
panes read as swapped, with valid CSS, parsing JS, and a correct DOM. Nothing errors; the grid does
what it was told. Audit by counting a grid container's in-flow children against its declared columns.

---

## Adapt it

- **One site, no CMS?** Skip the CMS and database; the tunnel and DNS work is unchanged.
- **Don't want a tunnel provider?** Port-forwarding works, but you own the exposure.
- **Already have public DNS elsewhere?** The record-diff gate still applies; it is about **your mail**,
  not about any particular provider.

---

## Related

- [08 · Networking](../08-networking.md) — the private mesh, and publishing a service deliberately
- [17 · Monitoring](../17-monitoring.md) — checks, alerting, proving the alert
- [E11 · Publish a service](E11-publish-a-service.md) — the single-service, mesh-hostname case
- [E16 · Health, alerting & the update digest](E16-fleet-health-and-alerting.md)
