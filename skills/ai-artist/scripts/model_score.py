"""Score rebuilt models against references.

    uv run --with numpy --with scipy --with pillow python model_score.py views_ref/ views_mine/ sheet.png

shape = overlap of the outlines. colour = 100 minus the mean difference inside them. detail = local pattern match (SSIM).
Read all three: colour alone stays above 90 even for a poor model. In the sheet each reference is above its rebuild."""
import sys,glob,os,numpy as np; from PIL import Image,ImageDraw; from scipy.ndimage import gaussian_filter as g
R,M=sys.argv[1:3]; T={}
for p in sorted(glob.glob(R+'/*_?.png')):
    n=os.path.basename(p)[:-4]; q=f'{M}/{n}.png'
    if not os.path.exists(q): continue
    a,b=[np.asarray(Image.open(f).convert('RGBA')).astype(float)/255 for f in (p,q)]; A,B=a[...,3]>.5,b[...,3]>.5; U=A|B; bg=np.array([.47,.51,.47])
    x,y=[i[...,:3]*i[...,3:]+bg*(1-i[...,3:]) for i in (a,b)]; iou=(A&B).sum()/U.sum(); col=1-np.abs(x-y)[U].mean()
    X,Y=x.mean(2),y.mean(2); k=lambda i:g(i,2.5); mx,my=k(X),k(Y); s=((2*mx*my+1e-4)*(2*(k(X*Y)-mx*my)+9e-4))/((mx**2+my**2+1e-4)*(k(X*X)-mx**2+k(Y*Y)-my**2+9e-4)); T.setdefault(n[:-2],[]).append((iou,col,s[U].mean()))
r=[]; 
for n,v in T.items(): v=np.mean(v,0)*100; r.append(v); print(f'{n:20s} shape {v[0]:5.1f}  colour {v[1]:5.1f}  detail {v[2]:5.1f}  average {v.mean():5.1f}')
v=np.mean(r,0); print(f'{"ALL":20s} shape {v[0]:5.1f}  colour {v[1]:5.1f}  detail {v[2]:5.1f}  average {v.mean():5.1f}')
c=250; N=list(T); W=7; o=Image.new('RGB',(W*c,(len(N)+W-1)//W*4*c),(120,130,120))
for i,n in enumerate(N):
    for v in (0,1):
        for h,d in enumerate((R,M)): im=Image.open(f'{d}/{n}_{v}.png').resize((c,c)); o.paste(im,(i%W*c,(i//W*4+v*2+h)*c),im)
o.save(sys.argv[3])
