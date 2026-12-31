# From a painting to pixel art: light first, then size, a fixed palette, hard edges, no lone pixels.
import sys, numpy as np
from PIL import Image, ImageFilter, ImageEnhance
# python3 to_pixels.py painting.png OUT WIDTH [COLOURS]  writes OUT_1x.png (the real pixels) and OUT.png (enlarged, to look at)
if len(sys.argv)<4: sys.exit('python3 to_pixels.py painting.png OUT WIDTH [COLOURS, 40 when left out]')
src,out,W=sys.argv[1],sys.argv[2],int(sys.argv[3]); N=int(sys.argv[4]) if len(sys.argv)>4 else 40
im=Image.open(src); H=round(im.height*W/im.width); solid=None
if not 16<=W<=im.width//2 or not 4<=N<=256: sys.exit('WIDTH from 16 to half of the painting, COLOURS from 4 to 256')
if im.mode=='RGBA' and im.getextrema()[3][0]<255: # a see-through figure: hard edge, no half pixels, a dark line where the paint gets thin
    solid=np.asarray(im.getchannel('A').resize((W,H),Image.BOX))>127; b=Image.new('RGB',im.size,'#0d0a1c'); b.paste(im,mask=im.getchannel('A')); im=b
im=im.convert('RGB')
im=ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.18)).enhance(1.10)
k=im.width/W
a=np.asarray(im).astype(float)
# each pixel: the colour most of its square has, dark lines win when they fill a third
h=int(k); sm=np.zeros((H,W,3))
g=np.asarray(im.resize((W*4,H*4),Image.BOX)).astype(float)
for y in range(H):
    b=g[y*4:y*4+4].reshape(4,W,4,3).transpose(1,0,2,3).reshape(W,16,3)
    l=b@[.3,.59,.11]; o=np.argsort(l,1); med=np.take_along_axis(b,o[:,:,None],1)
    dark=(l<48).mean(1)>.34; bright=(l>205).mean(1)>.45
    m=med[:,5:11].mean(1); m[dark]=med[dark][:,1:4].mean(1); m[bright]=med[bright][:,12:15].mean(1); sm[y]=m
s=Image.fromarray(sm.clip(0,255).astype('uint8'))
# the small bright things (petals, gold, skin, red) must keep a colour of their own: they count more when the palette is chosen
f=np.asarray(s).reshape(-1,3).astype(int); hi=f.max(1); lo=f.min(1); sat=(hi-lo)/np.maximum(hi,1); warm=(f[:,0]>f[:,2]+18)&(hi>110)
sheet=np.concatenate([f,np.repeat(f[warm&(sat>.22)],5,0),np.repeat(f[hi>225],2,0)]); n=len(sheet)//480; ref=Image.fromarray(sheet[:n*480].reshape(n,480,3).astype('uint8')).quantize(N,method=Image.MEDIANCUT,kmeans=10)
pal=s.quantize(palette=ref,dither=0)
p=pal.convert('RGB'); q=np.asarray(p).copy()
# lone pixels go
for _ in range(2):
    r=q.copy()
    for y in range(1,H-1):
        for x in range(1,W-1):
            c=q[y,x]; nb=[tuple(q[y-1,x]),tuple(q[y+1,x]),tuple(q[y,x-1]),tuple(q[y,x+1])]
            if tuple(c) not in nb and len(set(nb))<=2: r[y,x]=max(set(nb),key=nb.count)
    q=r
p=Image.fromarray(q)
if solid is not None: p.putalpha(Image.fromarray((solid*255).astype('uint8')))
p.save(out+'_1x.png'); f=max(2,round(1920/W)); p.resize((W*f,H*f),Image.NEAREST).save(out+'.png'); print(p.size,f,len(set(map(tuple,q.reshape(-1,3)))),'colours')
