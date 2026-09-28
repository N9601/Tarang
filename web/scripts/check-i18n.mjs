// Translation check: every language in src/i18n.jsx has exactly the English
// keys (with matching string / function types), and every literal t('key')
// in src/ exists. Run with `npm run check:i18n`; exits non-zero on a problem.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const SRC = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'src')
const text = fs.readFileSync(path.join(SRC, 'i18n.jsx'), 'utf8')
const start = text.indexOf('const STR = {')
const end = text.indexOf('\nconst Ctx')
if (start < 0 || end < 0) throw new Error('could not find the STR table in i18n.jsx')
// the table is a plain object literal of strings and arrow functions
const STR = new Function(text.slice(start, end).replace('const STR =', 'return'))()

const problems = []
const en = STR.en
for (const [lang, table] of Object.entries(STR)) {
  if (lang === 'en') continue
  for (const k of Object.keys(en)) {
    if (!(k in table)) problems.push(`${lang}: missing "${k}"`)
    else if (typeof table[k] !== typeof en[k]) problems.push(`${lang}: "${k}" is a ${typeof table[k]}, English has a ${typeof en[k]}`)
  }
  for (const k of Object.keys(table)) if (!(k in en)) problems.push(`${lang}: "${k}" is not in English`)
}

function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const p = path.join(dir, name)
    if (fs.statSync(p).isDirectory()) { walk(p); continue }
    if (!/\.jsx?$/.test(name)) continue
    const src = fs.readFileSync(p, 'utf8')
    for (const m of src.matchAll(/\b(?:t|tr)\(\s*'([A-Za-z0-9_]+)'\s*[,)]/g)) {
      if (!(m[1] in en)) problems.push(`${path.relative(SRC, p)}: t('${m[1]}') has no translation entry`)
    }
  }
}
walk(SRC)

if (problems.length) {
  console.error(problems.join('\n'))
  process.exit(1)
}
console.log(`i18n ok: ${Object.keys(STR).join(', ')} each have ${Object.keys(en).length} keys`)
