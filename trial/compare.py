import json,sys
a,b=(json.load(open(f)) for f in sys.argv[1:])
n=0
def diff(x,y,at=""):
    global n
    if isinstance(x,dict) and isinstance(y,dict):
        for k in list(dict.fromkeys([*x,*y])):
            if k not in x or k not in y: n+=1; n<30 and print("  only in",("new","old")[k in x],at+"|"+k, str(x.get(k,y.get(k)))[:150])
            else: diff(x[k],y[k],at+"|"+k)
        if [k for k in x if k in y]!=[k for k in y if k in x]: n+=1; print("  order",at)
    elif x!=y: n+=1; n<30 and print("  ",at,str(x)[:200],"->",str(y)[:200])
diff(a,b); print(n,"differences")
