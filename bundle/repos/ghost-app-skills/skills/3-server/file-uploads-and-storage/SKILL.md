---
name: file-uploads-and-storage
description: "Lets people upload pictures and files safely: checks what a file really is, keeps it private, makes it smaller. Use when somebody says 'upload a photo', 'profile picture', 'attach a PDF', 'where do I store files', 'S3', 'R2' or 'Supabase storage', 'only the owner may see it', 'the picture lies on its side', 'uploads are slow or cost too much', or 'can a file be a virus'."
---
# File uploads and storage

At the end people can send a picture or a paper, see how far it is, and get a clear sentence if it does not fit.
Nobody else can open it, nothing in it can run, and when it is deleted it is really gone.

## Do it

1. **Decide per use, in numbers.** Write one row for each place where a file comes in:

   | Use | Kinds | Most size | Then |
   |---|---|---|---|
   | profile picture | png, jpeg, webp | 5 MB | made new at 96 and 320 points, original thrown away |
   | photos in a post | png, jpeg, webp, heic | 15 MB, 10 a post | made new at 320 and 1280 |
   | a bill | pdf | 10 MB | kept as it is, only downloaded |
   | video | mp4, mov, webm | 500 MB | sent straight to the cloud, made smaller by a job |

   Also a space for each person (say 500 MB) and at most 20 uploads a minute.
2. **Where the bytes lie.** Not in the database, and not on the disk of a host that starts fresh at every release. Use an object store (S3, R2,
   Supabase Storage). One small server with its own disk and backups can keep them itself. The database holds one row for each file:
   ```sql
   create table files (
     id uuid primary key default gen_random_uuid(), owner_id uuid not null references users(id) on delete restrict,
     state text not null default 'waiting' check (state in ('waiting', 'ready', 'refused', 'deleting')),
     name text not null check (length(name) <= 120), type text, size bigint check (size >= 0), width int, height int,
     sha256 text, created_at timestamptz not null default now());
   create index on files (owner_id, created_at desc);
   ```
   `restrict` is meant: deleting a person must first delete the files (step 9), or bytes stay behind that nobody knows of.
3. **Look at the bytes, not at the name.** `holiday.png` can be a web page with a script in it, and the type the browser sends is only a claim.
   ```sh
   node scripts/check-kind.mjs --allow png,jpeg,webp --max-mb 5 photo.jpg
   # NO  photo.jpg: svg, 412 bytes. This is a svg file. Send png, jpeg, webp.
   ```
   In the server: `judge(look(first256KB), { name, size, allow, maxBytes })`. It also reads width and height, so a tiny file that opens into
   60000 x 60000 points is refused before anybody opens it. A wrong ending alone is fine (phones do that): go on with the real kind.
4. **Count while it comes in.** Refuse by `Content-Length`, then count the bytes, because the header may be missing. Write piece by piece into
   an `incoming` folder, never the whole file into memory. Broken off or refused: delete the piece at once.
   `scripts/private-files.mjs` does all this with plain `node:http`; the picture is the raw body, so no parser for forms is needed.
5. **Our own name on the disk.** The place is a random id. The person's name goes only into the database, cleaned and cut to 120 letters, and back out in
   `Content-Disposition: attachment; filename="..."; filename*=UTF-8''...`. A name in a path is how `../../` gets in.
6. **Make every picture new.** With `sharp` this turns it upright, makes it small, and drops the place where it was taken and anything glued to its end:
   ```js
   const out = await sharp(file, { limitInputPixels: 40_000_000 })
     .autoOrient()                                    // before resize: else phone pictures lie on their side
     .resize({ width: 1280, height: 1280, fit: "inside", withoutEnlargement: true })
     .webp({ quality: 78 }).toBuffer();               // no metadata unless you ask for it
   ```
   Here a JPEG of 2116 KB became 57 KB at 1280 points and 5 KB at 320, a `<script>` behind its end was gone, and so was the GPS. In a page always write
   `width`, `height` and `srcset`, see `fast-pages`. More than a few pictures at once: do it in a job, `jobs-webhooks-and-emails`. HEIC: the ready-made
   sharp may not open it, let the phone send JPEG or try one before you promise it.
