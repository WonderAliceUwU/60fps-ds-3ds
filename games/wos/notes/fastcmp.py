import sys,numpy as np
a=np.load(sys.argv[1]); b=np.load(sys.argv[2]); lo=int(sys.argv[3],16)
n=min(len(a),len(b)); a=a[:n].astype(np.int64); b=b[:n].astype(np.int64)
da=np.abs(np.diff(a,axis=0)).sum(0); db=np.abs(np.diff(b,axis=0)).sum(0)
rng=np.maximum(a.max(0)-a.min(0),1)
score=np.abs(a-b).max(0)/rng
ok=(da>0)&(np.abs(a).max(0)<0x1000000)
idx=np.argsort(-(score*ok*(db>da*1.3)))[:25]
for i in idx:
    if score[i]*ok[i]==0: break
    print(hex(lo+4*i),'score %.2f'%score[i],'var o',da[i],'p',db[i],'o',a[::max(1,n//10),i].tolist(),'p',b[::max(1,n//10),i].tolist())
