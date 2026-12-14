

pragma circom 2.0.0;
include "../node_modules/circomlib/circuits/poseidon.circom";

template IdentityVerification() {
    signal input private_id;
    signal input nonce;
    signal input identity_commitment;

    component id_hash = Poseidon(2);
    id_hash.inputs[0] <== private_id;
    id_hash.inputs[1] <== nonce;

    identity_commitment === id_hash.out;
}

component main {public [identity_commitment]} = IdentityVerification();
