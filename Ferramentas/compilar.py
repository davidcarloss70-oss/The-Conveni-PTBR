from pathlib import Path
import struct,json,hashlib,shutil
r=Path(__file__).resolve().parents[1]
if not __debug__:raise RuntimeError("Use Python sem -O para manter as verificações")
for folder in ('Edicoes','Patches'):(r/folder).mkdir(exist_ok=True)
f=next((r/'ROM').glob('*.bin')).open('rb')
def read(l,n):
 f.seek(l*2352)
 return b''.join(f.read(2352)[24:2072] for _ in range((n+2047)//2048))[:n]
files={}
def rec(b,path=''):
 l,n=struct.unpack_from('<I4xI',b,2)
 if not b[25]&2:files[path]=(l,n);return
 data=read(l,n);i=0
 while i<n:
  if not data[i]:i+=2048-i%2048;continue
  a=data[i:i+data[i]];i+=len(a)
  if a[33]>1:rec(a,path+'/'+a[33:33+a[32]].decode().split(';')[0])
rec(read(16,2048)[156:])
def get(k):return read(*files[k])
a=get('/SLPS_007.82')
m=get('/DAT/MSG00.OBJ')

src=Path(f.name)
assert hashlib.sha256(src.read_bytes()).hexdigest()=='8d8eda789c5a2fe892a4722719b0466dd7d126eed6cd99ad05a807d81b57d1c1'
ptr=list(struct.unpack_from('<502I',m))+[len(m)]
codes={v:k for k,v in enumerate('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')}
codes.update({'¥':36,'%':37,'.':38,'[':48,']':49,'+':60,' ':61,'?':45,'-':46,'/':41,':':43,'*':651,'|':16386,'!':40})
accent=dict(zip('ÇÕÁÉÍÓÃÚÊÔÀ',[636,637,649,638,641,642,643,644,646,647,648]))
codes.update(accent)
import re
def encode(t):
 return b''.join(struct.pack('<H',int(c[1:-1],16) if c.startswith('{') else codes[c]) for c in re.findall(r'\{[0-9a-f]+\}|.',t))
pt=json.loads((r/'Textos/mensagens.json').read_text('utf8'))
out=bytearray(2008)
seen={}
for i,(p,q) in enumerate(zip(ptr,ptr[1:])):
 struct.pack_into('<I',out,i*4,len(out))
 orig=m[p:q]
 if str(i) in pt:
  raw=encode(pt[str(i)])+(b'\xff@' if orig.endswith(b'\xff@') else b'')
  def commands(data):
   return [x for x, in struct.iter_unpack('<H',data) if x>=0x4000]
  assert commands(orig)==commands(raw),i
 else:raw=orig
 if raw in seen and i not in (186,187,239,241,248):
  struct.pack_into('<I',out,i*4,seen[raw])
 else:
  if raw.endswith(b'\xff@'):seen[raw]=len(out)
  out.extend(raw)
print(len(pt),len(out),len(m))
limit=6*2048
assert len(out)<=limit
out.extend(bytes(limit-len(out)))
exe=bytearray(a)
for k,t in json.loads((r/'Textos/menus.json').read_text('utf8')).items():
 i=int(k)
 end=a.index(b'\xff@',i)
 b=encode(t)
 assert len(b)<=end-i and t.count('|')==sum(x==16386 for x, in struct.iter_unpack('<H',a[i:end])),k
 exe[i:i+len(b)+2]=b+b'\xff@'
# Fonte 4 bpp, 21 colunas por textura
def texture(name):
 data=bytearray(get('/TIM0/'+name+'.TIM'))
 return data,20+struct.unpack_from('<I',data,8)[0]
font,start=texture('PSMOJI0')
extra,offset=texture('PSMOJI1')
def glyph(c):
 n=codes[c]
 x=n%21*6
 y=n//21*16
 return [font[start+(y+j)*128+x:start+(y+j)*128+x+6] for j in range(16)]
for c,n in accent.items():
 tile=glyph(dict(zip('ÇÕÁÉÍÓÃÚÊÔÀ','COAEIOAUEOA'))[c])
 marks=['   ##','  ## '] if c in 'ÁÉÍÓÚ' else [' ##  ','  ## '] if c=='À' else ['  ##  #',' #  ## '] if c in 'ÃÕ' else ['   #   ','  # #  '] if c!='Ç' else ['   #','  ##']
 for y,row in enumerate(marks,13 if c=='Ç' else 2):
  for x,pixel in enumerate(row):
   if pixel=='#':tile[y][x//2]|=4<<(4*(x%2))
 for j,row in enumerate(tile):
  pos=offset+((n-336)//21*16+j)*128+n%21*6
  extra[pos:pos+6]=row
title,base=texture('TITL0')
def label(t,x,y,w,h,fg,bg,title=title,base=base):
 for dy in range(h):
  pos=base+(y+dy)*256+x
  title[pos:pos+w]=bytes([bg])*w
 for j,c in enumerate(t):
  for dy,row in enumerate(glyph(c)[5:13]):
   for dx in range(7):
    if row[dx//2]>>(4*(dx%2))&15:
     title[base+(y+(h-8)//2+dy)*256+x+(w-len(t)*8)//2+8*j+dx]=fg
label('DOMINE A CIDADE!',31,90,204,24,40,4)
for x in [0,96]:label('TECLE START',x,239,88,9,191,0)
# Usa apenas os seis setores ja reservados. Ajusta o tamanho ISO em ambas as ordens.
iso=read(22277,2048)
p=iso.index(b'MSG00.OBJ;1')-33
assert struct.unpack_from('<I4xI',iso,p+2)==files['/DAT/MSG00.OBJ']
sector=p//2048
directory=bytearray(iso[sector*2048:(sector+1)*2048])
struct.pack_into('<I',directory,p%2048+10,limit)
struct.pack_into('>I',directory,p%2048+14,limit)
files['dir']=(22277+sector,2048)
files['/DAT/MSG00.OBJ']=(22280,limit)
vacancy,base2=texture('KYOU')
label('VAGA',53,149,38,16,6,199,vacancy,base2)
F={};B={};T={}
for i in range(256):
 j=(i<<1)^(0x11d if i&128 else 0)
 F[i]=j;B[i^j]=i
 x=i
 for _ in range(8):x=(x>>1)^(0xd8018001 if x&1 else 0)
 T[i]=x
def ecc(data,m,n,mult,inc):
 out=bytearray(2*m)
 for k in range(m):
  i=(k>>1)*mult+(k&1)
  a=b=0
  for _ in range(n):
   x=data[i];i=(i+inc)%(m*n)
   a=F[a^x];b^=x
  a=B[F[a]^b]
  out[k]=a;out[k+m]=a^b
 return out
def fix(s):
 assert s[15]==2 and not s[18]&32 and s[16:20]==s[20:24]
 v=0
 for x in s[16:2072]:v=(v>>8)^T[(v^x)&255]
 struct.pack_into('<I',s,2072,v)
 head=s[12:16];s[12:16]=bytes(4)
 s[2076:2248]=ecc(s[12:],86,24,2,86)
 s[2248:]=ecc(s[12:],52,43,86,88)
 s[12:16]=head
 return s
dest=r/'Edicoes/The-Conveni-PTBR.bin'
tmp=dest.with_suffix('.tmp')
shutil.copyfile(src,tmp)
changes=[]
with tmp.open('r+b') as f:
 for key,out in [('/DAT/MSG00.OBJ',out),('/SLPS_007.82',exe),('dir',directory),('/TIM0/PSMOJI1.TIM',extra),('/TIM0/TITL0.TIM',title),('/TIM0/KYOU.TIM',vacancy)]:
  l,n=files[key]
  for i in range(0,n,2048):
   pos=(l+i//2048)*2352
   f.seek(pos)
   sec=bytearray(f.read(2352))
   part=out[i:i+2048]
   sec[24:24+len(part)]=part
   f.seek(pos)
   if part!=read(l+i//2048,len(part)):
    f.seek(pos)
    f.write(fix(sec))
    changes.append(pos)
  assert get(key)==out
tmp.replace(dest)
dest.with_suffix('.cue').write_text(src.with_suffix('.cue').read_text().replace(src.name,dest.name),'ascii')

ppf=bytearray(b'PPF30'+bytes([2])+b'The Conveni PT-BR SLPS-00782'.ljust(50)+bytes(4))
with src.open('rb') as base,dest.open('rb') as edited:
 for pos in changes:
  base.seek(pos)
  edited.seek(pos)
  old=base.read(2352)
  new=edited.read(2352)
  assert fix(bytearray(new))==new
  i=0
  while i<2352:
   if old[i]==new[i]:
    i+=1
    continue
   j=i+1
   while j<min(i+255,2352) and old[j:j+12]!=new[j:j+12]:j+=1
   ppf.extend(struct.pack('<QB',pos+i,j-i)+new[i:j])
   i=j
patch=r/'Patches/The-Conveni-PTBR.ppf'
patch.write_bytes(ppf)
test=bytearray(src.read_bytes())
i=60
while i<len(ppf):
 pos,n=struct.unpack_from('<QB',ppf,i)
 i+=9
 test[pos:pos+n]=ppf[i:i+n]
 i+=n
assert test==dest.read_bytes()
print(len(changes),'setores verificados',len(ppf),'bytes PPF')
