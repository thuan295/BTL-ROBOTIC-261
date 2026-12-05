import React, { forwardRef, useImperativeHandle, useRef, useState } from 'react';

// Thanh ghi nguyên thuộc phiên Python; giá trị nhập giữ riêng đến khi ENTER.
export const PendantRegisters = forwardRef(function PendantRegisters({ io, send, locked }, ref) {
  const [index, setIndex] = useState(0), [draft, setDraft] = useState('0');
  const [bank,setBank]=useState('integers');
  const input = useRef(null);
  const values=io[bank]||[],prefix=bank==='integers'?'I':'B',page=Math.floor(index/8);
  function select(next) {const value=Math.max(0,Math.min(values.length-1,next));setIndex(value);setDraft(String(values[value]));}
  async function commit() {if(!locked && /^-?\d{1,9}$/.test(draft))await send(bank==='integers'?'integer_set':'byte_set',{index,value:Number(draft)});}
  useImperativeHandle(ref,()=>({key(key){
    if(key==='↑'||key==='BWD')select(index-1);
    else if(key==='↓')select(index+1);
    else if(key==='PAGE')select((index+8)%values.length);
    else if(key==='←'||key==='→'){input.current?.focus();const position=Math.max(0,Math.min(draft.length,(input.current?.selectionStart||0)+(key==='←'?-1:1)));input.current?.setSelectionRange(position,position);}
    else if(key==='CANCEL')setDraft(String(values[index]));
    else if(key==='SELECT'||key==='AREA')input.current?.focus();
    else if(key==='ENTER'||key==='MODIFY')commit();
    else if(key==='DELETE'&&!locked)setDraft('0');
    else if(/^[0-9-]$/.test(key)&&!locked)setDraft(value=>(value==='0'?key:value+key).slice(0,10));
  }}));
  return <section><h3>VARIABLE / {bank==='integers'?'INTEGER':'BYTE'}</h3><label>Loại biến <select aria-label="Loại thanh ghi" value={bank} onChange={e=>{setBank(e.target.value);setIndex(0);setDraft(String(io[e.target.value][0]));}}><option value="integers">I000–I007</option><option value="bytes">B000–B031</option></select></label><p className="pendant-hint">Chọn biến, nhập số và ENTER. Byte: 0–255. Integer: ±999999999. DIN đọc IN vào biến; SET/ADD/SUB và điều kiện JOB dùng giá trị sống.</p>
    <div className="tp-register-list">{values.slice(page*8,page*8+8).map((value,k)=>{const i=page*8+k;return <button key={i} aria-pressed={i===index} onClick={()=>select(i)}><span>{prefix}{String(i).padStart(3,'0')}</span><b>{value}</b></button>;})}</div>
    {bank==='bytes'&&<div className="code-actions">{[0,1,2,3].map(p=><button key={p} aria-pressed={page===p} onClick={()=>select(p*8)}>{p*8}–{p*8+7}</button>)}</div>}
    <label className="tp-register-entry">{prefix}{String(index).padStart(3,'0')}<input ref={input} aria-label="Giá trị thanh ghi" value={draft} maxLength={10} disabled={locked} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==='Enter')commit();}}/><button disabled={locked||!/^[-]?\d{1,9}$/.test(draft)} onClick={commit}>ENTER</button></label>
  </section>;
});

// Input có thể thay đổi trong lúc WAIT; output chỉ được can thiệp khi đã HOLD/dừng.
export function PendantIO({ io, send, locked, active, remote }) {
  return <section><h3>IN / OUT · TÍN HIỆU MÔ PHỎNG</h3><p className="pendant-hint">Nhấn IN để giả lập cảm biến cho WAIT IN#. OT là đầu ra DOUT. Các bit không điều khiển thiết bị thật hoặc tự động thay đổi trạng thái pin.</p>
    <div className="tp-io-grid">{['inputs','outputs'].map(bank=><div key={bank}><h4>{bank==='inputs'?'INPUT / IN#':'OUTPUT / OT#'}</h4>{io[bank].map((on,i)=><button key={i} aria-label={`${bank==='inputs'?'IN':'OT'} ${i+1}`} aria-pressed={on} disabled={locked||remote||(bank==='outputs'&&active)} onClick={()=>send('io_set',{bank,index:i,value:!on})}><span><i className={on?'on':''}/>{bank==='inputs'?'IN':'OT'}#({i+1})</span><b>{on?'ON':'OFF'}</b></button>)}</div>)}</div>
  </section>;
}
