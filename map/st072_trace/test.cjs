"use strict";
const review = require("./review.cjs");
function test(osm) {
  const way = id => osm.elements.find(w=>w.type==="way" && w.id===id).geometry;
  const path=[way(1098035343)[0],...way(34906787)];
  const samples=[];
  for (let i=1;i<path.length;i++) {
    const a=path[i-1], b=path[i];
    for (let k=0;k<30;k++)
      samples.push({lat:a.lat+(b.lat-a.lat)*k/30,lon:a.lon+(b.lon-a.lon)*k/30});
  }
  samples.push(path.at(-1));
  const limits={corridor:8,gap:6,backtrack:5};
  const run = s=>review(osm,s,limits);
  const result=run(samples);
  if (result.issues.length) throw Error(JSON.stringify(result));
  function expect(s,issue) {
    if (!run(s).issues.includes(issue)) throw Error("Missed "+issue);
  }
  expect(samples.slice(10),"late start");
  expect(samples.slice(0,-30),"early finish");
  expect([...samples].reverse(),"reverse travel");
  expect([samples[0],samples.at(-1)],"coverage gap");
  const detour=samples.slice();
  detour[100]={...detour[100],lat:detour[100].lat+0.001};
  expect(detour,"off route");
  expect([...samples.slice(0,24),...samples.slice(16,24).reverse(),...samples.slice(24)],"reverse travel");
  for (const bad of [[],[path[0],{lat:null,lon:0}]]) {
    let rejected=false;
    try { run(bad); } catch { rejected=true; }
    if (!rejected) throw Error("Accepted malformed trace");
  }
  return result;
}
module.exports=test;
