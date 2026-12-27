"use strict";

// Compare a georeferenced gameplay trace to the ST_072 reference centerline.
function review(osm, samples, {corridor, gap, backtrack}) {
  for (const n of [corridor, gap, backtrack])
    if (!Number.isFinite(n) || n < 0) throw Error("Invalid tolerance");
  if (!corridor || !gap || !Array.isArray(samples) || samples.length < 2)
    throw Error("Missing coverage or tolerance");
  function way(id) {
    const matches = osm.elements.filter(w => w.type === "way" && w.id === id);
    if (matches.length !== 1 || matches[0].tags.name !== "Calle Manuel Estacio")
      throw Error("Wrong map");
    return matches[0].geometry;
  }
  const west = way(1098035343), east = way(34906787);
  const origin = west[0];
  function xy({lat, lon}) {
    if (!Number.isFinite(lat) || !Number.isFinite(lon) ||
        Math.abs(lat)>90 || Math.abs(lon)>180) throw Error("Invalid coordinate");
    return [(lon-origin.lon)*111320*Math.cos(-12.0835*Math.PI/180),
            (lat-origin.lat)*110540];
  }
  if (west.length !== 2 || east.length !== 8 ||
      west[1].lat !== east[0].lat || west[1].lon !== east[0].lon)
    throw Error("Broken reference");
  const points = [origin, ...east].map(xy);
  let length = 0;
  const segments = points.slice(1).map(([x,y],i) => {
    const [a,b] = points[i], dx=x-a, dy=y-b, size=Math.hypot(dx,dy);
    if (dx<=0 || !size) throw Error("Invalid segment");
    const start=length;
    length+=size;
    return {a,b,dx,dy,size,start};
  });
  if (Math.abs(length-550.23)>0.01) throw Error("Unexpected route length");
  function project(sample) {
    const [x,y]=xy(sample);
    let best = {distance:Infinity};
    for (const {a,b,dx,dy,size,start} of segments) {
      const t=Math.max(0,Math.min(1,((x-a)*dx+(y-b)*dy)/(size*size)));
      const distance=Math.hypot(x-a-t*dx,y-b-t*dy);
      if (distance<best.distance) best={distance, station:start+t*size};
    }
    return best;
  }
  const issues = new Set();
  let peak=0, previous, maxOffset=0, maxGap=0, maxRetreat=0;
  for (const sample of samples) {
    const p=project(sample);
    if (!previous && p.station>corridor) issues.add("late start");
    if (previous) maxGap=Math.max(maxGap,Math.abs(previous.station-p.station));
    maxOffset=Math.max(maxOffset,p.distance);
    maxRetreat=Math.max(maxRetreat,peak-p.station);
    peak=Math.max(peak,p.station);
    previous=p;
  }
  if (length-previous.station>corridor) issues.add("early finish");
  if (maxOffset>corridor) issues.add("off route");
  if (maxGap>gap) issues.add("coverage gap");
  if (maxRetreat>backtrack) issues.add("reverse travel");
  return {length,maxOffset,maxGap,maxRetreat,issues:[...issues]};
}
module.exports = review;
