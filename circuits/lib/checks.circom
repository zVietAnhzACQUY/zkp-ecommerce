pragma circom 2.2.2;
include "../../node_modules/circomlib/circuits/poseidon.circom";
include "../../node_modules/circomlib/circuits/comparators.circom";
include "domains.circom";
template NonZero() { signal input x; component z=IsZero(); z.in <== x; z.out === 0; }
template Bounded(n,max) { signal input x; component bits=Num2Bits(n); bits.in <== x; component limit=LessEqThan(n); limit.in[0] <== x; limit.in[1] <== max; limit.out === 1; }
template LE(n) { signal input a; signal input b; component c=LessEqThan(n); c.in[0]<==a; c.in[1]<==b; c.out===1; }
