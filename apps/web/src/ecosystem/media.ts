import type {Row} from '../product/api';
const originals:Record<string,string>={'ceramics.svg':'ceramics','diffuser.svg':'diffuser','linen.svg':'linen','tea.svg':'tea','care.svg':'care','basket.svg':'basket','lamp.svg':'lamp','desk.svg':'desk','bottle.svg':'bottle','tote.svg':'tote','journal.svg':'journal','chair.svg':'chair'};
// Presentation-only aliases. A custom catalog image and historical data remain untouched.
export function productImage(p:Row){const key=originals[String(p.image).replace('/products/','')];return key?'/media/catalog/'+key+'.jpg':p.image??'/products/fallback.svg';}
export const heroImage=(slug:string)=>'/media/catalog/'+(slug==='partner'?'lumi-hero':'abc-hero')+'.jpg';
