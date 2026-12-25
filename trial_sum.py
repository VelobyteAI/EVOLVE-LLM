import re,sys,collections
name=sys.argv[1]; t=open('crowd.txt').read().splitlines(); says=collections.Counter(); nums=collections.defaultdict(list); longest=collections.defaultdict(list); again=collections.defaultdict(list); first=collections.defaultdict(list)
for l in t:
    l=re.sub(r'^draw \d+: ','',l)
    m=re.match(r'Number\. (.*?): messages (\d+) entries (\d+) held (\d+) gave (\d+) ahead (\d+) both (\d+)',l)
    if m: nums[m[1]].append([int(x) for x in m.groups()[1:]]); continue
    m=re.match(r'Number\. (.*?): the longest stand, in calls: (\d+)',l)
    if m: longest[m[1]].append(int(m[2])); continue
    m=re.match(r'Number\. (.*?): read again (\d+) of (\d+)',l)
    if m: again[m[1]].append((int(m[2]),int(m[3]))); continue
    m=re.match(r'Number\. (.*?): first token mean (\d+) longest (\d+) rounds (\d+)',l)
    if m: first[m[1]].append([int(x) for x in m.groups()[1:]]); continue
    if re.match(r'(Stop|Remark)\.',l): says[l]+=1
print('CROWD',name)
for l,n in says.most_common(): print('CROWD  ',n,l)
for k,v in nums.items():
    a=[sum(c)/len(v) for c in zip(*v)]; print('CROWD   %s: %d messages, %.1f entries each, %d held, %.0f%% gave back, %.0f%% sent ahead, %.0f%% both; longest stand %s; read again %s of %s tokens or prompts'%(k,a[0],a[1]/a[0],a[2],100*a[3]/a[0],100*a[4]/a[0],100*a[5]/a[0],max(longest.get(k,[0])),sum(x[0] for x in again[k])/len(again[k]),sum(x[1] for x in again[k])/len(again[k])))
    f=first[k]; print('CROWD      first token: mean %.0f, longest %.0f on average and %d at most; whole game %.0f rounds; draws %d'%(sum(x[0] for x in f)/len(f),sum(x[1] for x in f)/len(f),max(x[1] for x in f),sum(x[2] for x in f)/len(f),len(f)))
