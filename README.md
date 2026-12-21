# GIG website (www.gig.live)

Static site plus one form endpoint, hosted on Cloudflare Pages.

- `public/` is the whole site, already built. Upload this.
- `functions/_middleware.js` handles the three forms, the security headers, redirects, and sends `410 Gone` for every old WordPress and spam URL so search engines drop them.
- `build.py` rebuilds `public/` from the copy and content. Only needed if the copy changes: `python3 build.py && python3 scan.py`.
- `scan.py` is the security gate. It must print `CLEAN` before any deploy.
- `server.js` and `Dockerfile` are the same site as a Node server, for any host other than Cloudflare. Not needed on Pages.

## Put it on Cloudflare

1. **Email first.** Sign up at resend.com, add the domain `gig.live`, and add the DNS records Resend gives you in Cloudflare. Wait until Resend shows the domain as verified. Do not touch the existing MX or SPF records, which run Google mail. If Resend asks for an SPF change, merge it into the existing SPF record rather than adding a second one.
2. **Create the project.** Workers & Pages, Create, Pages. Either connect a GitHub repo holding this folder (build command empty, output directory `public`), or run from this folder:
   ```
   npx wrangler pages deploy
   ```
3. **Add settings** under the project's Settings, Variables and Secrets (Production):
   - `RESEND_API_KEY` (secret): the Resend API key.
   - `MAIL_FROM`: an address on gig.live, for example `website@gig.live`.
   - `MAIL_TO` (optional): where form emails go. Defaults to `hello@gig.live`. Comma-separate for several.
   Redeploy after adding them.
4. **Optional stored copy of enquiries.** Create a KV namespace and bind it to the project as `ENQUIRIES`. Each enquiry is then also kept for 12 months and deleted automatically, matching the privacy policy. Without it, enquiries arrive by email only.
5. **Test on the preview address** (`https://gig-site.pages.dev` or similar). Send each form: Contact, Becoming a GIG person, Newsletter. Each should show the thank-you message and land in the inbox with `[PREVIEW]` in the subject. The preview is set to noindex automatically.
6. **Go live.** Custom domains, add `www.gig.live`, then add `gig.live`. Cloudflare replaces the old A records for you. Visitors to `gig.live` are sent to `www.gig.live`.
7. **Check:** `https://www.gig.live` loads, `https://www.gig.live/wp-login.php` returns 410, and one form sends without `[PREVIEW]`.

If a form shows an error, the email failed to send and nothing was stored. Check the two email settings and Resend's dashboard. The project's Functions logs show `enquiry <form> stored=... email <result>` for every submission, with no personal data.

## Test locally

```
npx wrangler pages dev
```

Put test settings in a `.dev.vars` file (never committed).
