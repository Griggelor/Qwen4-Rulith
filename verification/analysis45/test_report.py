from report import summarize
case=['some private text',
      'Q4R_SEARCH45 calls=6 us=4 skipped=1 skip=1 counter=0 consensus=0 restores=0',
      'Q4R_ROUTE45 source=0 requested=0 rounds=4 offered=0 kept=0 emitted=4 us=80',
      'Q4R_ROUTE45 source=3 requested=2 rounds=1 offered=2 kept=1 emitted=2 us=30',
      'Q4R_DISTANCE45 bin=1 rounds=1 offered=2 kept=1 us=30',
      'Q4R_ROUTE45 source=6 requested=1 rounds=1 offered=1 kept=1 emitted=2 us=50']
s=summarize(case)
assert 'private' not in str(s)
assert s['measured_cycles']['us_per_output_token']==20
assert s['exact_copy_distance']['513-2048']['accepted_fraction']==.5
assert s['by_source_width'][-1]['round_share']==1/6
assert s['by_source_width'][0]['accepted_fraction'] is None
for bad in ('source=9','requested=8','kept=7','us=0'):
    try:
        summarize([case[-1]+' '+bad])
    except ValueError: pass
    else: raise AssertionError(bad)
print('PASS report aggregation and invalid values')
