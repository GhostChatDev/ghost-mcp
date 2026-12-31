// Makes an email that reads well everywhere: HTML and plain text from the same few words, nothing from outside can break it. Node 22, no packages.
//   node scripts/email.mjs demo OUT     writes OUT/mail.html, mail.txt and mail.eml (open it in a mail program), and checks them
// In a job: const mail = makeEmail({...}); await transport.sendMail({ from, to, subject: mail.subject, text: mail.text, html: mail.html, headers: mail.headers })
import fs from "node:fs";
import path from "node:path";
import { randomUUID } from "node:crypto";

const safe = (t) => String(t).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const oneLine = (t, most) => { const s = String(t).replace(/[\p{Cc}\u2028\u2029]+/gu, " ").trim(); return s.length > most ? `${s.slice(0, most - 1)}…` : s; }; // a line break in a subject could add a header
function link(url) { const u = new URL(url); if (u.protocol !== "https:") throw new Error(`a link in an email needs https and the whole address: ${url}`); return u.href; }

/**
 * words: { subject, preview, title, lines: [..], button: { say, url }, why, sender }
 * unsubscribe: { page, oneClick }: only for news and adverts, and then a must. oneClick takes a POST without sign-in.
 */
export function makeEmail({ subject, preview, title, lines, button, why, sender, unsubscribe, look = { ink: "#1c2420", soft: "#55625b", strong: "#146b43", back: "#f1f4f2" } }) {
  const to = button && link(button.url), off = unsubscribe && link(unsubscribe.page);
  const row = (inside, pad) => `<tr><td style="padding:${pad};font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:24px;color:${look.ink}">${inside}</td></tr>`;
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="color-scheme" content="light dark"><title>${safe(oneLine(subject, 150))}</title></head>
<body style="margin:0;padding:0;background:${look.back}">
<div style="display:none;max-height:0;overflow:hidden">${safe(preview)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${look.back}"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:12px;text-align:left">
${row(`<strong style="color:${look.strong}">${safe(sender)}</strong>`, "28px 28px 0")}
${row(`<h1 style="margin:0;font-size:24px;line-height:31px;overflow-wrap:anywhere">${safe(title)}</h1>`, "14px 28px 4px")}
${lines.map((l) => row(`<span style="overflow-wrap:anywhere">${safe(l)}</span>`, "8px 28px")).join("\n")}
${button ? row(`<a href="${safe(to)}" style="display:inline-block;background:${look.strong};color:#ffffff;text-decoration:none;font-weight:bold;padding:13px 22px;border-radius:8px">${safe(button.say)}</a>`, "16px 28px 8px") + row(`<span style="font-size:14px;line-height:20px;color:${look.soft};overflow-wrap:anywhere">The button does not work? Copy this address: ${safe(to)}</span>`, "8px 28px") : ""}
${row(`<span style="font-size:14px;line-height:20px;color:${look.soft}">${safe(why)}${off ? ` <a href="${safe(off)}" style="color:${look.soft}">Stop these emails</a>` : ""}</span>`, "16px 28px 28px")}
</table></td></tr></table></body></html>`;
  const text = [title, "", ...lines.flatMap((l) => [l, ""]), ...(button ? [`${button.say}:`, to, ""] : []), "-- ", sender, why, ...(off ? [`Stop these emails: ${off}`] : [])].join("\n");
  const headers = { ...(unsubscribe && { "List-Unsubscribe": `<${link(unsubscribe.oneClick)}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" }) };
  if (Buffer.byteLength(html) > 90_000) throw new Error("over 90 KB: some mail programs cut long emails off");
  return { subject: oneLine(subject, 150), html, text, headers };
}
/** The whole message as a file, to look at. For sending use a mail package or your service. */
export function toEml(mail, { from, to }) {
  const b64 = (t) => Buffer.from(t).toString("base64").replace(/.{76}/g, "$&\r\n"), mark = `part-${randomUUID()}`, words = (t) => (/^[\x20-\x7e]*$/.test(t) ? t : [...t].reduce((all, c) => { if (Buffer.byteLength(all.at(-1) + c) > 42) all.push(""); all[all.length - 1] += c; return all; }, [""]).map((p) => `=?UTF-8?B?${Buffer.from(p).toString("base64")}?=`).join("\r\n "));
  const part = (type, t) => `--${mark}\r\nContent-Type: ${type}; charset=utf-8\r\nContent-Transfer-Encoding: base64\r\n\r\n${b64(t)}\r\n`;
  const head = { From: oneLine(from, 200), To: oneLine(to, 200), Subject: words(mail.subject), Date: new Date().toUTCString().replace("GMT", "+0000"), "Message-ID": `<${randomUUID()}@example.com>`, "MIME-Version": "1.0", ...mail.headers, "Content-Type": `multipart/alternative; boundary="${mark}"` };
  return `${Object.entries(head).map(([k, v]) => `${k}: ${v}`).join("\r\n")}\r\n\r\n${part("text/plain", mail.text)}${part("text/html", mail.html)}--${mark}--\r\n`; // the best one comes last
}
function demo(folder) {
  fs.mkdirSync(folder, { recursive: true }); const bad = [], check = (what, ok) => { console.log(`${ok ? "ok " : "BAD"} ${what}`); if (!ok) bad.push(what); };
  const name = 'Zoë <img src=x onerror=alert(1)> & "Co"', mail = makeEmail({
    subject: `Bring the drill back tomorrow, please\r\nBcc: everybody@example.com`, preview: "You have had it since Monday. Need it longer? One click is enough.", title: "The drill goes back tomorrow", sender: "Tool shed",
    lines: [`Hello ${name},`, "you borrowed the drill on Monday, 21 December. It is due tomorrow, Sunday 27 December, before 18:00.", "Need it longer? Nobody is waiting for it, so you can keep it for 3 more days."],
    button: { say: "Keep it 3 more days", url: "https://app.example.com/loans/7?from=mail&days=3" }, why: "You get this because you borrowed something.", unsubscribe: { page: "https://app.example.com/mail-settings", oneClick: "https://app.example.com/v1/mail/off?t=example" },
  });
  const eml = toEml(mail, { from: '"Tool shed" <hello@mail.example.com>', to: "zoe@example.com\r\nBcc: x@example.com" });
  for (const [f, t] of [["mail.html", mail.html], ["mail.txt", mail.text], ["mail.eml", eml]]) fs.writeFileSync(path.join(folder, f), t);
  const heads = eml.split("\r\n\r\n")[0];
  check("a name with HTML in it stays a name", !mail.html.includes("<img") && mail.html.includes("&#60;img")); check("nobody can add a header", !/^Bcc:/im.test(heads) && !/[\r\n]/.test(mail.subject));
  check("the text says the same, with the whole address", mail.text.includes("https://app.example.com/loans/7?from=mail&days=3") && !/<\/?(p|td|a)\b/.test(mail.text)); check("one click to stop", heads.includes("List-Unsubscribe-Post: List-Unsubscribe=One-Click"));
  check("no script, no picture from outside, small", !/<script|<img|<link/i.test(mail.html) && Buffer.byteLength(mail.html) < 20_000); let refused = 0; for (const url of ["javascript:alert(1)", "http://example.com", "/loans/7"]) try { makeEmail({ subject: "a", preview: "", title: "", lines: [], button: { say: "x", url }, why: "", sender: "" }); } catch { refused++; } check("a link without https is refused", refused === 3);
  console.log(bad.length ? "WRONG" : `OK, look at ${path.join(folder, "mail.html")}`); process.exitCode = bad.length ? 1 : 0;
}
if (process.argv[1] && import.meta.filename === fs.realpathSync(process.argv[1])) {
  if (process.argv[2] === "demo" && process.argv[3]) demo(process.argv[3]); else { console.error("node email.mjs demo OUT"); process.exitCode = 2; }
}