7. **SVG, HTML and PDF.** An SVG is a small web page and can run scripts under your address. Best: do not take it. Must a logo be SVG? Turn it into a PNG with the
   same `sharp` line (`.png()`), and show that. PDFs are only downloaded. Everything from people is sent with:
   ```
   Content-Type: <the kind we found>        X-Content-Type-Options: nosniff
   Content-Security-Policy: default-src 'none'; sandbox        Content-Disposition: attachment   (inline only for png, jpeg, webp)
   ```
   and better from another domain than the app's, so that a mistake cannot reach the sign-in cookie.
   Do people open files of strangers (papers, zip)? Let ClamAV or a scan service look at them in a job, state stays `waiting` until it says yes. Bytes
   that look like a PDF can still hold something bad: a kind check is no virus check.
8. **Private files with links that end.** The bucket is closed to the public. The app asks `GET /v1/files/{id}/link`; the server checks "is it theirs?" and
   gives a link for 5 minutes, signed with HMAC over the id and the end time (`link()` in the script; its key is the setting `LINK_SECRET`, 32 random bytes, without it links die at each restart), or a presigned link of the cloud. Such a link opens
   for everybody who has it, so: short, never in a log or an email, never saved in the database. Ask for a new one each time a page opens. Emails link to the page in the
   app instead. Large files go from the browser straight to the cloud: `references/cloud-storage.md` has the tried code, and two traps.
9. **Delete for real, after a yes.** Row to `deleting`, then a job deletes the file and its small versions, then the row. If it breaks in between, the job does it
   again. Once a day a sweep removes what is older than a day and has no row, and what stayed `waiting`. Tell people that backups forget it later (say after how many days).
10. **Costs.** You pay for space, for each request and, with many hosts, for each GB that goes out. Free to start, check the price page. What makes it dear: originals of 8 MB
    shown as thumbnails, versions of deleted files kept for ever, videos. Make small versions, let the browser keep them (`private, max-age=300`; public ones a year, with a new
    name for each change), set a warning at an amount you choose.

**The page:** a real `<input type="file" accept="image/png,image/jpeg,image/webp">` in a big label, drop as an extra, one row for each file with a progress bar, Stop, and the reason
if it fails. `fetch` tells nothing about sent bytes in all browsers, `XMLHttpRequest` with `upload.onprogress` does. Try ours: `node scripts/private-files.mjs serve out/`.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| the picture lies on its side | the phone only notes how it was held | `autoOrient()` before `resize` |
| all files are gone after a release | saved on the host's own disk | object store, step 2 |
| "Error" after 3 minutes of waiting | the size is checked at the end | check in the browser for comfort, by the header at once, and while counting |
| a stranger opened a private paper | public bucket, address that can be guessed | step 8 |
| the server falls over with 5 uploads | whole files in memory | step 4 |
| the page is slow, the bill is high | originals as thumbnails | step 6 |
| strange window when opening a file | HTML or SVG shown under our address | step 7 |
| where somebody lives can be read from a photo | GPS left in the file | step 6 |

## Look

1. `node scripts/check-kind.mjs demo out/kind` (13 true and lying files) and `node scripts/private-files.mjs demo out/files` (14 checks) both end with `OK`.
2. Send the 13 files of `out/kind` to your own app. Only `true.png` and `phone.jpg` may come through; `true.jpg` and `true.webp` pass the kind check but hold no picture, so `sharp` must refuse them with a sentence, not with a 500. Then an empty file, one byte over the limit, the same one ten times.
3. As a second person open the first one's file, its link route and its delete: 404 each time. Open an old link after 6 minutes: refused.
4. Pull the net out at half: a sentence and a way to go on, and nothing left in `incoming`.
5. Pictures at 390 and 1280 pixels: with a name of 80 letters, one good, one refused and one still going. Nothing is cut off, the reason is beside its file, buttons are at least 44 high.
6. Upload a photo taken upright with a phone: it stands upright, and `sharp(out).metadata()` shows no `exif`.

Score out of 10, 2 points each: only the allowed kinds; private stays private; small and upright; deleted is gone; the page says what happens. 10 means points 2 to 6 were done on your app.
Mend the weakest first, then look again.

## Works well with
`server-with-node`, `jobs-webhooks-and-emails`, `row-rules-and-supabase`, `forms-that-work`, `fast-pages`, `roles-and-teams`, `backups-and-restore`, `secrets-and-keys`

Tried: Node 22.24, `sharp` 0.35.6, real GIF, WebP, AVIF, MP4, MOV, WebM, MP3 and progressive JPEG files, the page in Chromium at both widths, the cloud code against a pretend S3 (moto 5.2.7).
Not tried: a real S3, R2 or Supabase bucket, ClamAV, HEIC from a real phone, pausing and going on with a broken upload.
