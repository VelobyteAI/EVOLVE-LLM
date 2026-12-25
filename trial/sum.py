import re,sys
n={};stops={};remarks={};draws=set()
for l in open(sys.argv[1]):
    m=re.match(r'draw (\d+): (.*)',l)
    if not m: continue
    d,x=int(m[1]),m[2]; draws.add(d)
    if x.startswith('LIST'):
        f=x.split(); n.setdefault(f[1],[]).append(list(map(int,f[2:])))
    elif x.startswith('Remark'): remarks[x]=remarks.get(x,0)+1
    elif not x.startswith(('Fine','Over')): stops.setdefault(x,[]).append(d)
print('  draws',len(draws),'| stops',stops or 'none','| remarks',remarks or 'none')
s=sorted(v[0] for v in n.pop('sum')); print('  sum mean %.0f middle %d most %d'%(sum(s)/len(s),s[len(s)//2],s[-1]))
for k,v in n.items():
    c=list(zip(*v)); print('  %-7s pause most %d | wait mean %.0f most %d | rounds mean %.0f | calls mean %.0f | prompt tokens %.0f | again %.0f | hit %.1f given up %.1f'%(k,max(c[0]),sum(c[1])/len(v),max(c[1]),*(sum(c[i])/len(v) for i in range(2,8))))
