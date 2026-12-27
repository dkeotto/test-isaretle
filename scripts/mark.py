"""Apply a checked question plan to a PDF. All coordinates are native PDF points."""
import argparse, json, random, math
from pathlib import Path
from collections import Counter
import numpy as np
import pypdf as pdf
from pypdf.generic import (NameObject as N, ArrayObject as Arr, DictionaryObject as Dict,
 FloatObject as F, NumberObject as I, DecodedStreamObject, TextStringObject as Str)

PROFILE=json.loads(Path(__file__).with_name('strokes.json').read_text('utf8'))

def require(condition,message):
    if not condition: raise ValueError(message)

def scan(file,pages):
    import pypdfium2 as pdfium
    import re
    doc=pdfium.PdfDocument(file)
    for num in pages:
        page=doc[num-1]
        tp=page.get_textpage()
        text=tp.get_text_range()
        if len(text)!=tp.count_chars():
            text=''.join(chr(pdfium.raw.FPDFText_GetUnicode(tp,i)) for i in range(tp.count_chars()))
        labels=[]
        for m in re.finditer(r'(?<!\w)([A-E][.)]|\d{1,3}[.)])(?=\s|[A-Z])',text):
            l,b,r,t=tp.get_charbox(m.start())
            labels.append([m[0],round((l+r)/2,2),round((b+t)/2,2)])
        print(json.dumps(dict(page=num,size=page.get_size(),labels=labels,text=text),ensure_ascii=False))

def plan_errors(items,count,seed):
    ids={q['id'] for q in items}
    require(len(ids)==len(items) and items,'Missing questions or duplicate IDs')
    require(isinstance(count,int) and 0<=count<=len(items),'Invalid mistake count')
    chosen=set()
    pool=[]
    for q in items:
        opts=q['labels']
        require(isinstance(q['id'],str) and q['id'] and 2<=len(opts)<=5 and set(opts)==set('ABCDE'[:len(opts)]) and q['key'] in opts,q['id'])
        if q.get('distractor'):
            require(q['distractor'] in opts and q['distractor']!=q['key'] and q.get('difficulty') in (1,2,3,4,5),q['id'])
            if q.get('keep_error'): chosen.add(q['id'])
            else:pool.append(q)
        else:require(not q.get('keep_error'),q['id'])
    require(len(chosen)<=count<=len(chosen)+len(pool),'Review enough plausible distractors and locked errors')
    rng=random.Random(str(seed))
    jitter={q['id']:rng.random()*.65 for q in pool}
    sections=Counter(q.get('test',q['page']) for q in items if q['id'] in chosen)
    pages=Counter(q['page'] for q in items if q['id'] in chosen)
    while len(chosen)<count:
        def score(q):
            return q['difficulty']+jitter[q['id']]-.58*sections[q.get('test',q['page'])]-1.1*pages[q['page']]
        q=max(pool,key=score)
        pool.remove(q)
        chosen.add(q['id'])
        sections[q.get('test',q['page'])]+=1
        pages[q['page']]+=1
    return chosen

def obj(**kw):return Dict({N('/'+k):v for k,v in kw.items()})
def nums(a):return Arr([F(round(float(x),3)) for x in a])

def add(writer,page,paths,tag,blue,weight,avoid):
    color=[.627451,.77647,.99608] if blue else [0,0,0]
    alpha=.49804 if blue else 1
    pts=np.vstack(paths)
    l,b=pts.min(axis=0)-weight*.75-1
    r,t=pts.max(axis=0)+weight*.75+1
    box=page.cropbox
    require(box.left<=l<r<=box.right and box.bottom<=b<t<=box.top,'Out of bounds '+tag)
    for x1,y1,x2,y2 in avoid:
        require(r<x1 or l>x2 or b<y1 or t<y2,'Protected area '+tag)
    rect=nums([l,b,r,t])
    gs=obj(Type=N('/ExtGState'),CA=F(alpha),ca=F(alpha),BM=N('/Multiply' if blue else '/Normal'))
    ap=DecodedStreamObject()
    ap.update(obj(Type=N('/XObject'),Subtype=N('/Form'),FormType=I(1),BBox=rect,Resources=obj(ExtGState=obj(GS=gs))))
    st='q\n/GS gs\n'+' '.join(map(str,color))+f' RG\n1 J 1 j {weight:.3f} w\n'
    for p in paths:
        st+=''.join(f'{x:.3f} {y:.3f} '+('l' if i else 'm')+'\n' for i,(x,y) in enumerate(p))
    ap.set_data((st+'S\nQ\n').encode('ascii'))
    annot=obj(Type=N('/Annot'),Subtype=N('/Ink'),Rect=rect,BS=obj(W=F(weight),S=N('/S')),
              C=nums(color),CA=F(alpha),F=I(4),NM=Str(tag),InkList=Arr([nums(p.ravel()) for p in paths]),
              AP=obj(N=writer._add_object(ap.flate_encode())))
    if blue:annot[N('/BM')]=N('/Multiply')
    page['/Annots'].append(writer._add_object(annot))

def fit(paths,rect):
    x,y,u,v=rect
    a=np.vstack(paths)
    require(u>x and v>y and (np.ptp(a,axis=0)>0).all(),'Degenerate stroke')
    return [(p-a.min(axis=0))/np.ptp(a,axis=0)*[u-x,v-y]+[x,y] for p in paths]

