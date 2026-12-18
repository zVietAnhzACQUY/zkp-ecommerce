pragma circom 2.2.2;
include "lib/checks.circom";
template Loyalty() {
 signal input s; signal input spending; signal input r_L;
 signal input U; signal input C_L; signal input m_L; signal input minimum_spending; signal input q;
 signal output B;
 component ns=NonZero(); ns.x<==s; component nr=NonZero(); nr.x<==r_L;
 component amount=Bounded(48,100000000000000); amount.x<==spending;
 component threshold=Bounded(48,100000000000000); threshold.x<==minimum_spending;
 component eligible=LE(48); eligible.a<==minimum_spending; eligible.b<==spending;
 component holder=Poseidon(2); holder.inputs[0]<==D_holder(); holder.inputs[1]<==s; holder.out===U;
 component commitment=Poseidon(5); commitment.inputs[0]<==D_loyalty(); commitment.inputs[1]<==U; commitment.inputs[2]<==spending; commitment.inputs[3]<==r_L; commitment.inputs[4]<==m_L; commitment.out===C_L;
 component binding=Poseidon(3); binding.inputs[0]<==D_presentation(); binding.inputs[1]<==s; binding.inputs[2]<==q; B<==binding.out;
}
component main {public [U,C_L,m_L,minimum_spending,q]} = Loyalty();
