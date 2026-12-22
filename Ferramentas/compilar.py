from pathlib import Path
import struct,json,hashlib,shutil
import sys
r=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]
if not __debug__:raise RuntimeError("Use Python sem -O para manter as verificações")
for folder in ('Edicoes','Patches'):(r/folder).mkdir(exist_ok=True)
bins=list((r/'ROM').glob('*.bin'))
if len(bins)!=1 or not bins[0].with_suffix('.cue').exists():
 raise ValueError('Coloque um único BIN japonês e o CUE de mesmo nome na pasta ROM.')
f=bins[0].open('rb')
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
if hashlib.sha256(src.read_bytes()).hexdigest()!='8d8eda789c5a2fe892a4722719b0466dd7d126eed6cd99ad05a807d81b57d1c1':raise ValueError('O BIN não corresponde à edição japonesa SLPS-00782.')
ptr=list(struct.unpack_from('<502I',m))+[len(m)]
codes={v:k for k,v in enumerate('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')}
codes.update({'¥':36,'%':37,'.':38,'[':48,']':49,'+':60,' ':61,'?':45,'-':46,'/':41,':':43,'*':651,'|':16386,'!':40})
accent=dict(zip('ÁÀÂÃÇÉÊÍÓÔÕÚ',range(636,648)))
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
# Reorganiza os 6 menus contíguos dentro do bloco original.
tail=565364
refs={565364:329572,565400:331440,565432:332892,565476:339864,565532:335836,565556:336408}
for k,t in json.loads((r/'Textos/menus.json').read_text('utf8')).items():
 i=int(k)
 end=a.index(b'\xff@',i)
 b=encode(t)
 assert t.count('|')==sum(x==16386 for x, in struct.iter_unpack('<H',a[i:end])),k
 if i in refs:
  pos=refs[i]
  assert a[pos-4:pos]==bytes.fromhex('0a80063c')
  assert a[pos:pos+4]==struct.pack('<HH',(i+0xf800)&65535,0x24c6)
  i=tail
  tail+=len(b)+2
  assert tail<=565592
  address=i+0x8000f800
  struct.pack_into('<H',exe,pos-4,((address+32768)>>16)&65535)
  struct.pack_into('<H',exe,pos,address&65535)
 else:assert len(b)<=end-i,k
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
 tile=glyph(dict(zip('ÁÀÂÃÇÉÊÍÓÔÕÚ','AAAACEEIOOOU'))[c])
 marks=['   ##','  ## '] if c in 'ÁÉÍÓÚ' else [' ##  ','  ## '] if c=='À' else ['  ##  #',' #  ## '] if c in 'ÃÕ' else ['   #   ','  # #  '] if c!='Ç' else ['   #','  ##']
 for y,row in enumerate(marks,13 if c=='Ç' else 2):
  for x,pixel in enumerate(row):
   if pixel=='#':tile[y][x//2]|=4<<(4*(x%2))
 for j,row in enumerate(tile):
  pos=offset+((n-336)//21*16+j)*128+n%21*6
  extra[pos:pos+6]=row
title,base=texture('TITL0')
art=json.loads((r/'Textos/graficos.json').read_text('utf8'))
def label(t,x,y,w,h,fg,bg,title=title,base=base):
 assert 0<len(t)*8<=w and all(c in codes and codes[c]<62 for c in t),t
 for dy in range(h):
  pos=base+(y+dy)*256+x
  title[pos:pos+w]=bytes([bg])*w
 for j,c in enumerate(t):
  for dy,row in enumerate(glyph(c)[5:13]):
   for dx in range(7):
    if row[dx//2]>>(4*(dx%2))&15:
     title[base+(y+(h-8)//2+dy)*256+x+(w-len(t)*8)//2+8*j+dx]=fg
label(art['Subtítulo'],31,90,204,24,40,4)
for x in [0,96]:label(art['Iniciar'],x,239,88,9,191,0)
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
label(art['Contratação'],53,149,38,16,6,199,vacancy,base2)

# Teclado: limites da janela de caracteres e dos controles direcionais
assert struct.unpack_from('<6H',a,4892)==(63,142,143,222,0,60)
struct.pack_into('<6H',exe,4892,10,35,636,647,0,61)
for pos,old,new in [(307600,63,10),(307608,63,10),(307616,143,636),
 (308852,142,35),(308864,63,10),(308924,222,647),(308936,143,636),
 (308996,60,61),(309152,63,10),(309164,142,35),(309224,143,636),
 (309236,222,647),(309308,60,61)]:
 assert struct.unpack_from('<H',a,pos)[0]==old
 struct.pack_into('<H',exe,pos,new)
# Letreiro com contorno e sombra na paleta original
for y in range(44,85):
 pos=base+y*256+9
 title[pos:pos+238]=bytes([117])*238
# Desenho das letras em uma grade de 5 por 7
letters={'T':[31,4,4,4,4,4,4],'H':[17,17,17,31,17,17,17],
'E':[31,16,16,30,16,16,31],'C':[15,16,16,16,16,16,15],
'O':[14,17,17,17,17,17,14],'N':[17,25,25,21,19,19,17],
'V':[17,17,17,17,17,10,4],'I':[31,4,4,4,4,4,31],
'F':[31,16,16,30,16,16,16],'A':[14,17,17,31,17,17,17],
'L':[16,16,16,16,16,16,31],' ':[0]*7}
def banner(tex,ptr,txt,top,step,sy,colors):
 ink=set()
 for j,c in enumerate(txt):
  for y,row in enumerate(letters[c]):
   for x in range(5):
    if row&(16>>x):
     for v in range(sy):
      for u in range(3):
       ink.add((128-(len(txt)-1)*step//2-7+step*j+3*x+u,top+sy*y+v))
 if txt=='FALENCIA':
  for x in range(-5,6):
   for dy in range(3):ink.add((128-step//2+x,top-9+abs(x)+dy))
 for dx,dy,color,radius in [(2,3,colors[0],2),(0,0,colors[1],1),(0,0,0,0)]:
  for x,y in ink:
   for v in range(-radius,radius+1):
    pos=ptr+(y+dy+v)*256+x+dx-radius
    tex[pos:pos+2*radius+1]=bytes([color or colors[2 if y<top+3*sy else 3]])*(2*radius+1)
banner(title,base,'THE CONVENI',50,21,4,(95,71,3,5))
loss=bytearray(get('/TIM1/MISE006.TIM'))
losspos=20+struct.unpack_from('<I',loss,8)[0]
loss[losspos:]=bytes(len(loss)-losspos)
banner(loss,losspos,'FALENCIA',53,19,5,(52,17,37,47))
# Glifos que sobram em japonês: unidades de dinheiro e número da loja.
def redraw(n,rows,sheet,base_):
 x=n%21*6
 for y in range(16):
  pos_=base_+(n//21*16+y)*128+x
  line=rows[y] if y<len(rows) else ''
  sheet[pos_:pos_+6]=bytes((4 if line[i:i+1]=='#' else 0)|(4 if line[i+1:i+2]=='#' else 0)<<4 for i in range(0,12,2))
def small(text,top=6):
 tiny={'0':['###','# #','# #','# #','###'],'k':['#  ','# #','## ','## ','# #'],'m':['   ','###','###','# #','# #'],
  'L':['#  ','#  ','#  ','#  ','###'],'J':['  #','  #','  #','# #',' # ']}
 return ['']*top+[' '.join(tiny[c][y] for c in text) for y in range(5)]
redraw(410-336,small('0k'),extra,offset)
redraw(411-336,small('00m'),extra,offset)
extra_yen=[font[start+(36//21*16+y)*128+36%21*6:][:6] for y in range(16)]
for y in range(16):
 pos_=offset+((558-336)//21*16+y)*128+(558-336)%21*6
 extra[pos_:pos_+6]=extra_yen[y]
redraw(257,small('L'),font,start)
redraw(238,small('J'),font,start)
# Fundo das telas: o nome em letras latinas, repetível nas quatro bordas.
pattern={'C':['.###','#...','#...','#...','#...','#...','.###'],'O':['.##.','#..#','#..#','#..#','#..#','#..#','.##.'],
 'N':['#..#','##.#','##.#','#.##','#.##','#..#','#..#'],'V':['#..#','#..#','#..#','#..#','#..#','.##.','.##.'],
 'E':['####','#...','#...','###.','#...','#...','####'],'I':['###.','.#..','.#..','.#..','.#..','.#..','###.']}
for y in range(64):vacancy[base2+(72+y)*256:base2+(72+y)*256+64]=bytes([44])*64
for color,shift in ((39,30),(43,62)):
 for j,c in enumerate('CONVENI'):
  for y,row in enumerate(pattern[c]):
   for x,on in enumerate(row):
    if on!='#':continue
    for u in range(2):
     for v in range(2):
      px_=1+j*9+x*2+u
      py_=(shift+y*2+v-px_//2)%64
      vacancy[base2+(72+py_)*256+px_]=color
# Dirigível e faixa da tela de publicidade.
ad,base3=texture('PS_CM1')
blimp=['#...###..##..#.','#...#.#...#.#.#','#...#.#...#.###','###.###.##..#.#']
for y,(back,ink) in enumerate(((202,203),(202,203),(202,203),(202,203)),10):
 ad[base3+y*256+8:base3+y*256+25]=bytes([back])*17
 for x,on in enumerate(blimp[y-10]):
  if on=='#':ad[base3+y*256+9+x]=ink
label('COMPRE NA',57,5,96,14,203,36,ad,base3)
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
 for key,out in [('/DAT/MSG00.OBJ',out),('/SLPS_007.82',exe),('dir',directory),('/TIM0/PSMOJI1.TIM',extra),('/TIM0/TITL0.TIM',title),('/TIM0/KYOU.TIM',vacancy),('/TIM1/MISE006.TIM',loss),('/TIM0/PSMOJI0.TIM',font),('/TIM0/PS_CM1.TIM',ad)]:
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