def enclosed(p,labels):
    hits=[]
    for k,(x,y) in labels.items():
        a,b=p[:-1],p[1:]
        mask=(a[:,0]>x)!=(b[:,0]>x)
        a,b=a[mask],b[mask]
        vals=a[:,1]+(x-a[:,0])*(b[:,1]-a[:,1])/(b[:,0]-a[:,0])
        if len(vals)>1 and min(vals)<y<max(vals):hits.append(k)
    return hits

def draw(writer,page,q,wrong,seed,style):
    rng=random.Random(str(seed)+'/'+q['id'])
    rand=rng.uniform
    def pick(kind):return np.array(rng.choice(PROFILE[kind]),float)
    ans=q['key']
    chosen=q['distractor'] if wrong else ans
    labels=q['labels']
    left,low,right,top=q['box']
    x,y=labels[chosen]
    require(all(left<a<right and low<b<top for a,b in labels.values()),'Check label box '+q['id'])
    size=min(math.dist(a,b) for a in labels.values() for b in labels.values() if a!=b)
    require(size>5,'Check spacing')
    prefix='test-isaretle/'+q['id']+'/'
    black=style.get('pen',1.244)
    blue=style.get('marker',9.95)
    def line(p,kind,isblue=False):
        add(writer,page,p,prefix+kind,isblue,blue if isblue else black,q.get('avoid',[]))
    rx,ry,ru,rv=q['review']
    if wrong:
        w=ru-rx
        line(fit(PROFILE[ans],[rx+w*.29,ry,rx+w*.88,rv]),'correct-'+ans,True)
        line(fit(PROFILE['?'],[rx,ry,rx+w*.13,ry+(rv-ry)*rand(.44,.70)]),'query')
    else:
        line(fit([pick('check')],q['review']),'tick',True)
    for j,(start,end,h) in enumerate(q.get('lines',[])):
        amp=min(rand(.65,3.3),(end-start)*.045)
        line(fit([pick('line')],[start,h-amp/2,end,h+amp/2]),'underline'+str(j))
    density=rand(.08,.94)
    for letter,(a,b) in labels.items():
        if letter in (ans,chosen) or rng.random()>density:continue
        w=min(rand(32,70),size*2.2,1.9*(a-left),1.9*(right-a))
        h=min(rand(19,38),size*1.4,1.85*(b-low),1.85*(top-b))
        line(fit([pick('slash')],[a-w/2,b-h/2,a+w/2,b+h/2]),'slash-'+letter)
    for _ in range(120):
        w=min(rand(42,84),size*2.7,1.93*(x-left),1.93*(right-x))
        h=min(rand(.39,.72)*w,size*1.65,1.9*(y-low),1.9*(top-y))
        p=fit([pick('ring')],[x-w/2,y-h/2,x+w/2,y+h/2])[0]
        if enclosed(p,labels)==[chosen]:break
    else:raise ValueError('Cannot isolate label '+q['id'])
    line([p],'answer-'+chosen)

def run(src,plan,dest):
    require(src.resolve()!=dest.resolve() and not dest.exists(),'Choose a fresh output path')
    items=plan['questions']
    seed=plan.get('seed',285)
    wrong=plan_errors(items,plan.get('errors',0),seed)
    reader=pdf.PdfReader(src)
    writer=pdf.PdfWriter(clone_from=reader)
    writer.pdf_header=max(writer.pdf_header,'%PDF-1.7')
    for q in items:
        require(1<=q['page']<=len(reader.pages),'Bad page')
        pg=writer.pages[q['page']-1]
        require(not pg.rotation,'Map rotated pages into unrotated coordinates first')
        if '/Annots' not in pg:pg[N('/Annots')]=Arr()
        prefix='test-isaretle/'+q['id']+'/'
        previous=pg['/Annots']
        pg[N('/Annots')]=Arr([ref for ref in previous if not str(ref.get_object().get('/NM','')).startswith(prefix)])
        draw(writer,pg,q,q['id'] in wrong,seed,plan.get('style',{}))
    writer.write(dest)
    saved=pdf.PdfReader(dest)
    require(len(saved.pages)==len(reader.pages),'Page count mismatch')
    for q in items:
        pg=saved.pages[q['page']-1]
        prefix='test-isaretle/'+q['id']+'/'
        marks={str(ref.get_object().get('/NM',''))[len(prefix):]:ref.get_object() for ref in pg['/Annots']
               if str(ref.get_object().get('/NM','')).startswith(prefix)}
        err=q['id'] in wrong
        expected=q['distractor'] if err else q['key']
        require(('correct-'+q['key'] in marks and 'query' in marks and 'tick' not in marks) if err else 'tick' in marks,q['id'])
        a=marks['answer-'+expected]
        require(enclosed(np.array(a['/InkList'][0],float).reshape(-1,2),q['labels'])==[expected],q['id'])
    print(json.dumps(dict(total=len(items),correct=len(items)-len(wrong),errors=len(wrong),error_ids=sorted(wrong))))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('--scan',type=int,nargs='+')
    cli.add_argument('--plan',type=Path)
    cli.add_argument('--out',type=Path)
    a=cli.parse_args()
    if a.scan:scan(a.source,a.scan)
    elif a.plan and a.out:run(a.source,json.loads(a.plan.read_text('utf-8-sig')),a.out)
    else:cli.error('Use --scan 1 2 ... or --plan FILE --out NEW.pdf')

