import React from 'react';
import {useSession,AuthScreen,Loading} from '../../web/src/ecosystem/session';
import {BusinessSpace} from '../../web/src/product/BusinessSpace';
export default function App(){const {user,ready}=useSession();if(!ready)return <Loading/>;if(!user||location.pathname==='/login')return <AuthScreen title="Business Partner"/>;return <BusinessSpace user={user}/>;}
