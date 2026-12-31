---
name: search-and-sharing
description: "Let people find your pages in search and AI answers, and make links look good in chats: titles, descriptions, headings, sitemap, robots.txt, structured data, share picture 1200x630. A script checks every page. Use when someone says: my site is not on Google, SEO, meta tags, the link preview is empty or shows the wrong picture, sitemap, or ChatGPT does not know my site."
---

# Found in search, and good to share

At the end every page says in plain HTML what it is about, robots find all public pages and no private ones, and a link in a chat shows a picture and a clear title.
Nobody can promise a place in the results. This makes sure that nothing technical is in the way.

## Do it

1. **See what a robot sees**, before you change anything:
   ```bash
   node scripts/check-pages.mjs demo /tmp/kiln                                   # a good and a bad site to compare
   node scripts/check-pages.mjs check out https://your.site                      # a folder of built pages
   node scripts/check-pages.mjs check http://localhost:3000 https://your.site    # your own running site
   curl -s http://localhost:3000/ | grep -c "a sentence from the page"           # 0 = only there after scripts ran
   ```
   Problems are mended, "hint" lines are looked at by a person.

2. **The text is in the HTML that the server sends.** Google can run scripts, later and not always; most robots of AI services, and those of chats that make link previews, do not. So public pages are made on the server or at build time (`fast-pages`). Pages behind the sign-in don't need this.
   Links are real `<a href="/courses">`, not a click handler. Each public page can be reached from the start page in three clicks.

3. **One page, one question.** Write down what a person would type to find this page. Then:
   | Part | Rule | Example |
   |---|---|---|
   | `<title>` | 10 to 60 letters, different on every page, the special thing first | Pottery courses and prices \| Kiln Street |
   | description | 50 to 160 letters, one or two sentences with facts | Three courses: first bowl, four cups, open table. Dates, prices and what you take home. |
   | `<h1>` | one, says the same as the title in natural words | Courses |
   | `<h2>`, `<h3>` | in order, no jumps; headings people can scan | First bowl |
   | first 60 words | the answer itself: what, for whom, where, price | |
   | address | short words, stays for ever | /courses/first-bowl |

   When an address changes, send the old one on with a lasting redirect (308 or 301). Do not write pages for robots or the same page for 50 towns.

4. **In Next.js** (tried with 16.5; in plain HTML see the demo's pages):
   ```ts
   // app/layout.tsx
   export const metadata: Metadata = {
     metadataBase: new URL(process.env.SITE_URL ?? 'https://your.site'),
     title: { default: 'Kiln Street: pottery courses in Exampletown', template: '%s | Kiln Street' },
     twitter: { card: 'summary_large_image' },
   }
   // app/meta.ts: use it on every page
   const picture = { url: '/share.png', width: 1200, height: 630, alt: 'Make your first bowl in one evening' }
   export const about = (path: string, title: string, description: string): Metadata => ({
     title, description, alternates: { canonical: path },
     openGraph: { title, description, url: path, siteName: 'Kiln Street', type: 'website', images: [picture] },
   })
   // app/courses/page.tsx
   export const metadata = about('/courses', 'Pottery courses and prices', 'Three courses: first bowl, four cups, open table.')
   ```
   A page's `openGraph` replaces the one of the layout as a whole. Leave the picture out and the page has none. This is why the helper always writes all of it.
   `canonical` in the layout would tell search that every page is the start page: put it on each page.

5. **Sitemap and robots.txt.** Folder of HTML: `node scripts/check-pages.mjs make out https://your.site`. Next.js:
   ```ts
   // app/sitemap.ts
   export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
     const rows = await publicCourses()          // only what is public; the day comes from the row
     return [{ url: site }, ...rows.map(c => ({ url: `${site}/courses/${c.slug}`, lastModified: c.changedAt }))]
   }
   // app/robots.ts
   export default function robots(): MetadataRoute.Robots {
     return { rules: { userAgent: '*', allow: '/', disallow: '/api/' }, sitemap: `${site}/sitemap.xml` }
   }
   ```
   - robots.txt is a request, not a lock, and everyone can read it. Private things need a sign-in; never list secret paths there.
   - To keep a page out of search: `<meta name="robots" content="noindex">` and do **not** forbid it in robots.txt, else the robot never reads the noindex.
   - Test and preview addresses send the header `x-robots-tag: noindex`, or ask for a password. Look twice that this does not go live.

6. **Structured data** (JSON-LD) says facts in a fixed form: LocalBusiness, Product, Article, Event, BreadcrumbList. Only what also stands on the page; no invented stars or reviews.
   ```tsx
   <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(facts).replace(/</g, '\\u003c') }} />
   ```
   The `replace` is safety: a course called `</script>...` must not break out. Which kinds are shown changes: Google stopped showing FAQ boxes in May 2026. Look at its list before you spend time.

7. **Share picture**, 1200 x 630, PNG or JPEG, under 1 MB, full address with https, no sign-in needed:
   ```bash
   node scripts/share-picture.mjs make public/share.png "Make your first bowl in one evening" "Kiln Street" "#1f3a5f"
   ```
   It is seen about 5 cm wide: 3 to 8 words, letters of 56 pixels or more (the script refuses less), nothing important at the edge. A real photo with a short line is often better. One per important page.
   Chats keep old previews for days: give the changed picture a new file name.

8. **AI services.** The same things help: plain HTML, clear facts with dates, one topic for each page. No special file is needed for Google's AI answers; `llms.txt` is optional and unproven for search.
   Search and training often have different robots of the same company, with different names. Whether to let them in is the owner's decision: ask, then look up today's names at each maker's page and write a group for each in robots.txt.

9. **After going live**, with the owner: prove the site in Google Search Console and Bing Webmaster Tools, hand in the sitemap, look once a week for a month at "pages not indexed" and at the words people typed. New sites need days to weeks.

With another stack: the tags are the same, only the place differs. In a pure browser app (Vite, Create React App) build the public pages as HTML first.

## Good and bad

| What people notice | Why | Mend |
|---|---|---|
| Not in search at all | `noindex` or `Disallow: /` came along from the test site | step 5, check the live address |
| Link in a chat without a picture | picture with a short address, behind a sign-in, or made by script | full https address, step 7 |
| Every page has the start page's picture and title | tags only in the layout | step 4 |
| Search shows another text than yours | description is the same everywhere, or doesn't answer the question | write one for each page |
| The same page twice in search | with and without www, or `?ref=` | one canonical, one redirect |
| Private page in search | hidden with robots.txt only | sign-in, noindex |
| Preview still old | kept by the chat | new file name |

## Look

- The script says 0 problems for the live address, not only for the test one.
- Turn scripts off in the browser: is the page still readable and can you click through?
- `curl -sI https://your.site/an-old-address` gives 308 or 301, and a page that does not exist gives 404, not 200.
- Look at the share picture shrunk to 300 pixels: can you still read it? Then send the link to yourself in two chat apps.
- Read all titles below each other: could a stranger choose the right page?
- Score out of 10. 10 is: 0 problems, each title names something only this page has, the answer in the first 60 words, a picture that reads at 300 pixels. 5 is: all tags are there, but they say "Home" and "Welcome". Mend the weakest page first.

## Works well with

`landing-page-that-sells` for the words, `fast-pages` for pages made on the server and for speed, `choose-the-stack`, `deploy-and-go-back`, `security-best-practices`, `installable-app-and-offline`.

Tried: Node 22.24, Chrome 159, Next.js 16.5.3 built and checked over localhost. What Google and others do was read in December 2026 through search results, not at their own pages.
Not tried: a real place in search, Search Console, previews in real chat apps, robots of AI services.
