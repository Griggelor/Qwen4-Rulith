// An incomplete projection set owns no slots. It may write only into the
// empty prefix of list zero, on the same backend as the immediate consumer.
struct q4r_seed31 {
    int32_t layer_id=-1;
    unsigned mask=0;
    std::vector<int32_t> chosen, vacant;

    void clear() { layer_id=-1; mask=0; chosen.clear(); vacant.clear(); }

    bool valid(const moe_cache_lru & l, int il) const {
        if (layer_id!=il || il<0 || size_t(il)>=l.slot_map.size() ||
            chosen.empty() || !l.slot_map[il] || chosen.size()!=vacant.size()) return false;
        int s=l.head[0];
        for (size_t i=0;i<chosen.size();++i) {
            if (s<0 || s!=vacant[i] || l.key_of[s]!=-1 || l.slot_map[il][chosen[i]]!=l.empty) return false;
            s=l.next[s];
        }
        return true;
    }

    bool prepare(const moe_cache_lru & l, int il, int n_layers, int ip, const std::vector<int> & hits) {
        if (il<0 || size_t(il)>=l.slot_map.size() || !l.slot_map[il] || n_layers<=0 ||
            ip<0 || ip>=3 || int(hits.size())!=l.n_expert) { clear(); return false; }
        if (valid(l,il) && !(mask & (1u<<ip))) {
            for (int e:chosen) if (!hits[e]) { clear(); return false; }
            return true;
        }
        clear();
        // Keep 1/16 of the group for decode. Never evict or refresh a live key.
        const int cap=l.n_slots-l.n_slots/16;
        int budget=std::min(cap/n_layers,cap-l.n_filled);
        for (int e=0;e<l.n_expert;++e) if (l.slot_map[il][e]<l.n_slots) --budget;
        if (budget<=0) return false;
        // Score short contiguous blocks to avoid turning the next SSD pass
        // into hundreds of isolated reads. No unselected row is copied.
        std::vector<std::pair<int,int>> ranked;
        for (int b=0;b<l.n_expert;b+=8) {
            int score=0;
            for (int e=b;e<std::min(l.n_expert,b+8);++e) {
                if (l.slot_map[il][e]==l.empty) score+=hits[e];
            }
            if (score) ranked.emplace_back(-score,b);
        }
        std::sort(ranked.begin(),ranked.end());
        int s=l.head[0];
        for (const auto & block:ranked) {
            for (int e=block.second;e<std::min(l.n_expert,block.second+8);++e) {
                if (!hits[e] || l.slot_map[il][e]!=l.empty) continue;
                if (budget<=0 || s<0 || l.key_of[s]!=-1) break;
                vacant.push_back(s);
                chosen.push_back(e);
                s=l.next[s];
                --budget;
            }
            if (budget<=0 || s<0 || l.key_of[s]!=-1) break;
        }
        std::sort(chosen.begin(),chosen.end());
        layer_id=il;
        return !chosen.empty();
    }
    template<class Copy>
    bool stage(moe_cache_lru & l, int il, int ip, Copy copy) {
        if (ip<0 || ip>=3 || (mask & (1u<<ip)) || !valid(l,il)) { clear(); return false; }
        for (size_t i=0;i<chosen.size();) {
            size_t j=i+1;
            while (j<chosen.size() && chosen[j]==chosen[j-1]+1 && vacant[j]==vacant[j-1]+1) ++j;
            if (!copy(chosen[i],vacant[i],int(j-i))) { clear(); return false; }
            i=j;
        }
        mask|=1u<<ip;
        if (mask!=7 || !valid(l,il)) return false;
        for (size_t i=0;i<chosen.size();++i) {
            const int s=vacant[i], e=chosen[i], key=l.make_key(il,e);
            l.key_of[s]=key;
            l.slot_map[il][e]=s;
            l.use(il,key);
            l.move(s,l.class_of(key));
            ++l.n_filled;
        }
        clear();
        return true;
    }
};
