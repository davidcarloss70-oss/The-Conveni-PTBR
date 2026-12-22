"""Editor de tradução do The Conveni, Python 3.11+."""
import sys, re, json, subprocess, traceback, contextlib, unicodedata, shutil, os
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

frozen = getattr(sys, 'frozen', False)
base = Path(sys.executable).parent if frozen else Path(__file__).resolve().parents[1]
log = base/'Edicoes/compilacao.txt'
token = re.compile(r'\{[0-9a-f]+\}')
control = re.compile(r'\{400[349]\}[0-9]?|\{[^}]*\}|\|')
labels={'mensagens':'Mensagens', 'menus':'Menus e eventos', 'graficos':'Textos gráficos'}
widths={'Subtítulo':25,'Iniciar':11,'Contratação':4}


def normal(s):
    return unicodedata.normalize('NFD', s.casefold()).encode('ascii','ignore').decode()


def upper(t):
    return re.sub(r'\{[0-9A-F]+\}',lambda m:m[0].lower(),t.upper())


def size(t):
    return len(token.sub('#',t))


class Catalogo:
    def __init__(self):
        self.meta=json.loads((base/'Ferramentas/limites.json').read_text('utf8'))
        self.files, self.raw, self.rows = {}, {}, {}
        for name in labels:
            path=base/'Textos'/(name+'.json')
            self.raw[path]=path.read_bytes()
            data=self.files[path]=json.loads(self.raw[path])
            for k in data:
                self.rows[name+':'+k]=path,data,k
        if set(self.rows)!=set(self.meta['controls'])|{'graficos:'+k for k in widths}:
            raise ValueError('Catálogo incompatível com os limites desta edição.')
        self.font=None
        try:
            l,n=self.meta['font']
            with next((base/'ROM').glob('*.bin')).open('rb') as stream:
                stream.seek(l*2352)
                tex=b''.join(stream.read(2352)[24:2072] for _ in range((n+2047)//2048))[:n]
            pos=20+int.from_bytes(tex[8:12],'little')
            if len(tex[pos:])==32768:
                self.font=tex[pos:]
        except (OSError,StopIteration):
            pass

    def get(self,key):
        _,table,k=self.rows[key]
        return table[k]

    def usage(self,table):
        seen=set()
        total=self.meta['base']
        for k,t in table.items():
            end=self.meta['messages'][k]
            if end and t in seen and int(k) not in (186,187,239,241,248):
                continue
            total+=2*(size(t)+end)
            if end:
                seen.add(t)
        return total

    def check(self,key,v):
        _,table,k=self.rows[key]
        name=key.split(':')[0]
        n=size(v)
        meter=f'{n} posições'
        if not v:
            return meter,'Digite um texto.'
        if control.findall(v)!=self.meta['controls'].get(key,[]):
            return meter,'Preserve as quebras, os códigos e os índices das variáveis.'
        codes=self.meta['codes']
        for c in token.sub('',v):
            if c not in codes or (name=='graficos' and codes[c]>=62):
                return meter,'Caractere indisponível nesta fonte: '+repr(c)
        if name=='mensagens':
            total=self.usage({**table,k:v})
            meter+=f'   •   Tabela {total} / 12.288 bytes'
            if total>12288:
                return meter,'Reduza o texto para caber na tabela.'
        elif name=='menus' and int(k) in self.meta['shared']:
            used=sum(size(v if str(i)==k else table[str(i)])+1 for i in self.meta['shared'])
            meter+=f'   •   Menus compartilhados {used} / 114'
            if used>114:
                return meter,'Os seis menus juntos excedem o espaço reservado.'
        else:
            limit=widths[k] if name=='graficos' else self.meta['menus'][k]
            meter=f'{n} / {limit} posições'
            if n>limit:
                return meter,'Reduza o texto.'
        return meter,''

    def pixels(self,c):
        plain=normal(c).upper()
        if not self.font or plain not in self.meta['codes'] or self.meta['codes'][plain]>=62:
            return
        n=self.meta['codes'][plain]
        start=n//21*16*128+n%21*6
        for y in range(16):
            for x in range(8):
                value=(self.font[start+128*y+x//2]>>(4*(x%2)))&15
                if value:
                    yield x,y
        if plain!=c:
            marks=['   ##','  ## '] if c in 'ÁÉÍÓÚ' else [' ##  ','  ## '] if c=='À' else ['  ##  #',' #  ## '] if c in 'ÃÕ' else ['   #','  ##'] if c=='Ç' else ['   #   ','  # #  ']
            for y,row in enumerate(marks,13 if c=='Ç' else 2):
                for x,ch in enumerate(row):
                    if ch=='#':
                        yield x,y

    def save(self,key,v):
        err = self.check(key,v)[1]
        if err:
            raise ValueError(err)
        path,table,k = self.rows[key]
        if path.read_bytes()!=self.raw[path]:
            raise ValueError('Arquivo alterado fora do editor. Reabra o programa.')
        if v==table[k]:
            return
        backup = base/'Backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup.mkdir(parents=True)
        shutil.copy2(path,backup/path.name)
        old,table[k] = table[k],v
        try:
            raw = (json.dumps(self.files[path],ensure_ascii=False,indent=2)+'\n').encode()
            tmp = backup/(path.name+'.tmp')
            tmp.write_bytes(raw)
            tmp.replace(path)
            self.raw[path] = raw
        except Exception:
            table[k] = old
            raise


class Editor:
    key = None
    proc = None

    def __init__(self,root):
        self.root = root
        self.cat = Catalogo()
        root.title('The Conveni   •   Editor de tradução PT-BR')
        root.geometry('1090x700')
        root.minsize(920,595)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.option_add('*Font','{Segoe UI} 10')
        bar = ttk.Frame(root,padding=14)
        bar.pack(fill='x')
        ttk.Label(bar,text='THE CONVENI    /    Tradução',font=('Segoe UI',15,'bold')).pack(side='left')
        self.build = ttk.Button(bar,text='Gerar e verificar BIN, CUE e PPF',command=self.compile)
        self.build.pack(side='right')
        main = ttk.Panedwindow(root,orient='horizontal')
        main.pack(fill='both',expand=True,padx=14)
        left,right = ttk.Frame(main),ttk.Frame(main,padding=(16,0,0,0))
        main.add(left,weight=2)
        main.add(right,weight=3)
        self.query = tk.StringVar()
        self.groups = {'Todas as seções':''}
        for key in self.cat.rows:
            group = key.split(':')[0]
            self.groups[labels.get(group,group)] = group
        self.group = ttk.Combobox(left,values=list(self.groups),state='readonly')
        self.group.current(0)
        self.group.pack(fill='x')
        ttk.Label(left,text='Buscar texto ou código').pack(anchor='w',pady=(8,2))
        search = ttk.Entry(left,textvariable=self.query)
        search.pack(fill='x')
        self.count = ttk.Label(left)
        self.count.pack(anchor='w',pady=5)
        scroll = ttk.Scrollbar(left)
        scroll.pack(side='right',fill='y')
        self.list = tk.Listbox(left,width=43,exportselection=False,yscrollcommand=scroll.set,
                               selectbackground='#165d72',activestyle='none')
        self.list.pack(fill='both',expand=True)
        scroll.config(command=self.list.yview)
        self.list.bind('<<ListboxSelect>>',self.pick)
        self.query.trace_add('write',self.filter)
        self.group.bind('<<ComboboxSelected>>',self.filter)
        self.title = ttk.Label(right,font=('Segoe UI',12,'bold'))
        self.title.pack(anchor='w')
        self.box = tk.Text(right,undo=True,width=42,height=4,wrap='word',font=('Consolas',13),padx=9,pady=10)
        self.box.pack(fill='both',expand=True,pady=10)
        self.box.bind('<<Modified>>',self.update)
        ttk.Label(right,text='Prévia aproximada   •   ◆ indica um código').pack(anchor='w')
        self.screen=tk.Canvas(right,height=102,bg='#102c36',highlightthickness=0)
        self.screen.pack(fill='x',pady=5)
        self.screen.bind('<Configure>',lambda event:self.draw())
        self.meter = ttk.Label(right)
        self.meter.pack(anchor='w')
        ttk.Label(right,text='Digite em português. O jogo usa maiúsculas. Preserve códigos e espaços.\nEnter separa linhas. Confira o encaixe no emulador.',foreground='#465972').pack(anchor='w',pady=10)
        buttons = ttk.Frame(right)
        buttons.pack(fill='x',pady=8)
        self.savebtn = ttk.Button(buttons,text='Salvar trecho  Ctrl+S',command=self.save)
        self.savebtn.pack(side='left')
        ttk.Button(buttons,text='Reverter edição',command=self.show).pack(side='left',padx=6)
        ttk.Button(buttons,text='Abrir pasta',command=lambda:os.startfile(base)).pack(side='right')
        self.status = ttk.Label(root,padding=12,foreground='#165d72')
        self.status.pack(fill='x')
        root.bind('<Control-s>',lambda e:self.save())
        root.bind('<Control-f>',lambda e:search.focus_set())
        self.filter()
        self.list.selection_set(0)
        self.pick()

    def filter(self,*args):
        if self.proc:return
        group = self.groups[self.group.get()]
        q = normal(self.query.get())
        self.keys = [k for k in self.cat.rows if (not group or k.startswith(group+':'))
                     and q in normal(k+' '+self.cat.get(k))]
        self.list.delete(0,'end')
        for k in self.keys:
            self.list.insert('end',k+'   '+self.cat.get(k).replace('|',' ')[:48])
        self.count.config(text=f'{len(self.keys)} de {len(self.cat.rows)} trechos')
        if self.key in self.keys:
            i = self.keys.index(self.key)
            self.list.selection_set(i)
            self.list.see(i)

    def value(self):
        return upper(self.box.get('1.0','end-1c').replace('\n','|'))

    def confirm(self):
        if not self.key or self.value()==self.cat.get(self.key):
            return True
        opt = messagebox.askyesnocancel('Alterações','Salvar o trecho antes de continuar?')
        if opt is False:
            self.show()
            return True
        return opt and self.save()

    def pick(self,*args):
        sel = self.list.curselection()
        if sel:
            k = self.keys[sel[0]]
            if k!=self.key and self.confirm():
                self.key = k
                self.show()
            if k!=self.key or self.list.curselection()!=sel:
                self.filter()

    def show(self):
        if self.proc:return
        self.title.config(text=self.key)
        self.box.delete('1.0','end')
        self.box.insert('1.0',self.cat.get(self.key).replace('|','\n'))
        self.box.edit_reset()
        self.update()

    def update(self,*args):
        self.box.edit_modified(False)
        if self.key:
            self.draw()
            meter,err = self.cat.check(self.key,self.value())
            self.meter.config(text=meter+'\n'+err,foreground='#a31e19' if err else '#16644b')

    def draw(self):
        if not self.key:return
        canvas=self.screen
        canvas.delete('all')
        lines=token.sub('◆',self.value()).split('|')
        w=max(map(len,lines))
        graphics=self.key.startswith('graficos:')
        scale=2 if 16*len(lines)<=50 and 16*w<canvas.winfo_width()-18 else 1
        for j,line in enumerate(lines):
            y=5+j*16*scale
            for i,c in enumerate(line):
                x=10+i*8*scale
                if c==' ':continue
                pixels=list(self.cat.pixels(c))
                if not pixels:
                    canvas.create_text(x,y+8*scale,text=c,fill='#ffcd73' if c=='◆' else 'white',
                                       anchor='w',font=('Consolas',-12*scale))
                for dx,dy in pixels:
                    left,top=x+dx*scale,y+dy*scale
                    canvas.create_rectangle(left,top,left+scale,top+scale,fill='#f1fafa',outline='')
        canvas.config(scrollregion=canvas.bbox('all') or (0,0,1,1))
        canvas.bind('<MouseWheel>',lambda e:canvas.yview_scroll(-1 if e.delta>0 else 1,'units'))

    def save(self):
        if self.proc:
            return False
        try:
            self.cat.save(self.key,self.value())
        except Exception as e:
            messagebox.showerror('Falha ao salvar',str(e))
            return False
        self.filter()
        self.status.config(text='Trecho salvo. Gere o disco para testar a mudança.')
        return True

    def compile(self):
        if self.proc or not self.confirm():
            return
        cmd = [sys.executable]+([] if frozen else [__file__])+['--gerar']
        self.proc = subprocess.Popen(cmd,cwd=base,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        for widget in (self.savebtn,self.build,self.box,self.list):
            widget.config(state='disabled')
        self.status.config(text='Gerando e conferindo o disco…')
        self.poll()

    def poll(self):
        if self.proc.poll() is None:
            self.root.after(300,self.poll)
            return
        ok = self.proc.returncode==0
        self.proc = None
        for widget in (self.savebtn,self.build,self.box,self.list):
            widget.config(state='normal')
        self.filter()
        self.status.config(text='Disco e patch verificados. Abra Edicoes/The-Conveni-PTBR.cue.' if ok else 'Falha na geração. Consulte Edicoes/compilacao.txt.')
        if not ok and log.exists():
            messagebox.showerror('Erro de compilação',log.read_text('utf8')[-650:])

    def close(self):
        if not self.proc and self.confirm():
            self.root.destroy()


if __name__=='__main__':
    if '--gerar' in sys.argv:
        log.parent.mkdir(exist_ok=True)
        with log.open('w',encoding='utf8') as stream, contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            try:
                cat=Catalogo()
                for key in cat.rows:
                    err=cat.check(key,cat.get(key))[1]
                    if err:raise ValueError(key+' — '+err)
                import compilar
            except Exception:
                traceback.print_exc()
                sys.exit(1)
    else:
        root = tk.Tk()
        try:
            app = Editor(root)
        except Exception as e:
            root.withdraw()
            messagebox.showerror('Erro ao abrir o catálogo',str(e))
            sys.exit(1)
        if '--teste' in sys.argv:
            root.withdraw()
            root.update()
            assert len(app.keys)==639
            app.query.set('licenca')
            assert app.keys
            app.query.set('')
            app.box.insert('end','@')
            app.update()
            assert app.cat.check(app.key,app.value())[1]
            app.show()
            root.destroy()
        else:
            root.mainloop()
