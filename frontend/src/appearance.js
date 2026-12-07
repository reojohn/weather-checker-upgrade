// Visual treatment only: never changes the underlying provider data.
export function skyTheme(code,isDay){
  if(isDay===0)return 'night';
  if([71,73,75,77,85,86].includes(code))return 'snow';
  if([51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99].includes(code))return 'storm';
  if(code===0||code===1)return 'clear';
  return 'cloudy';
}
// Match the SVG coordinate system to the measured plot and actual card centers.
export function measureForecastLayout(plot, row){
  if(!plot||!row)return null;
  const rect=plot.getBoundingClientRect();
  if(rect.width<=0||rect.height<=0)return null;
  const centers=Array.from(row.children,card=>{
    const bounds=card.getBoundingClientRect();
    return bounds.left+bounds.width/2-rect.left;
  });
  return {width:rect.width,height:rect.height,centers};
}
export function forecastPoints(days,layout){
  const values=days.map(d=>d.high_c).filter(Number.isFinite);
  if(!values.length)return days.map(()=>null);
  const lo=Math.min(...values),hi=Math.max(...values),span=Math.max(hi-lo,4),center=(hi+lo)/2;
  const width=layout?.width??1000,height=layout?.height??130;
  return days.map((d,i)=>{
    if(!Number.isFinite(d.high_c))return null;
    const x=layout?.centers?.[i]??(i+.5)*width/days.length;
    const y=height*(.5-(d.high_c-center)*.58/span);
    return {x,y};
  });
}
export function forecastPath(points){
  let path='',previous=null;
  for(const p of points){if(!p){previous=null;continue;}
    if(!previous)path+=`M ${p.x} ${p.y} `;
    else {const mid=(previous.x+p.x)/2;path+=`C ${mid} ${previous.y}, ${mid} ${p.y}, ${p.x} ${p.y} `;}
    previous=p;
  }
  return path.trim();
}

// Map the actual UV bands to equal-sized visual segments (not a linear scale).
export function uvPosition(value){
  if(!Number.isFinite(value)||value<0)return null;
  const bounds=[0,3,6,8,11,14];
  const v=Math.min(value,14);
  const i=Math.min(4,bounds.findIndex((b,j)=>j>0&&v<b)-1);
  const band=i<0?4:i;
  return 20*(band+(v-bounds[band])/(bounds[band+1]-bounds[band]));
}
