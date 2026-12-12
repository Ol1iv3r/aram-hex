// Run with Node 20+, curl and sharp. All images are bundled for fast in-game lookups.
const fs = require('node:fs'), sharp=require('sharp'), {execFile}=require('node:child_process')
const exec=require('node:util').promisify(execFile)
const ddragon='https://ddragon.leagueoflegends.com/cdn/'
const patch='16.24.1'
const jobs=[], root='docs/assets'
for(const dir of ['portraits','splash','items','augments']) fs.mkdirSync(root+'/'+dir,{recursive:true})
async function fetchAsset(url, target, width, fallback) {
  if(fs.existsSync(target) && !process.argv.includes('--force')) return
  let buf
  try{
    buf=(await exec('curl',['--retry','2','--max-time','35','-fsSL',url],{encoding:'buffer',maxBuffer:5000000})).stdout
    const transformed = sharp(buf).resize({width,withoutEnlargement:true}).webp({quality:width>200?86:91})
    await transformed.toFile(target)
  }catch(err){
    if(fallback) return fetchAsset(fallback,target,width)
    console.error('Failed',target,url,err.message.slice(0,220))
    process.exitCode=1
  }
}
if(process.argv.includes('--heroes')) {
 const champs=fs.existsSync('work/roster.json')?require('../work/roster.json').map(c=>c.key):Object.keys(require('../work/en.json').data)
 for(const key of champs){
  jobs.push([ddragon+patch+'/img/champion/'+key+'.png',root+'/portraits/'+key+'.webp',120])
  jobs.push([ddragon+'img/champion/centered/'+key+'_0.jpg',root+'/splash/'+key+'.webp',1120,ddragon+'img/champion/splash/'+key+'_0.jpg'])
 }
}
if(process.argv.includes('--gear')){
 const dict=require('../work/dictionary.json'), data=JSON.parse(fs.readFileSync('docs/data.js','utf8').split(' = ')[1])
 for(const list of ['items','augments']) for(const id of Object.keys(data[list])){
   jobs.push([dict[list][id].icon,root+'/'+list+'/'+id+'.webp',96,list==='items'?ddragon+patch+'/img/item/'+id+'.png':null])
 }
}
async function worker(){while(jobs.length) await fetchAsset(...jobs.shift())}
Promise.all(Array.from({length:8},worker)).then(()=>console.log('Downloads done.'))
