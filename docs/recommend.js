'use strict'
// Use the two hand-curated builds as anchors. An unrecognized / off-meta
// selection can rule out conflicts but cannot by itself steer the build.
function recommend(data, hero, picked) {
  const {augments,synergy} = data
  const played=new Set(picked)
  const weight=(build,id)=>{
    const index=build.augments.indexOf(id)
    return [8,7,6,5,3,3,2,2][index] || 0
  }
  const affinity=hero.builds.map(build=>picked.reduce((sum,id)=>sum+weight(build,id),0))
  const build=hero.builds[affinity[1]>affinity[0]?1:0]
  const active=picked.filter(id=>hero.builds.some(b=>weight(b,id))||hero.rank.slice(0,24).includes(id))
  const combos=synergy.groups.filter(g=>active.some(id=>g.includes(id)))
  const forbidden=new Set(synergy.exclusive.filter(g=>g.some(id=>played.has(id))).flat())
  const buckets={3:[],2:[],1:[]}
  // Use within-rarity ranks so a less frequent quality has its own top six.
  hero.rank.forEach(id=>{
    if(played.has(id)||forbidden.has(id)||id===3176) return
    const required=synergy.gear[id]
    if(required && !required.some(item=>build.items.includes(item)))return
    const tier=augments[id].tier
    const list=buckets[tier]
    const rank=list.length
    const fit=weight(build,id)
    const combo=combos.filter(g=>g.includes(id)).length
    const value=fit*4+24/(1+rank/6)+Math.min(2,combo)*6/(1+rank/35)
    list.push({id,value})
  })
  const best={}
  for(const tier of [3,2,1]) best[tier]=buckets[tier].sort((a,b)=>b.value-a.value).slice(0,6).map(x=>x.id)
  return {build,best}
}
if(typeof module!=='undefined')module.exports=recommend
