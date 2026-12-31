# Passkeys, second steps and signing in with another service

## Passkeys in plain words
The phone or computer keeps a secret key for your site and opens it with a finger, a face or the device's code. Your server keeps only the public half. There is nothing to type, nothing to reuse on another site, and a false copy of your page gets nothing, because the key is bound to your address.

Offer it **after** the first sign-in ("Next time without a password?"), not in place of everything on day one. Keep the mailed link as the way back for somebody who lost the device, and let people have several passkeys with a name and a date each.

```sql
create table passkeys (
  id text primary key,                 -- credential.id
  user_id uuid not null references users on delete cascade,
  public_key bytea not null,
  counter bigint not null default 0,
  transports text[] not null default '{}',
  name text not null default 'Passkey',
  made_at timestamptz not null default now(),
  used_at timestamptz
);
create table challenges (              -- one open question for one browser, 5 minutes, works once
  hash text primary key,               -- sha256 of the token in a short httpOnly cookie
  challenge text not null,
  user_id uuid references users on delete cascade,
  until timestamptz not null
);
```

`passkeys.mjs`, tried with `@simplewebauthn/server` 14.2.1 (needs Node 22 or newer):

```js
import { generateRegistrationOptions, verifyRegistrationResponse, generateAuthenticationOptions, verifyAuthenticationResponse } from "@simplewebauthn/server";
// site: { name: "Plant Club", id: "app.example", origin: "https://app.example" }   id is the address without https:// and port
export async function askNew(site, user, had) {               // user is signed in, and freshly
  return generateRegistrationOptions({
    rpName: site.name, rpID: site.id, userName: user.email, userID: new TextEncoder().encode(user.id), attestationType: "none",
    excludeCredentials: had.map((p) => ({ id: p.id, transports: p.transports })),
    authenticatorSelection: { residentKey: "required", userVerification: "required" },
  });                                                         // keep .challenge at the server, for 5 minutes
}
export async function saveNew(site, challenge, response) {
  const r = await verifyRegistrationResponse({ response, expectedChallenge: challenge, expectedOrigin: site.origin, expectedRPID: site.id, requireUserVerification: true });
  if (!r.verified) return null;
  const { id, publicKey, counter, transports = [] } = r.registrationInfo.credential;
  return { id, public_key: publicKey, counter, transports };  // a row for the table
}
export const askSignIn = (site) => generateAuthenticationOptions({ rpID: site.id, userVerification: "required" });   // no list of keys: nothing is told about accounts
export async function checkSignIn(site, challenge, response, passkey) {     // passkey: the row with id = response.id
  if (!passkey) return null;
  const r = await verifyAuthenticationResponse({ response, expectedChallenge: challenge, expectedOrigin: site.origin, expectedRPID: site.id, requireUserVerification: true,
    credential: { id: passkey.id, publicKey: passkey.public_key, counter: Number(passkey.counter), transports: passkey.transports } });   // bigint comes as text
  return r.verified ? r.authenticationInfo.newCounter : null;               // save it, then start a normal session
}
```

In the page, with `@simplewebauthn/browser` 14.2.0:

```js
import { startRegistration, startAuthentication } from "@simplewebauthn/browser";
await startRegistration({ optionsJSON });     // after a click on "Add a passkey"
await startAuthentication({ optionsJSON });   // after a click on "Sign in with a passkey"
```

Rules:
1. The challenge comes from your server, is kept there and is deleted when it is read, right or wrong. Never take it back from the page. One made for adding a passkey counts only for the person in its `user_id`, and only while the same person is signed in.
2. `site.id` is for ever. Passkeys made for `app.example` do not work on `other.example`. Choose the address before you offer them.
3. After a good answer start the same session as after a password (`start(userId)` in `auth.mjs`).
4. Adding or removing a passkey needs a fresh sign-in and sends a mail: "A passkey was added".
5. A failed `verify...` throws an error in most cases. Catch it, say "That did not work, try again", and do not show the text of the error.

## A second step
A passkey with `userVerification: "required"` is already two things: the device, and the finger or code. For passwords add a six-digit code from an app (TOTP). Take it from your library. It needs: at most 5 tries for one sign-in, a code that works once, 10 spare codes shown once and stored as hashes, and a way back that does not go around it.

## Sign in with another service
Let the library or service do the exchange (it needs `state`, PKCE and `nonce`). Yours to decide:
- Know the person by **service + their id there** (`sub`), never by the mail address. Addresses change hands.
- Join it to an account you already have only if the service says the address is verified **and** your account proved the same address, or while the person is signed in and asks for it.
- Allow exactly your return addresses, written out in full, no stars.
- After signing in go only to a path of your own: accept `next=/projects/4`, refuse everything that does not start with one `/`, and `//` and `/\` too.
- Keep one more way in for when that service is down or the person loses it.

Tried: the code above, making a passkey and signing in, in Chromium with a virtual key made by its developer tools; an old answer to a new challenge and an answer for another site were refused. Not tried: a real phone or a real finger, TOTP, another service's sign-in.
