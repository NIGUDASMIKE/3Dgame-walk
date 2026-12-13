/* Build a plain HTML + JS walking game with the project's local esbuild. */
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const {createRequire} = require('node:module')

function check(value, msg) {
  if (!value) throw new Error(msg)
}
function build() {
  const [spec, dest] = process.argv.slice(2)
  check(spec && dest, 'Usage: node pack_game.cjs manifest.json game.html')
  const manifest = fs.realpathSync(spec)
  const root = path.dirname(manifest)
  const cfg = JSON.parse(fs.readFileSync(manifest, 'utf8').replace(/^\uFEFF/, ''))
  function projectFile(input) {
    check(typeof input==='string' && input && !path.isAbsolute(input), 'Use relative input paths')
    const file = fs.realpathSync(path.join(root,input))
    const sub = path.relative(root, file)
    check(!path.isAbsolute(sub) && !sub.split(path.sep).includes('..') && fs.statSync(file).isFile(),
          'An input resolved outside the project or is not a file')
    return file
  }
  const esbuild = createRequire(manifest)('esbuild')
  const bundle = esbuild.buildSync({
    absWorkingDir:root, entryPoints:[projectFile(cfg.entry)], bundle:true,
    format:'iife', platform:'browser', minify:true, legalComments:'inline',
    write:false, sourcemap:false, outfile:'inline.js'
  })
  check(bundle.outputFiles.length===1,'Keep CSS inline in the template and avoid emitted files')
  let html=fs.readFileSync(projectFile(cfg.template),'utf8')
  function insert(slot, value) {
    const offset=html.indexOf(slot)
    check(offset>=0 && offset===html.lastIndexOf(slot), 'Expected exactly one '+slot)
    html=html.slice(0,offset)+value+html.slice(offset+slot.length)
  }
  const notices=(cfg.notices||[]).map(n=>fs.readFileSync(projectFile(n),'utf8')).join('\n\n')
  if (notices || html.includes('/*LICENSE*/')) insert('/*LICENSE*/',notices.replace(/-->/g,'-- >'))
  insert('/*JS*/',bundle.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'))
  const files=Object.entries(cfg.assets||{})
  const encoded=new Map()
  for (const [name,file] of files) {
    check(/^[A-Z][A-Z0-9_]{3,63}$/.test(name),'Use uppercase asset keys, e.g. FLOOR_DATA')
    check(html.includes(name),'Missing placeholder '+name)
    check(!files.some(([other])=>other!==name && other.includes(name)), 'Asset keys overlap')
    const src=projectFile(file)
    check(/\.(?:bin|glb|png|jpe?g|webp|avif|ktx2|ogg|mp3|wav|woff2)$/i.test(src),'Check asset extension')
    encoded.set(name,fs.readFileSync(src).toString('base64'))
  }
  if (files.length) html=html.replace(new RegExp([...encoded.keys()].join('|'),'g'), name=>encoded.get(name))
  check(/\.html$/i.test(dest),'Expected an .html output')
  fs.mkdirSync(path.dirname(path.resolve(dest)),{recursive:true})
  fs.writeFileSync(dest, html, {encoding:'utf8',flag:'wx'})
  console.log('Built '+Buffer.byteLength(html)+' bytes with '+files.length+' inline assets')
}
try { build() } catch (err) {
  console.error(err.message)
  process.exitCode=1
}
