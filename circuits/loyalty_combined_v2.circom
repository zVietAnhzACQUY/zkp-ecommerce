pragma circom 2.2.2;
include "lib/checks.circom";
include "lib/domains_v2.circom";
template LoyaltyCombinedV2(){
 signal input s; signal input spending; signal input completed; signal input cancelled; signal input total; signal input r_L;
 signal input U; signal input C_L; signal input m_L; signal input minimum_spending; signal input minimum_completed_orders; signal input maximum_cancellation_bps; signal input q;
 signal output B;
 component ns=NonZero();ns.x<==s;component nr=NonZero();nr.x<==r_L;
 component money=Bounded(48,100000000000000);money.x<==spending;
 component threshold=Bounded(48,100000000000000);threshold.x<==minimum_spending;
 signal counts[4];counts[0]<==completed;counts[1]<==cancelled;counts[2]<==total;counts[3]<==minimum_completed_orders;
 component bits[4];for(var i=0;i<4;i++){bits[i]=Bounded(32,1000000000);bits[i].x<==counts[i];}
 component bps=Bounded(14,10000);bps.x<==maximum_cancellation_bps;
 component checks[4];for(var i=0;i<4;i++){checks[i]=LE(48);}
 checks[0].a<==minimum_spending;checks[0].b<==spending;
 checks[1].a<==minimum_completed_orders;checks[1].b<==completed;
 checks[2].a<==1;checks[2].b<==total;
 checks[3].a<==completed+cancelled;checks[3].b<==total;
 signal lhs;signal rhs;lhs<==10000*cancelled;rhs<==maximum_cancellation_bps*total;
 component lb=Num2Bits(48);lb.in<==lhs;component rb=Num2Bits(48);rb.in<==rhs;
 component ratio=LE(48);ratio.a<==lhs;ratio.b<==rhs;
 component holder=Poseidon(2);holder.inputs[0]<==D_holder();holder.inputs[1]<==s;holder.out===U;
 component commitment=Poseidon(8);commitment.inputs[0]<==D_loyalty_v2();commitment.inputs[1]<==U;commitment.inputs[2]<==spending;commitment.inputs[3]<==completed;commitment.inputs[4]<==cancelled;commitment.inputs[5]<==total;commitment.inputs[6]<==r_L;commitment.inputs[7]<==m_L;commitment.out===C_L;
 component binding=Poseidon(3);binding.inputs[0]<==D_presentation();binding.inputs[1]<==s;binding.inputs[2]<==q;B<==binding.out;
}
component main {public [U,C_L,m_L,minimum_spending,minimum_completed_orders,maximum_cancellation_bps,q]}=LoyaltyCombinedV2();
