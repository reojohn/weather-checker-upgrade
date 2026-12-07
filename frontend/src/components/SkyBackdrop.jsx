import React,{useEffect,useState} from 'react';
const themes=['clear','cloudy','storm','night','snow'];
// Retain the previous layer until the new local artwork has loaded. Optional
// photos are installed locally; if a file is missing, use the bundled WebP.
export default function SkyBackdrop({sky}){
  const [photos,setPhotos]=useState(null),[layers,setLayers]=useState([]);
  useEffect(()=>{const controller=new AbortController();fetch('/skies/photos.json',{signal:controller.signal}).then(r=>r.ok?r.json():{}).then(d=>{if(!controller.signal.aborted)setPhotos(d&&typeof d==='object'?d:{});}).catch(()=>{if(!controller.signal.aborted)setPhotos({});});return()=>controller.abort();},[]);
  useEffect(()=>{if(!themes.includes(sky)||photos===null)return;let active=true;const image=new Image();const fallback=`/skies/${sky}.webp`;const photo=photos[sky]===true?`/skies/${sky}-photo.jpg`:fallback;let source=photo;
    image.onload=()=>{if(active)setLayers(old=>old.at(-1)===source?old:[...old.slice(-1),source]);};
    image.onerror=()=>{if(active&&source!==fallback){source=fallback;image.src=source;}};image.src=source;
    return()=>{active=false;image.onload=null;image.onerror=null;};
  },[sky,photos]);
  useEffect(()=>{if(layers.length<2)return;const t=setTimeout(()=>setLayers(old=>old.length>1?old.slice(-1):old),850);return()=>clearTimeout(t);},[layers]);
  return <div className="sky-backdrop" aria-hidden="true">{layers.map(url=><div className={`sky-layer ${url.endsWith('-photo.jpg')?'photo-layer':'art-layer'}`} key={url} style={{backgroundImage:`url("${url}")`}}/>)}</div>;
}
