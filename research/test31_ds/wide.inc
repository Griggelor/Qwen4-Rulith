                // Increase the logical cap only if the caller did not supply it.
                const bool fixed_batch=bool(value(args,{L"-b",L"--batch-size"})) || bool(env(L"LLAMA_ARG_BATCH"));
                const unsigned slots=number(option({L"--parallel",L"-np"},L"LLAMA_ARG_N_PARALLEL",L"1"),0);
                if (slots==1 && env(L"Q4R_DS31").value_or(L"1")==L"1") {
                    for (unsigned w:{8192u,4096u}) {
                        if (ctx<w || (fixed_batch && p.batch<w) ||
                            p.free_mib<(w==8192 ? 108u : 100u)*1024u ||
                            budget(p.free_mib,ctx,false,vision,p.fit_mib,w)<64u*1024u) continue;
                        if (!fixed_batch) {
                            // Let the existing DS41 pruning plan span consecutive physical blocks.
                            p.batch=std::min(ctx,16384u);
                            append(L"--batch-size",std::to_wstring(p.batch));
                        }
                        p.ubatch=w;
                        break;
                    }
                }
                append(L"--ubatch-size",std::to_wstring(p.ubatch));
