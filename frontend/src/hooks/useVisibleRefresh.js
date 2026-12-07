import {useEffect,useRef} from 'react';
// A hidden tab does not poll; one overdue refresh when it becomes visible.
export function useVisibleRefresh(callback,interval){
 const latest=useRef(callback);
 useEffect(()=>{latest.current=callback;},[callback]);
 useEffect(()=>{
  let last=Date.now();
  const check=()=>{const now=Date.now();if(document.visibilityState==='visible'&&now-last>=interval){last=now;latest.current();}};
  const timer=setInterval(check,interval);
  document.addEventListener('visibilitychange',check);
  return()=>{clearInterval(timer);document.removeEventListener('visibilitychange',check);};
 },[interval]);
}
