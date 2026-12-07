import React,{lazy,Suspense} from 'react';
import {createRoot} from 'react-dom/client';
import Landing from './Landing.jsx';
const App=lazy(()=>import('./App.jsx'));
import './styles.css';
import './responsive.css';
const isDashboard=/^\/dashboard\/?$/.test(window.location.pathname);
if(isDashboard)document.title='Weather Checker | Dashboard';
createRoot(document.getElementById('root')).render(<React.StrictMode>{isDashboard?<Suspense fallback={<div className="dashboard-loading" role="status">Opening Weather Checker…</div>}><App/></Suspense>:<Landing/>}</React.StrictMode>);

if('serviceWorker' in navigator){
 if(import.meta.env.PROD){window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js',{updateViaCache:'none'}).catch(()=>{}));}
 else{navigator.serviceWorker.getRegistrations().then(rs=>Promise.all(rs.filter(r=>[r.active,r.waiting,r.installing].some(w=>w&&new URL(w.scriptURL).pathname==='/sw.js')).map(r=>r.unregister()))).catch(()=>{});}
}
