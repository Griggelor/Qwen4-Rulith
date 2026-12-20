from trio import inspect,prompts
log='Q4R_DUAL_OWNER contexts=2 drivers=2 Q4R_FLASH45 admitted=1 Q4R_DUAL52 active=1 copy_cap=7\n'
def row(s,w,k):
    return f'Q4R_ROUTE45 source={s} requested={w} rounds=1 offered={w} kept={k} emitted={k+1} us=1\n'
base=log+row(1,2,1)+row(2,3,2)
assert len(prompts())==7
assert inspect(base+row(3,3,2),False)['copy_widths']==[3]
assert inspect(base+row(3,7,5),True)['copy_widths']==[7]
for broken,wide in ((base,True),(base+row(3,7,7),True),(base+row(3,7,8),True),(base+row(3,7,4),False),
                    (base+row(3,5,3),True),(base+row(3,7,3)+row(1,4,0),True),(log+row(3,7,2),True)):
    try: inspect(broken,wide)
    except ValueError: continue
    raise AssertionError('accepted invalid result')
print('PASS dual result parser, 2 positive, 7 negative controls')
