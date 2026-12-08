import json,hashlib,zlib,os,sys,datetime
from patchfmt import ips_apply,bps
def info(b): return dict(size=len(b),crc32='%08X'%(zlib.crc32(b)&0xFFFFFFFF),sha1=hashlib.sha1(b).hexdigest())
def apply(fmt,src,p): return ips_apply(src,p) if fmt=='ips' else bps.apply(src,p)
def row(repo,path,target,fmt,feature,desc,src,group=None):
    p=open(os.path.join(repo,path),'rb').read();res=apply(fmt,src,p)
    r=dict(path=path,sha256=hashlib.sha256(p).hexdigest(),size=len(p),result=dict(sha1=hashlib.sha1(res).hexdigest(),crc32='%08X'%(zlib.crc32(res)&0xFFFFFFFF),size=len(res)),target=target,format=fmt,feature=feature)
    if group: r['exclusive_group']=group
    r['description']=desc;r['published_in']=None
    return r
def add_entries(repo,entries,note):
    cp=os.path.join(repo,'is2l/catalog.json');c=json.load(open(cp))
    names={e['game'] for e in entries}
    old=sum(len(e.get('files',[])) for e in c['entries'] if e['game'] in names)
    c['entries']=[e for e in c['entries'] if e['game'] not in names]+entries
    new=sum(len(e.get('files',[])) for e in entries)
    c['takeall_gen7_choices_note']=note
    s=json.dumps(c,indent=2,ensure_ascii=False)+'\n'
    open(cp,'w').write(s)
    ip=os.path.join(repo,'is2l/unc-index.json');i=json.load(open(ip))
    b=s.encode();i['data']['catalog']['size']=len(b);i['data']['catalog']['sha256']=hashlib.sha256(b).hexdigest()
    i['counts']['patch_files']+=new-old
    i['generated']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    open(ip,'w').write(json.dumps(i,indent=1,ensure_ascii=False)+'\n')
