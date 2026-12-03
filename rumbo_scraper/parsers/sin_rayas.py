import re,subprocess,tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter
def _rayas(img,largo):
    """A mask of the dark pixels that belong to a horizontal run of at least ``largo``."""
    w,h=img.size
    b=img.point(lambda v:1 if v<160 else 0).tobytes()
    m=bytearray(w*h)
    patron=re.compile(b'\x01{%d,}'%largo)
    for y in range(h):
        for r in patron.finditer(b,y*w,(y+1)*w):
            m[r.start():r.end()]=b'\xff'*(r.end()-r.start())
    return Image.frombytes('L',(w,h),bytes(m))
def sin_rayas(img,largo=110):
    img=img.convert('L')
    horiz=_rayas(img,largo)
    t=img.transpose(Image.TRANSPOSE)
    vert=_rayas(t,largo).transpose(Image.TRANSPOSE)
    m=ImageChops.lighter(horiz,vert).filter(ImageFilter.MaxFilter(3))
    return ImageChops.lighter(img,m)
def ocr_pagina(pdf,pagina,dpi=300,psm=6,rayas=True):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'p'
        subprocess.run(['pdftoppm','-r',str(dpi),'-gray','-png','-singlefile','-f',str(pagina),'-l',str(pagina),str(pdf),str(p)],check=True,capture_output=True)
        img=Image.open(str(p)+'.png')
        if rayas: img=sin_rayas(img)
        img.save(str(p)+'.x.png')
        return subprocess.run(['tesseract',str(p)+'.x.png','-','-l','spa','--psm',str(psm)],capture_output=True,text=True).stdout
