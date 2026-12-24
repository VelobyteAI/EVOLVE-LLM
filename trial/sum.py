import re,sys,statistics as st
rows={}
for l in open(sys.argv[1]):
    m=re.match(r'draw (\d+): LIST (\w+) (.*)',l)
    if not m: print('  ',l.strip()[:200]); continue
    head,*cs=m[3].split('|'); R,C,read,again,g,rt=map(int,head.split()); cs=[list(map(int,c.split())) for c in cs]
    lost=[i for i,c in enumerate(cs) if c[7]==0 or (c[6]<c[1] and not c[8])]
    pause=sorted(c[5] for c in cs); wait=sorted(c[3]-c[2] for c in cs if c[3])
    writes=sum(c[6] for c in cs); prompts=sum(c[0] for c in cs)
    extra=''
    if m[2] in('turn','crowd'):
        half=len(cs)//2; need=sum(c[0] for c in cs[:half])+sum(cs[i+half][0]-cs[i][0]-cs[i][1] for i in range(half)); extra=f' least to read {need}'
        w2=sorted(c[3]-c[2] for c in cs[half:]); extra+=f', second turn waits mid {st.median(w2):.0f} most {w2[-1]}'
    if m[2]=='common': extra=f' least to read {6*200+prompts-200*len(cs)}'
    rows.setdefault(m[2],[]).append(f"draw {m[1]}: lost {len(lost)}/{len(cs)}, pause in calls mid {st.median(pause):.0f} next {(pause[-2] if len(pause)>1 else 0)} most {pause[-1]}, first answer after rounds mid {st.median(wait):.0f} most {wait[-1]}, rounds {R}, calls {C}, read beyond replies {read-writes} of prompts {prompts}{extra}, again {again}, guesses {g} right {rt}")
for k,v in rows.items():
    print(' --',k); [print('    ',x) for x in v]
