import {useEffect,useState} from 'react';

// Display deadlines locally; the API remains authoritative for acceptance.
export function useClock(){
 const [now,setNow]=useState(()=>Date.now()/1000);
 useEffect(()=>{const update=()=>setNow(Date.now()/1000);const timer=window.setInterval(update,1000);window.addEventListener('focus',update);return()=>{clearInterval(timer);window.removeEventListener('focus',update);};},[]);
 return now;
}
