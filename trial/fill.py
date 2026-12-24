import json,sys
d=json.load(open(sys.argv[1])); p=d["parameters"]
want=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
def value(n): return want.get(n,p[n].get("default"))
def holds(w): return all(value(k) in v and counts(k) for k,v in w.items())
def counts(n): return holds(p[n].get("when",{}))
def fill(t,here=""):
    while "{" in t:
        i=t.index("{"); j=t.index("}"); n=t[i+1:j]
        if n=="here": r=here
        elif p[n]["kind"]=="str": r=fill(p[n]["terms"][value(n)], fill_today(n) if value(n)!=p[n]["default"] else "")
        else: r=str(value(n))
        t=t[:i]+r+t[j+1:]
    return t
def fill_today(n): return fill(p[n]["terms"][p[n]["default"]])
print("(log"," ".join(fill(s["step"]) for s in d["template"] if holds(s.get("when",{}))),")")
