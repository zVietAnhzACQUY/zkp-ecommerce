import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import {fileURLToPath} from 'node:url';
export default defineConfig({root:fileURLToPath(new URL('.',import.meta.url)),plugins:[react(),tailwindcss()],resolve:{alias:{'@zk/poseidon':fileURLToPath(new URL('../../node_modules/circomlibjs/src/poseidon_wasm.js',import.meta.url))}},optimizeDeps:{include:['snarkjs','@zk/poseidon','canonicalize','idb','react','react-dom/client']},server:{host:'127.0.0.1',port:5179,strictPort:true,proxy:{'/api':process.env.API_TARGET??'http://127.0.0.1:8019'}},preview:{host:'127.0.0.1',port:5179,strictPort:true,proxy:{'/api':process.env.API_TARGET??'http://127.0.0.1:8019'}},build:{outDir:'dist',emptyOutDir:true},worker:{format:'es'}});
