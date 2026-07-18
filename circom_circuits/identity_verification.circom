pragma circom 2.0.0;

// Identity verification circuit
template IdentityVerification() {
    signal input private_id;
    signal input nonce;
    signal input identity_commitment;

    signal id_squared;
    signal computed;

    // private_id * private_id
    id_squared <== private_id * private_id;

    // id_squared + nonce
    computed <== id_squared + nonce;

    // enforce commitment match
    identity_commitment === computed;
}

component main {public [identity_commitment]} = IdentityVerification();
