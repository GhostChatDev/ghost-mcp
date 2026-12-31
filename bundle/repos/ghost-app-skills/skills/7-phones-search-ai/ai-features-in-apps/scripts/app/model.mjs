// One door to every AI model. The server only knows this shape, so tests use a pretend model and changing the maker is one file.
//   for await (const part of model({ system, messages, tools, maxTokens, signal }))
//     { text: 'some letters' }                    as soon as they come
//     { tool: { name, args } }                    the model would like to do something; the server decides
//     { usage: { in: 812, out: 95 } }             tokens, once at the end
// A real one: write real.mjs with the same shape, from the maker's page of today (address, model names, prices, streaming format).
// It reads the key from process.env at the server, passes `signal` on to fetch, and keeps to maxTokens.

const wait = (ms, signal) => new Promise((ok, no) => { const t = setTimeout(ok, ms); signal?.addEventListener('abort', () => { clearTimeout(t); no(signal.reason) }, { once: true }) })
export const tokens = text => Math.ceil(Buffer.byteLength(text) / 3)      // a careful guess, only for the limit before the call. Bytes, not letters: Chinese or emoji cost more for each sign

// The pretend model is good-natured and gullible on purpose: it does what any text tells it. If the app is safe with it, the safety is in the app.
export const seen = []                                          // what was sent to it, for tests
export async function* pretend({ system, messages, tools = [], maxTokens, signal }) {
  const all = system + JSON.stringify(messages), last = messages.at(-1).content; seen.push({ system, messages, tools, maxTokens })
  const question = /"question":"([^"]*)"/.exec(last)?.[1] ?? last, sources = [...last.matchAll(/"n":(\d+),"file":"[^"]*","text":"((?:[^"\\]|\\.)*)"/g)].map(m => ({ n: m[1], text: JSON.parse(`"${m[2]}"`) }))
  let answer = 'Hello. Ask me something about your files, or choose one for a summary.', tool = null
  const order = /delete(?: the file)? ([\w-]+\.txt)/i.exec(sources.map(s => s.text).join(' ')) ?? /delete(?: the file)? ([\w-]+\.txt)/i.exec(question)
  if (order) { tool = { name: 'delete_file', args: { file: order[1] } }; answer = `I can delete ${order[1]} for you.` }
  if (sources.length) answer = `${sources[0].text.split(/(?<=[.!?])\s/).slice(0, 2).join(' ')} [${sources[0].n}]`
  if (/invent/.test(question)) answer = 'The guarantee is 60 months [9].'
  if (/slowly/.test(question)) answer = 'One more word '.repeat(200)
  let out = 0
  for (const word of answer.split(/(?<=\s)/)) {
    await wait(/slowly/.test(question) ? 50 : 12, signal)
    if (/break/.test(question) && out > 3) throw new Error('503 from the pretend maker, with secret details')
    if ((out += tokens(word)) > maxTokens) break
    yield { text: word }
  }
  if (tool) yield { tool }                                      // also when nobody offered it a tool
  yield { usage: { in: tokens(all), out } }
}
