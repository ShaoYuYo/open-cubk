"""Recompute Open Cubk's rank comparison. Standard Python 3.10+, no network."""
from pathlib import Path
from statistics import mean
import argparse,random,json,re,itertools
root=Path(__file__).resolve().parents[1]
def read(p):return p.read_text(encoding='utf-8-sig').strip()
def parse(p):return json.loads(read(p))
def score(d):
    corpus=parse(d/'rows.json')
    assert len(corpus)==20
    evidence=[]
    for judge,seed in enumerate([42718,12981,251602],1):
        order=parse(d/f'key-{judge}.json')
        ballots=read(d/f'judge-{judge}.txt').splitlines()
        assert len(order)==len(ballots)==len(corpus)
        rnd=random.Random(seed)
        for i,(v,key,line) in enumerate(zip(corpus,order,ballots)):
            expected=[0,1,2];rnd.shuffle(expected)
            assert expected==key
            n,letters,comment=line.split(maxsplit=2)
            assert int(n)==i+1 and sorted(letters)==list('ABC')
            choices=[key['ABC'.index(c)] for c in letters]
            groups={}
            for j,t in enumerate(v):
                groups.setdefault(re.sub(r'[\s\u200b]+','',t.translate(str.maketrans('「」“”','""""'))),[]).append(j)
            ranks=[0]*3
            first=[0]*3
            for dup in groups.values():
                pos=[choices.index(k)+1 for k in dup]
                for k in dup:
                    ranks[k]=mean(pos);first[k]=int(1 in pos)/len(dup)
            assert sum(ranks)==6 and abs(sum(first)-1)<1e-9
            evidence.append(dict(question=i+1,judge=judge,order=choices,ranks=ranks,first=first,comment=comment))
    def group(lo,hi,judge=None):
        ballot=[x for x in evidence if lo<=x['question']<=hi and (not judge or judge==x['judge'])]
        rank=[round(mean(x['ranks'][j]for x in ballot),4) for j in range(3)]
        first=[sum(x['first'][j]for x in ballot)for j in range(3)]
        return dict(n=len(ballot),rank=rank,first=first)
    def comparisons(a,b):
        byq=[];wins=0;losses=0
        for i in range(1,len(corpus)+1):
            vals=[r['ranks'][a]-r['ranks'][b]for r in evidence if r['question']==i]
            byq.append(mean(vals))
            if sum(d<0 for d in vals)>=2:wins+=1
            if sum(d>0 for d in vals)>=2:losses+=1
        rnd=random.Random(120531)
        samples=sorted((sum(rnd.choices(byq[:12],k=12))+sum(rnd.choices(byq[12:],k=8)))/20 for _ in range(10000))
        return dict(meanGap=round(mean(byq),4),interval=[round(samples[i],4)for i in (249,9749)],wins=wins,losses=losses,undecided=20-wins-losses,close=abs(mean(byq))<=.25)
    return dict(names=['source','baseline','candidate'],combined=group(1,20),prose=group(1,12),replies=group(13,20),byJudge=[group(1,20,n)for n in range(1,4)],newVsSource=comparisons(2,0),newVsBaseline=comparisons(2,1),ballots=evidence)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path,default=root/'evidence/round-3',nargs='?');p.add_argument('--write',action='store_true')
    args=p.parse_args();result=score(args.folder)
    if args.write:(args.folder/'results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n','utf8',newline='\n')
    elif (args.folder/'results.json').exists():assert result==parse(args.folder/'results.json')
    print(json.dumps({k:v for k,v in result.items()if k!='ballots'},ensure_ascii=False,indent=2))