// Index positions in the task, not M-RoPE coordinates. No file paths or text.
struct q4r_media70 {
    bool active=false, supported=false, ready=false;
    size_t entries=0, prefix=0, fresh=0, last=0;
    unsigned mask=0, prior=0;
    bool content() const { return mask || prior || prefix || fresh; }
    template<class Tokens> void bind(const Tokens &input,size_t cached,unsigned retained) {
        ready=false; entries=input.size(); prefix=fresh=last=0;
        mask=input.media55(entries); prior=retained;
        if(cached>entries) return;
        for(size_t j=0;j<entries;++j) if(input[j]<0) {
            if(input[j]!=LLAMA_TOKEN_NULL) return;
            if(j<cached) ++prefix; else ++fresh;
            last=j+1;
        }
        // Deserialized media may have unknown type. Never infer plain text
        // from the absence of a live image object.
        ready=bool(mask)==bool(prefix+fresh) && bool(prior)==bool(prefix) &&
            !(mask&~unsigned(q4r55::image)) && !(prior&~unsigned(q4r55::image));
    }
    template<class Tokens> bool tail(const Tokens &prompt,size_t start) const {
        return active && ready && start>=last && start<entries &&
            start==prompt.size() && prompt.media55(start)==mask &&
            prompt.pos_next()==int64_t(start);
    }
    bool observe() const {
        // Begin a new sequence of generated text only after the final media
        // boundary and at least one following text token. Never capture input.
        return active && ready && (!last || entries>last);
    }
};
