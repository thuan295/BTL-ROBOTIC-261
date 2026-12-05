// Pure text operations shared by the LCD and physical INSERT/MODIFY/DELETE keys.
const isEnd=text=>/^\s*(?:\d{4}\s+)?END\s*(?:'.*)?$/i.test(text||'');
export function commitLine(source, cursor, instruction, action) {
  const rows=source.split('\n'), index=Math.max(0,Math.min(rows.length-1,cursor-1));
  // TN p.14: an instruction is inserted after the cursor line, never after END.
  if(action==='INSERT'&&rows.slice(0,index+1).some(isEnd)) return {source,line:cursor,error:'Không INSERT sau END; chọn dòng phía trên END.'};
  if(action==='INSERT') rows.splice(index+1,0,instruction);
  else if(action==='MODIFY') rows[index]=instruction;
  else if(action==='DELETE') rows.splice(index,1);
  else return {source,line:cursor};
  return {source:rows.join('\n'),line:Math.max(1,Math.min(rows.length,index+(action==='INSERT'?2:1)))};
}
// Line-number field on the LCD: digits build a number; one that would exceed
// the JOB restarts from the pressed digit (instead of appending forever).
export function typeLineDigit(line, key, max, fresh=false) {
  if(!/^\d$/.test(key)) return line;
  const next=fresh?Number(key):Number(String(line)+key);
  return Math.max(1,next>max?Number(key)||1:next);
}
// TN p.14-15: INSERT/MODIFY of a move in TEACH records the current pose.
// 'P*' in the buffer stands for "the next free position variable".
export const nextPointId=points=>{for(let i=0;i<20;i++)if(!points.some(p=>p.id===i))return i;return null;};
export const needsPoint=text=>/^MOV[JL]\s+P\*/i.test(text||'');
export const withPoint=(text,id)=>text.replace(/P\*/i,'P'+String(id).padStart(3,'0'));
export const templates=[
  ['MOTION','MOVJ P* VJ=20'],['MOTION','MOVL P* V=100'],['MOTION','MOVJ P000 VJ=20'],['MOTION','MOVL P001 V=30'],
  ['IN/OUT','DOUT OT#(1) ON'],['IN/OUT','PULSE OT#(1) T=0.5'],['IN/OUT','DIN B016 IN#(1)'],['IN/OUT','WAIT IN#(1)=ON T=10'],
  ['CONTROL','CALL JOB:PICK-A1'],['CONTROL','JUMP *LOOP IF I000<3'],['CONTROL','*LOOP'],['CONTROL','RET'],['CONTROL','TIMER T=1'],['CONTROL','PAUSE'],['CONTROL','IF ( B000=1 ) THEN'],['CONTROL','ELSE'],['CONTROL','ENDIF'],['CONTROL','NOP'],['CONTROL','END'],
  ['ARITH','SET I000 0'],['ARITH','ADD I000 1'],['ARITH','SUB I000 1'],['ARITH','SET B000 1'],
];
