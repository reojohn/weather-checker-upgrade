import React,{useEffect,useState} from 'react';
import Icon from './Icon.jsx';

// Both controls move the real native scroll container; no duplicate forecast cards.
export default function ScrollControls({target,label,contentKey,className=''}){
 const [bounds,setBounds]=useState({left:false,right:false});
 useEffect(()=>{
  const el=target.current;
  if(!el){setBounds({left:false,right:false});return;}
  const update=()=>{const left=el.scrollLeft>2,right=el.scrollLeft+el.clientWidth<el.scrollWidth-2;setBounds(old=>old.left===left&&old.right===right?old:{left,right});};
  update();el.addEventListener('scroll',update,{passive:true});window.addEventListener('resize',update);
  const ro=typeof ResizeObserver==='undefined'?null:new ResizeObserver(update);ro?.observe(el);if(el.firstElementChild)ro?.observe(el.firstElementChild);
  return()=>{el.removeEventListener('scroll',update);window.removeEventListener('resize',update);ro?.disconnect();};
 },[target,contentKey]);
 if(!bounds.left&&!bounds.right)return null;
 function move(direction){const el=target.current;if(!el)return;el.scrollBy({left:direction*Math.max(96,el.clientWidth*.75),behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});}
 return <div className={`scroll-controls ${className}`} role="group" aria-label={`${label} navigation`}><button type="button" onClick={()=>move(-1)} disabled={!bounds.left} aria-label={`Previous ${label}`}><Icon name="chevron" size={18}/></button><span>Swipe or scroll</span><button type="button" onClick={()=>move(1)} disabled={!bounds.right} aria-label={`Next ${label}`}><Icon name="chevron" size={18} className="scroll-next"/></button></div>;
}
