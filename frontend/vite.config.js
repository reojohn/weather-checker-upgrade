import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('.',import.meta.url));
const proxy={'/api':{target:'http://127.0.0.1:8000',changeOrigin:true}};
const headers={'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'strict-origin-when-cross-origin'};
export default defineConfig({plugins:[react()],server:{host:'127.0.0.1',port:5173,strictPort:true,proxy,headers,fs:{strict:true,allow:[root]}},preview:{host:'127.0.0.1',port:5173,strictPort:true,proxy,headers}});
