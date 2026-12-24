import re,sys
name=sys.argv[2]
for l in open(sys.argv[1]):
    m=re.match(r'draw (\d+): .*?LIST (\w+) (.*)',l)
    if not m: continue
    head,*cs=m[3].split('|'); R,C,read,again,g,rt=map(int,head.split()); cs=[list(map(int,c.split())) for c in cs]
    waits=[(c[3]-c[2] if c[3] else R-c[2]) for c in cs]; pause=max(c[5] for c in cs)
    lost=sum(c[7]==0 or (c[6]<c[1] and not c[8]) for c in cs)
    writes=sum(c[6] for c in cs); prompts=sum(c[0] for c in cs); ends=sum(c[1] for c in cs)
    print('ROW',name,m[1],m[2],len(cs),lost,pause,max(waits),sorted(waits)[len(waits)//2],R,C,read,again,g,rt,prompts,ends,writes,max(c[0] for c in cs),max(c[1] for c in cs),sep='\t')
