import React from 'react';
import {createRoot} from 'react-dom/client';
import App from './App.jsx';
import './styles.css';
import './responsive.css';
createRoot(document.getElementById('root')).render(<React.StrictMode><App/></React.StrictMode>);

if('serviceWorker' in navigator){
 if(import.meta.env.PROD){window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js',{updateViaCache:'none'}).catch(()=>{}));}
 else{navigator.serviceWorker.getRegistrations().then(rs=>Promise.all(rs.filter(r=>[r.active,r.waiting,r.installing].some(w=>w&&new URL(w.scriptURL).pathname==='/sw.js')).map(r=>r.unregister()))).catch(()=>{});}
}
