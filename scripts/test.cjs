// Run with Node 18+ after rebuilding the static snapshot.
const assert=require('node:assert/strict')
const fs=require('node:fs')
global.window={}
require('../docs/data.js')
const recommend=require('../docs/recommend.js'), data=window.ARAM
const ids=Object.keys(data.augments).map(Number)
function verify(hero,picks){
  const {build,best}=recommend(data,hero,picks)
  for(const tier of [1,2,3]){
    const group=best[tier]
    assert.equal(new Set(group).size,6,hero.key+' '+picks)
    for(const id of group){
      assert.equal(data.augments[id].tier,tier)
      assert(!picks.includes(id))
      assert(hero.rank.includes(id))
      const gear=data.synergy.gear[id]
      assert(!gear||gear.some(i=>build.items.includes(i)))
    }
  }
  return best
}
const exists=(dir,key)=>assert(fs.existsSync('docs/assets/'+dir+'/'+key+'.webp'),dir+' '+key)
for(const group of ['items','augments'])Object.keys(data[group]).forEach(id=>exists(group,id))
for(const h of data.heroes){
  exists('splash',h.key)
  exists('portraits',h.key)
  assert.equal(h.builds.length,2)
  for(const id of ids)verify(h,[id])
  for(const b of h.builds){
    for(const n of [2,3])verify(h,b.augments.slice(0,n))
    const seed=b.augments.find(id=>!h.builds[0].augments.includes(id))
    if(seed)assert.equal(recommend(data,h,[seed]).build,b)
  }
  const unpopular=ids.find(id=>!h.rank.includes(id)&&!h.builds.some(b=>b.augments.includes(id)))
  assert.equal(recommend(data,h,[unpopular]).build,h.builds[0])
}
for(const name of ['sfks','scmz'])assert(data.augments[2010].aliases.includes(name))
console.log(data.heroes.length,'heroes ×',ids.length,'first picks and all second/third build paths passed.')
