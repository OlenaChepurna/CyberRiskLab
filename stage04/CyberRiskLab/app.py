"""CyberRiskLab desktop research application (Tkinter, offline)."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import date, timedelta
import threading, queue, json, traceback
from core import load_events, compare, export_results, digest

ROOT=Path(__file__).resolve().parent
UA={'FIFO':'FIFO','EDF':'EDF','Adaptive EDF':'Адаптивна EDF','Rolling optimization':'Рухомий горизонт'}
class App(tk.Tk):
    def __init__(self):
        super().__init__();self.title('CyberRiskLab 1.0 | Лабораторія кіберризиків');self.geometry('1100x720');self.minsize(780,560)
        self.configure(bg='#eef3f8');self.style=ttk.Style(self);self.style.theme_use('clam')
        self.style.configure('TFrame',background='#eef3f8');self.style.configure('TLabel',background='#eef3f8',font=('Segoe UI',10));self.style.configure('TButton',font=('Segoe UI',10),padding=7);self.style.configure('Treeview',rowheight=27,font=('Segoe UI',10));self.style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'))
        self.events=None;self.results=None;self.last_params=None;self.last_source=None;self.last_digest=None;self.busy=False;self.messages=queue.Queue()
        self.source=tk.StringVar(value=str(ROOT/'data'/'03_02_KEV_catalogue_events.csv'))
        self.start=tk.StringVar(value='2025-02-03');self.end=tk.StringVar(value='2025-12-28');self.b=tk.StringVar(value='1');self.k=tk.StringVar(value='3');self.r=tk.StringVar(value='2');self.gamma=tk.StringVar(value='0.9');self.status=tk.StringVar(value='Готово. Вбудовано історію офіційного KEV.')
        head=tk.Frame(self,bg='#20364c',height=74);head.pack(fill='x');tk.Label(head,text='CyberRiskLab',font=('Segoe UI',22,'bold'),bg='#20364c',fg='white').pack(anchor='w',padx=22,pady=(10,0));tk.Label(head,text='Математичне моделювання та адаптивна оптимізація кіберризиків',font=('Segoe UI',10),bg='#20364c',fg='#d1e3f4').pack(anchor='w',padx=24,pady=(0,12))
        tabs=ttk.Notebook(self);tabs.pack(fill='both',expand=True,padx=14,pady=14)
        self.data=ttk.Frame(tabs,padding=16);self.exp=ttk.Frame(tabs,padding=16);self.out=ttk.Frame(tabs,padding=16);self.help=ttk.Frame(tabs,padding=16)
        for f,n in [(self.data,'1. Дані'),(self.exp,'2. Експеримент'),(self.out,'3. Результати'),(self.help,'4. Довідка')]:tabs.add(f,text=n)
        self.tabs=tabs
        ttk.Label(self.data,text='Історія каталогу KEV (CSV)',font=('Segoe UI',15,'bold')).pack(anchor='w',pady=(0,12))
        line=ttk.Frame(self.data);line.pack(fill='x');ttk.Entry(line,textvariable=self.source).pack(side='left',fill='x',expand=True);ttk.Button(line,text='Вибрати файл',command=self.pick).pack(side='left',padx=6);ttk.Button(line,text='Перевірити',command=self.validate).pack(side='left')
        self.data_text=tk.Text(self.data,height=14,wrap='word',font=('Segoe UI',11),bg='white',relief='flat');self.data_text.pack(fill='both',expand=True,pady=16);self.data_text.configure(state='disabled')
        ttk.Label(self.exp,text='Параметри дослідницького сценарію',font=('Segoe UI',15,'bold')).grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,14))
        for i,(name,var) in enumerate([('Початок (понеділок, РРРР-ММ-ДД)',self.start),('Кінець (неділя, РРРР-ММ-ДД)',self.end),('Базова спроможність, завдань/добу',self.b),('Тижневий резерв, завдань',self.k),('Макс. додатково за добу',self.r),('Квантиль резервування (0–1)',self.gamma)],1):
            ttk.Label(self.exp,text=name).grid(row=i,column=0,sticky='w',pady=7,padx=(0,16));ttk.Entry(self.exp,textvariable=var,width=25).grid(row=i,column=1,sticky='ew',pady=7)
        ttk.Label(self.exp,text='Параметри ресурсів є сценарними, не виміряними трудовитратами.',wraplength=700).grid(row=7,column=0,columnspan=2,sticky='w',pady=12)
        btn=ttk.Frame(self.exp);btn.grid(row=8,column=0,columnspan=2,sticky='w')
        self.go=ttk.Button(btn,text='Запустити 4 стратегії',command=self.start_run);self.go.pack(side='left',padx=(0,8))
        ttk.Button(btn,text='Зберегти параметри',command=self.save_params).pack(side='left',padx=4);ttk.Button(btn,text='Відкрити параметри',command=self.open_params).pack(side='left',padx=4)
        ttk.Button(self.exp,text='Період перевірки 2026',command=lambda:(self.start.set('2026-01-05'),self.end.set('2026-11-29'))).grid(row=9,column=0,sticky='w',pady=10)
        self.exp.columnconfigure(1,weight=1)
        self.tree=ttk.Treeview(self.out,columns=('p','a','c','m','t','e','r','u'),show='headings',height=5)
        for k,n,w in [('p','Стратегія',170),('a','Надійшло',75),('c','Виконано',75),('m','Прострочено',95),('t','Простр. дні',95),('e','Експоз. дні',95),('r','Залишок',75),('u','Резерв',75)]:
            self.tree.heading(k,text=n);self.tree.column(k,width=w,anchor='w' if k=='p' else 'e')
        self.tree.pack(fill='x');self.canvas=tk.Canvas(self.out,bg='white',highlightthickness=0,height=230);self.canvas.pack(fill='both',expand=True,pady=12);self.canvas.bind('<Configure>',lambda e:self.draw())
        ttk.Button(self.out,text='Експорт CSV + JSON + графік SVG',command=self.export).pack(anchor='e')
        ttk.Label(self.help,text='Про застосунок',font=('Segoe UI',16,'bold')).pack(anchor='w')
        ttk.Label(self.help,text='1. Перевірте CSV у вкладці «Дані».\n2. Задайте повні календарні тижні та ресурсні обмеження.\n3. Запустіть чотири стратегії.\n4. Експортуйте результати і маніфест відтворюваності.\n\nДжерело: історія CISA KEV, фактичні версії CSV.\nПочаткова черга порожня; кожен CVE — умовна операція.\nРезультати є контрфактичним плануванням, не фактичними виправленнями чи збитками.\nДля інших наборів потрібен сумісний формат подій; імпорт довільних CVE/EuRepoC не реалізовано.',wraplength=780,justify='left').pack(anchor='w',pady=15)
        ttk.Label(self,textvariable=self.status,wraplength=1000).pack(fill='x',padx=20,pady=(0,10))
        self.after(100,self.poll);self.after(150,self.validate)
    def pick(self):
        p=filedialog.askopenfilename(filetypes=[('CSV','*.csv'),('Усі файли','*')])
        if p:self.source.set(p);self.validate()
    def validate(self):
        if self.busy:return
        try:
            self.events=load_events(self.source.get());counts={}
            for _,_,_,kind,_ in self.events:counts[kind]=counts.get(kind,0)+1
            msg='Перевірка пройдена\n\nЗаписів подій: '+str(len(self.events))+'\n'+'\n'.join(f'{k}: {v}' for k,v in counts.items())+'\n\nПеріод: '+str(min(x[0] for x in self.events))+' — '+str(max(x[0] for x in self.events))+'\nSHA-256: '+digest(self.source.get())
            self.data_text.configure(state='normal');self.data_text.delete('1.0','end');self.data_text.insert('1.0',msg);self.data_text.configure(state='disabled');self.status.set('Дані перевірено.')
        except Exception as e:self.events=None;messagebox.showerror('Помилка даних',str(e))
    def parameters(self):
        return dict(start=self.start.get(),end=self.end.get(),b=int(self.b.get()),k=int(self.k.get()),rmax=int(self.r.get()),gamma=float(self.gamma.get()))
    def save_params(self):
        try:
            p=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
            if p:Path(p).write_text(json.dumps(self.parameters(),indent=2),encoding='utf8')
        except Exception as e:messagebox.showerror('Помилка',str(e))
    def open_params(self):
        p=filedialog.askopenfilename(filetypes=[('JSON','*.json')])
        if p:
            try:
                v=json.loads(Path(p).read_text(encoding='utf8'))
                for a,k in [(self.start,'start'),(self.end,'end'),(self.b,'b'),(self.k,'k'),(self.r,'rmax'),(self.gamma,'gamma')]:a.set(str(v[k]))
            except Exception as e:messagebox.showerror('Помилка',str(e))
    def start_run(self):
        if self.busy:return
        try:
            p=self.parameters();source=self.source.get();events=load_events(source)
            a=date.fromisoformat(p['start']);b=date.fromisoformat(p['end']);source_digest=digest(source)
        except Exception as e:messagebox.showerror('Помилка',str(e));return
        self.busy=True;self.go.configure(state='disabled');self.status.set('Виконується розрахунок. Зачекайте...')
        def work():
            try:self.messages.put(('ok',compare(events,a,b,p['b'],p['k'],p['rmax'],p['gamma']),p,source,source_digest))
            except Exception as e:self.messages.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:
            m=self.messages.get_nowait();self.busy=False;self.go.configure(state='normal')
            if m[0]=='error':self.status.set('Помилка розрахунку');messagebox.showerror('Помилка',m[1])
            else:
                self.results,self.last_params,self.last_source,self.last_digest=m[1:];self.tree.delete(*self.tree.get_children())
                for r in self.results:self.tree.insert('', 'end',values=(UA[r['policy']],r['arrivals'],r['completed'],r['missed'],r['overdue_days'],r['exposure_days'],r['remaining'],r['reserve_used']))
                self.tabs.select(self.out);self.draw();self.status.set('Розрахунок завершено. Результати готові до експорту.')
        except queue.Empty:pass
        self.after(100,self.poll)
    def draw(self):
        c=self.canvas;c.delete('all')
        if not self.results:return
        w=max(c.winfo_width(),250);h=max(c.winfo_height(),180);maxv=max(1,max(r['exposure_days'] for r in self.results));base=h-45
        c.create_text(15,15,text='Накопичена експозиція (вразливість-дні)',anchor='w',font=('Segoe UI',11,'bold'),fill='#20364c')
        colors=['#8294a8','#477db0','#4b9a8a','#264e73'];bw=(w-80)/4
        for i,r in enumerate(self.results):
            x=40+i*bw;v=r['exposure_days'];y=base-(base-50)*v/maxv
            c.create_rectangle(x+12,y,x+bw-12,base,fill=colors[i],outline='');c.create_text(x+bw/2,y-12,text=str(v),fill='#20364c');c.create_text(x+bw/2,base+15,text=UA[r['policy']],font=('Segoe UI',9),width=int(bw-8))
    def export(self):
        if not self.results:messagebox.showinfo('Експорт','Спочатку виконайте розрахунок.');return
        p=filedialog.askdirectory()
        if p:
            try:
                from datetime import datetime
                target=Path(p)/('CyberRiskLab_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
                if digest(self.last_source)!=self.last_digest:raise ValueError("Вхідний файл змінився. Повторіть розрахунок.")
                export_results(target,self.results,self.last_params,self.last_source)
                import html
                maxv=max(1,max(r['exposure_days'] for r in self.results));parts=['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="340" viewBox="0 0 760 340"><rect width="760" height="340" fill="white"/><text x="25" y="28" font-family="sans-serif" font-size="16">Exposure (vulnerability-days)</text>']
                for i,r in enumerate(self.results):
                    x=50+i*180;v=r['exposure_days'];h=220*v/maxv
                    parts.append(f'<rect x="{x}" y="{270-h}" width="105" height="{h}" fill="#477db0"/><text x="{x+52}" y="{260-h}" text-anchor="middle" font-size="14">{v}</text><text x="{x+52}" y="295" text-anchor="middle" font-size="12">{html.escape(r["policy"])}</text>')
                (target/'exposure.svg').write_text(''.join(parts)+'</svg>',encoding='utf8')
                self.status.set('Експорт завершено: '+str(target))
            except Exception as e:messagebox.showerror('Помилка експорту',str(e))
if __name__=='__main__':App().mainloop()
