"""Bounded INFORM-like JOB interpreter. CHECK never executes I/O or arithmetic."""
import copy
import math
import operator
import re
from pathlib import Path
from .robot_program import compile_job
from ..core import timing

FOLDER=Path(__file__).resolve().parents[2]/'robot_programs'
NAME=r'[A-Z][A-Z0-9_-]{0,31}'
REGISTER=r'(?:I00[0-7]|B0(?:0\d|[12]\d|3[01]))'
VALUE=rf'(?:{REGISTER}|[+-]?\d{{1,9}})'
OPS={'=':operator.eq,'<>':operator.ne,'!=':operator.ne,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}

def filename(value):
    if not isinstance(value,str) or not re.fullmatch(NAME+r'\.jbi',value):
        raise ValueError('Tên JOB: chữ hoa, số, gạch dưới/gạch ngang, tối đa 32 ký tự và .jbi.')
    return value

def reg(text):return ('integers' if text[0]=='I' else 'bytes',int(text[1:]))
def value(text,io):
    if re.fullmatch(REGISTER,text):
        bank,index=reg(text);return io[bank][index]
    return int(text)

def condition(text):
    text=text.strip().strip('()').strip()
    if m:=re.fullmatch(r'IN#\(([1-8])\)\s*(=|<>|!=)\s*(ON|OFF)',text):return ('input',int(m[1])-1,m[2],m[3]=='ON')
    if m:=re.fullmatch(rf'({REGISTER})\s*(>=|<=|<>|!=|=|>|<)\s*({VALUE})',text):return ('register',m[1],m[2],m[3])
    raise ValueError('Điều kiện dùng IN#(1–8)=ON/OFF hoặc I000–I007/B000–B031 so sánh số/biến.')

def truth(c,io):
    return OPS[c[2]](io['inputs'][c[1]],c[3]) if c[0]=='input' else OPS[c[2]](value(c[1],io),value(c[3],io))

