import {useVisibleRefresh} from './useVisibleRefresh.js';
import {useEffect,useMemo,useState} from 'react';
import {makeSnapshot,requestRecommendations} from '../recommendations.js';

// One request owner for both the detailed recommendations and compact snapshot.
export function useRecommendations(locationKey,data,air,official){
 const [attempt,setAttempt]=useState(0),[tick,setTick]=useState(0),[response,setResponse]=useState(null);
 useVisibleRefresh(()=>setTick(x=>x+1),300000);
 const snapshot=useMemo(()=>makeSnapshot(data,air,official),[data,air,official?.status,official?.items,official?.fallback,tick,attempt,locationKey]);
 const body=snapshot?JSON.stringify(snapshot):'';
 const key=body?JSON.stringify([locationKey,attempt,body]):'';
 useEffect(()=>{if(!key)return;const c=new AbortController();requestRecommendations(JSON.parse(body),c.signal).then(value=>{if(!c.signal.aborted)setResponse({key,value});}).catch(e=>{if(!c.signal.aborted)setResponse({key,error:e.message});});return()=>c.abort();},[key,body]);
 return {snapshot,result:response?.key===key?response.value:null,error:response?.key===key?response.error:null,retry:()=>setAttempt(x=>x+1)};
}
