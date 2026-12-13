#pragma once
// Separate opt-in: never turn on the text-only profile or history shortcut.
constexpr bool q4r_vision_adapt_admit(bool vision,bool family,bool embedded,
        bool pure,bool one_slot,bool gpu,bool no_synth,bool no_probabilistic,
        bool existing_adapt,int cap,int master,int feature,int requested) {
    return vision&&family&&embedded&&pure&&one_slot&&gpu&&no_synth&&
        no_probabilistic&&existing_adapt&&cap>=2&&(master==-1||master==1)&&
        (feature==-1||feature==1)&&requested==1;
}
constexpr bool q4r_vision_adapt_request(float temp,bool spec_sampling) {
    return temp==0.0f&&!spec_sampling;
}