class JobProgram:
    def __init__(self,model,source,start,points,tool=1,name='MAIN.jbi',loader=None,validator=None,step_validator=None,parse_only=False):
        self.model,self.points,self.tool=model,copy.deepcopy(points),tool
        self.root=filename(name);self.jobs={};self.motions={};self.validator=validator;self.step_validator=step_validator
        self.loader=loader or (lambda name:(FOLDER/filename(name)).read_text(encoding='utf-8'))
        self.load(self.root,source,())
        if parse_only:return
        self.preflight(start)
        self.reset()

    def load(self,name,source=None,parents=()):
        if name in self.jobs:return
        if len(self.jobs)>=16:raise ValueError('Tối đa 16 JOB trong một chương trình.')
        if source is None:
            try:source=self.loader(name)
            except (OSError,KeyError) as exc:raise ValueError('Không tìm thấy JOB '+name) from exc
        if not isinstance(source,str) or len(source)>12000 or len(source.splitlines())>250:raise ValueError(name+': tối đa 250 dòng / 12000 ký tự.')
        rows=[];labels={};blocks=[];calls=[];errors=[]
        for line,raw in enumerate(source.splitlines(),1):
            text=re.sub(r'^\s*\d{4}\s+','',raw).replace('‘',"'").split("'",1)[0].strip().upper()
            if not text:continue
            node={'line':line,'text':text,'op':'simple','condition':None}
            try:
                if text.startswith('IF ') and text.endswith(' THEN'):
                    node.update(op='if',condition=condition(text[3:-5]));blocks.append({'branches':[len(rows)],'else':None})
                elif text.startswith('ELSEIF ') and text.endswith(' THEN'):
                    if not blocks or blocks[-1]['else'] is not None:raise ValueError('ELSEIF không có IF tương ứng.')
                    node.update(op='elseif',condition=condition(text[7:-5]));blocks[-1]['branches'].append(len(rows))
                elif text=='ELSE':
                    if not blocks or blocks[-1]['else'] is not None:raise ValueError('ELSE không có IF tương ứng.')
                    node['op']='else';blocks[-1]['else']=len(rows)
                elif text=='ENDIF':
                    if not blocks:raise ValueError('ENDIF không có IF tương ứng.')
                    node['op']='label';block=blocks.pop();end=len(rows)+1
                    for i,index in enumerate(block['branches']):
                        rows[index]['false']=block['branches'][i+1] if i+1<len(block['branches']) else block['else']+1 if block['else'] is not None else end
                        rows[index]['end']=end
                    if block['else'] is not None:rows[block['else']]['end']=end
                else:
                    parts=re.split(r'\s+IF\s+',text,maxsplit=1)
                    base=parts[0]
                    if len(parts)>1:node['condition']=condition(parts[1])
                    if re.fullmatch(r'\*'+NAME,base):node['op']='label';labels[base]=len(rows)
                    elif m:=re.fullmatch(r'(CALL|JUMP) JOB:\s*('+NAME+r')',base):
                        node.update(op=m[1].lower(),job=m[2]+'.jbi');calls.append((node['job'],line))
                    elif m:=re.fullmatch(r'JUMP (\*'+NAME+r')',base):node.update(op='jump_label',label=m[1])
                    elif base in ('RET','END','PAUSE'):node['op']=base.lower()
                    elif m:=re.fullmatch(r'PULSE OT#\(([1-8])\) T=([\d.]+)',base):
                        seconds=float(m[2])
                        if not .05<=seconds<=60:raise ValueError('PULSE: T từ 0.05 đến 60 giây.')
                        node.update(op='pulse',index=int(m[1])-1,seconds=seconds)
                    elif m:=re.fullmatch(rf'DIN ({REGISTER}) IN#\(([1-8])\)',base):node.update(op='din',dst=m[1],index=int(m[2])-1)
                    elif m:=re.fullmatch(rf'DOUT OT#\(([1-8])\) ({REGISTER})',base):node.update(op='output',index=int(m[1])-1,value=m[2])
                    elif m:=re.fullmatch(rf'WAIT IN#\(([1-8])\)=({REGISTER})(?: T=([\d.]+))?',base):
                        seconds=float(m[3]) if m[3] else None
                        if seconds is not None and not .05<=seconds<=60:raise ValueError('WAIT: T từ 0.05 đến 60 giây.')
                        node.update(op='wait_register',index=int(m[1])-1,value=m[2],seconds=seconds)
                    elif m:=re.fullmatch(rf'(SET|ADD|SUB|MUL|DIV|AND|OR) ({REGISTER})(?:\s*=\s*|\s+)({VALUE})',base):node.update(op='arith',arithmetic=m[1],dst=m[2],value=m[3])
                    elif m:=re.fullmatch(rf'(INC|DEC|CLEAR) ({REGISTER})',base):node.update(op='arith',arithmetic={'INC':'ADD','DEC':'SUB','CLEAR':'SET'}[m[1]],dst=m[2],value='0' if m[1]=='CLEAR' else '1')
                    else:
                        # PL=0 is an exact stop. Blending must not be silently ignored.
                        base=re.sub(r' PL=0(?:\.0*)?$','',base)
                        node['text']=base
                        compile_job(self.model,base+'\nEND',self.model.home,self.points,tool=self.tool) if not base.startswith(('MOVJ ','MOVL ')) else None
                        if not re.fullmatch(r'(MOVJ|MOVL) (HOME|P\d{3}|J=[+0-9.,-]+) (VJ|V)=\d+(?:\.\d+)?',base) and base.startswith(('MOVJ ','MOVL ')):
                            raise ValueError('Cú pháp MOVJ/MOVL không hợp lệ; chỉ hỗ trợ dừng chính xác PL=0.')
                        node['op']='motion' if base.startswith(('MOVJ ','MOVL ')) else 'simple'
                    if node['condition'] and node['op'] in ('label','end'):raise ValueError('Nhãn và END không dùng IF hậu tố.')
                rows.append(node)
            except (ValueError,OverflowError) as exc:
                # Collect every line error (as the pendant's CHECK list), keep parsing.
                errors.append(f'{name} · Dòng {line}: {exc}')
                if len(errors)>=20:break
        if blocks:errors.append(name+': IF thiếu ENDIF.')
        if not rows or rows[-1]['op']!='end':errors.append(name+': JOB phải kết thúc bằng END.')
        ends=[n['line'] for n in rows[:-1] if n['op']=='end']
        if ends:errors.append(f'{name} · Dòng {ends[0]}: Có lệnh sau END.')
        for n in rows:
            if n['op']=='jump_label':
                if n['label'] not in labels:errors.append(f'{name} · Dòng {n["line"]}: không có nhãn {n["label"]}.')
                else:n['target']=labels[n['label']]
        if errors:
            raise ValueError(errors[0] if len(errors)==1 else f'{len(errors)} lỗi:\n'+'\n'.join(errors))
        self.jobs[name]={'rows':rows,'source':source}
        for child,line in calls:
            try:self.load(child,parents=(*parents,name))
            except ValueError as exc:raise ValueError(f'{name} · Dòng {line}: {exc}') from exc

    def transitions(self,job,pc,stack,take=True):
        n=self.jobs[job]['rows'][pc];op=n['op'];next_pc=pc+1
        if not take:return job,n.get('false',next_pc),stack
        if op=='call':return n['job'],0,(*stack,(job,next_pc))
        if op=='jump':return n['job'],0,stack
        if op=='jump_label':return job,n['target'],stack
        if op in ('ret','end'):
            return (*stack[-1],stack[:-1]) if stack else None
        return job,next_pc,stack

    @staticmethod
    def key(job,pc,q):return job,pc,tuple(round(v,9) for v in q)

    def motion(self,job,pc,start):
        key=self.key(job,pc,start)
        if key not in self.motions:
            n=self.jobs[job]['rows'][pc]
            try:
                steps,_,_=compile_job(self.model,n['text']+'\nEND',start,self.points,tool=self.tool)
                item=steps[0]
                if self.step_validator:item['certificate']=self.step_validator(start,item)
                elif self.validator:item['certificate']=self.validator(start,item['q'],item.get('samples'))
                self.motions[key]=item
            except ValueError as exc:raise ValueError(f'{job} · Dòng {n["line"]}: {exc}') from exc
        return copy.deepcopy(self.motions[key])

    def preflight(self,start):
        pending=[(self.root,0,(),start.copy())];seen=set()
        while pending:
            job,pc,stack,q=pending.pop()
            if len(stack)>16:raise ValueError('CALL vượt 16 mức hoặc có vòng gọi đệ quy.')
            key=(self.key(job,pc,q),stack)
            if key in seen:continue
            seen.add(key)
            if len(seen)>3000:raise ValueError('JOB có quá nhiều nhánh; chia chương trình nhỏ hơn.')
            rows=self.jobs[job]['rows']
            if pc>=len(rows):continue
            n=rows[pc];op=n['op']
            result=self.motion(job,pc,q)['q'] if op=='motion' else q
            for take in ((True,False) if n['condition'] else (True,)):
                dest=self.transitions(job,pc,stack,take)
                if dest:pending.append((*dest,result if take else q))
            # Conservative extra edge: taken IF blocks may skip ELSE/ELSEIF.
            if op in ('if','elseif','else') and n.get('end') is not None:pending.append((job,n['end'],stack,q))

    def reset(self):
        self.job,self.pc,self.stack=self.root,0,()
        self.pending=False;self.finished=False;self.error=None
        self.line=None;self.branch_entries=set()

    def data_step(self,e,n):
        op=n['op']
        if op in ('output','wait_register'):
            current=value(n['value'],e.io)
            if current not in (0,1):raise ValueError('Biến dùng cho I/O phải bằng 0 hoặc 1.')
            data={'kind':'output' if op=='output' else 'wait','index':n['index'],'value':bool(current)}
            if op=='wait_register':data.update(register=n['value'],timeout=n['seconds'])
            return {'q':e.q.copy(),'phase':n['text'],'kind':'DOUT' if op=='output' else 'WAIT','duration':.05,'io':data,'action':None,'samples':None,'bolt_id':None,'line':0}
        if op=='pulse':
            return {'q':e.q.copy(),'phase':n['text'],'kind':'PULSE','duration':n['seconds'],'io':{'kind':'pulse','index':n['index']},'action':None,'samples':None,'bolt_id':None,'line':0}
        if op in ('arith','din'):
            bank,index=reg(n['dst']);old=e.io[bank][index]
            b=int(e.io['inputs'][n['index']]) if op=='din' else value(n['value'],e.io)
            a=n.get('arithmetic','SET')
            if a=='DIV' and b==0:raise ValueError('Không thể chia cho 0.')
            new={'SET':lambda:b,'ADD':lambda:old+b,'SUB':lambda:old-b,'MUL':lambda:old*b,'DIV':lambda:math.trunc(old/b),'AND':lambda:old&b,'OR':lambda:old|b}[a]()
            if not (0<=new<=255 if bank=='bytes' else -999999999<=new<=999999999):raise ValueError('Thanh ghi vượt giới hạn; giá trị cũ được giữ nguyên.')
            return {'q':e.q.copy(),'phase':n['text'],'kind':a,'duration':.05,'io':{'kind':'register','bank':bank,'index':index,'value':new},'action':None,'samples':None,'bolt_id':None,'line':0}
        return compile_job(self.model,(n['text'] if op=='simple' else 'NOP')+'\nEND',e.q,self.points,tool=self.tool)[0][0]

    def drive(self,e):
        if e.status!='running' or e.active or e.steps or self.finished:return
        if self.pending:
            self.pending=False
            if e.single_step:e.status='held';return
        for _ in range(64):
            if self.pc>=len(self.jobs[self.job]['rows']):self.finished=True;e.status='completed';e.current_line=None;return
            n=self.jobs[self.job]['rows'][self.pc];op=n['op'];self.line=n['line']
            try:
                if op in ('elseif','else') and (self.job,self.pc) not in self.branch_entries:
                    self.pc=n['end'];continue
                self.branch_entries.discard((self.job,self.pc))
                take=not n['condition'] or truth(n['condition'],e.io)
                if not take:
                    self.pc=n.get('false',self.pc+1)
                    self.branch_entries.add((self.job,self.pc));continue
                if op in ('if','elseif','else','label'):
                    self.pc+=1;continue
                item=self.motion(self.job,self.pc,e.q) if op=='motion' else self.data_step(e,n)
                current_job=self.job;current_line=self.line
                dest=self.transitions(self.job,self.pc,self.stack)
                if dest:self.job,self.pc,self.stack=dest
                else:self.pc=len(self.jobs[self.job]['rows'])
                if op=='pause':e.status='held';e.phase='PAUSE';return
                if op in ('end','ret') and not dest:self.finished=True;e.status='completed';e.current_line=None;return
                item.update(job=current_job,job_line=current_line,line=current_line-1)
                e.steps.append(item);self.pending=True;return
            except ValueError as exc:
                self.error=f'{self.job} · Dòng {self.line}: {exc}';e.status='held';e.phase=self.error;e.log(self.error);return
        self.error=f'{self.job} · Dòng {self.line}: vòng lặp không có chuyển động/TIMER.'
        e.status='held';e.phase=self.error;e.log(self.error)
