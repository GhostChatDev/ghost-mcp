# Files straight from the browser to the cloud

For files over about 10 MB, or when the host limits the body (many serverless hosts take only a few MB). The server never sees the bytes on the way in, so it
looks at them afterwards. Tried with `@aws-sdk/client-s3` and `@aws-sdk/s3-request-presigner` 3.1197.0 against a pretend S3 (moto), the two `Match` lines against a small server of our own that answers as S3 should. R2 and others speak the same language:
give `endpoint`, read their page about what they leave out.

## The way of a file
1. The app asks: `POST /v1/files { "name", "size", "type" }`. The server checks sign-in, size, kind and space, makes a row `waiting`, and gives a link for `incoming/<id>`.
2. The browser sends the file with `PUT` to that link.
3. The app says `POST /v1/files/{id}/done`. The server takes the true size from the cloud, reads the first 256 KB, judges them, copies the file to `files/<id>`
   with the kind it found, deletes `incoming/<id>`, and sets the row to `ready`. A picture is made new instead of copied.
4. The sweep removes rows that stayed `waiting` for a day. A lifecycle rule on the bucket deletes everything in `incoming/` after 1 day, and unfinished multipart uploads too.

## Code
```js
import { S3Client, PutObjectCommand, GetObjectCommand, HeadObjectCommand, CopyObjectCommand, DeleteObjectCommand } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";
import { look, judge } from "./check-kind.mjs";

// the keys come from the environment (AWS_ACCESS_KEY_ID ...), never from the code
const s3 = new S3Client({ region: process.env.S3_REGION, endpoint: process.env.S3_ENDPOINT, requestChecksumCalculation: "WHEN_REQUIRED" }); // trap 1
const Bucket = process.env.S3_BUCKET;

export const linkToSend = (id, type, size) => getSignedUrl(s3,
  new PutObjectCommand({ Bucket, Key: `incoming/${id}`, ContentType: type, ContentLength: size }),
  { expiresIn: 300, signableHeaders: new Set(["content-type", "content-length"]) }); // trap 2

export const linkToRead = (id, name) => getSignedUrl(s3,
  new GetObjectCommand({ Bucket, Key: `files/${id}`, ResponseContentDisposition: `attachment; filename="${name.replace(/[^\w.-]/g, "_")}"` }),
  { expiresIn: 300 });

// Before this: is the row theirs, and is it still `waiting`? id and name come from the row, never from the request.
export async function done(id, name, rules) {
  const Key = `incoming/${id}`;
  const { ContentLength: size, ETag } = await s3.send(new HeadObjectCommand({ Bucket, Key }));
  const part = size && await s3.send(new GetObjectCommand({ Bucket, Key, Range: "bytes=0-262143", IfMatch: ETag })); // an empty file has no range
  const found = part ? look(Buffer.from(await part.Body.transformToByteArray())) : { kind: null };
  const got = judge(found, { name, size, ...rules });
  if (got.ok) await s3.send(new CopyObjectCommand({ Bucket, CopySource: `${Bucket}/${Key}`, CopySourceIfMatch: ETag, Key: `files/${id}`, ContentType: found.type, MetadataDirective: "REPLACE" }));
  await s3.send(new DeleteObjectCommand({ Bucket, Key }));
  return { ...got, ...found, size };
}
```

`IfMatch` and `CopySourceIfMatch` matter: the link for sending still works for some minutes, so somebody could send a good file, say "done", and put a bad one
in its place between the look and the copy. With them the cloud answers 412 instead. Treat that as refused.

## Two traps, both seen here
1. Without `requestChecksumCalculation: "WHEN_REQUIRED"` the link for sending held `x-amz-checksum-crc32=AAAAAA==`, the checksum of an empty file. Our pretend S3 did not care,
   a store that compares it refuses every real file.
2. Without `signableHeaders` only `content-length` and `host` were signed (`X-Amz-SignedHeaders` in the link), so the browser could send any `content-type`. Look into your own link
   to see what is signed.

## Settings of the bucket
- All public access is blocked. The key of the app may only read, write and delete in this one bucket.
- CORS: only your own address, methods `PUT` and `GET`, header `content-type`. Without it the browser says only "Failed to fetch".
- Versioning keeps deleted files. Good against accidents, but then add a rule that removes old versions after, say, 30 days, and say so to people.
- Supabase Storage: a private bucket, rules on `storage.objects` for each person's folder, `createSignedUrl` for reading. See `row-rules-and-supabase` and the maker's page.

## The browser
```js
const x = new XMLHttpRequest(); x.open("PUT", link);
x.setRequestHeader("content-type", file.type); // must be the one that was signed
x.upload.onprogress = (e) => { bar.value = e.loaded / e.total; };
x.onload = () => (x.status === 200 ? tellServerDone(id) : say("This did not work. Try again."));
x.onerror = () => say("The connection broke. Try again."); x.send(file);
```
