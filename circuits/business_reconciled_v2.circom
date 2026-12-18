pragma circom 2.2.2;
include "lib/checks.circom";
include "lib/domains_v2.circom";
template Business() {
 signal input s; signal input t; signal input c; signal input h; signal input h_o; signal input d; signal input r_M; signal input r_G;
 signal input U; signal input C_M; signal input C_G; signal input m_M; signal input m_G;
 signal input delivery_min_bps; signal input cancel_max_bps; signal input min_total; signal input min_shipped; signal input q;
 signal output B;
 component ns=NonZero(); ns.x<==s; component nm=NonZero(); nm.x<==r_M; component ng=NonZero(); ng.x<==r_G;
 h_o===h;
 component bounded[7]; signal counts[7]; counts[0]<==t; counts[1]<==c; counts[2]<==h; counts[3]<==d; counts[4]<==min_total; counts[5]<==min_shipped;counts[6]<==h_o;
 for(var i=0;i<7;i++){bounded[i]=Bounded(32,1000000000);bounded[i].x<==counts[i];}
 component db=Bounded(14,10000); db.x<==delivery_min_bps; component cb=Bounded(14,10000); cb.x<==cancel_max_bps;
 component checks[8]; for(var i=0;i<8;i++){checks[i]=LE(34);}
 checks[0].a<==1;checks[0].b<==t; checks[1].a<==1;checks[1].b<==h;
 checks[2].a<==d;checks[2].b<==h; checks[3].a<==h;checks[3].b<==t;
 checks[4].a<==c;checks[4].b<==t; checks[5].a<==c+h;checks[5].b<==t;
 checks[6].a<==min_total;checks[6].b<==t; checks[7].a<==min_shipped;checks[7].b<==h;
 signal products[4];products[0]<==10000*d;products[1]<==delivery_min_bps*h;products[2]<==10000*c;products[3]<==cancel_max_bps*t;
 component productBits[4];for(var i=0;i<4;i++){productBits[i]=Num2Bits(48);productBits[i].in<==products[i];}
 component delivery=LE(48);delivery.a<==products[1];delivery.b<==products[0]; component cancel=LE(48);cancel.a<==products[2];cancel.b<==products[3];
 component holder=Poseidon(2);holder.inputs[0]<==D_holder();holder.inputs[1]<==s;holder.out===U;
 component market=Poseidon(7);market.inputs[0]<==D_marketplace_v2();market.inputs[1]<==U;market.inputs[2]<==t;market.inputs[3]<==c;market.inputs[4]<==h_o;market.inputs[5]<==r_M;market.inputs[6]<==m_M;market.out===C_M;
 component logistics=Poseidon(6);logistics.inputs[0]<==D_logistics_v2();logistics.inputs[1]<==U;logistics.inputs[2]<==h;logistics.inputs[3]<==d;logistics.inputs[4]<==r_G;logistics.inputs[5]<==m_G;logistics.out===C_G;
 component binding=Poseidon(3);binding.inputs[0]<==D_presentation();binding.inputs[1]<==s;binding.inputs[2]<==q;B<==binding.out;
}
component main {public [U,C_M,C_G,m_M,m_G,delivery_min_bps,cancel_max_bps,min_total,min_shipped,q]} = Business();
