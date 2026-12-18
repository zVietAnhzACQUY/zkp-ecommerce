// Display identity only; protocol IDs and issued records remain unchanged.
export const PARTNER_BRAND='Lumi Home';
export function organizationDisplayName(id:string,original:string){return id==='store'?PARTNER_BRAND:original;}
