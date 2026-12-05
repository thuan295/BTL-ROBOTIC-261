import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';
import {describeControl} from './controlHelp';

export default function ControlHelp({state, offline, busy}) {
  const latest=useRef({state,offline,busy}),target=useRef(null),box=useRef(null),visible=useRef(false);
  const [help,setHelp]=useState(null),[position,setPosition]=useState({left:12,top:12});
  latest.current={state,offline,busy};
  function refresh(element) {
    if(!element?.isConnected){setHelp(null);return;}
    const label=element.matches('button,summary,[role="button"]') ? element.textContent.trim() : element.getAttribute('aria-label') || element.closest('label')?.firstChild?.textContent.trim();
    const info={label,ariaLabel:element.getAttribute('aria-label'),disabled:element.disabled || element.getAttribute('aria-disabled')==='true',tag:element.tagName.toLowerCase(),type:element.type,help:element.dataset.controlHelp,offline:latest.current.offline,busy:latest.current.busy,
      inCode:!!element.closest('.robot-code') || !!Array.from(document.querySelectorAll('.robot-code')).find(node=>!node.closest('[hidden]')),
      inRegisters:!!document.querySelector('.tp-register-list'),
      codeLine:!!element.closest('.code-monitor'),
      section:element.closest('section')?.querySelector('h3,.pendant-section-title')?.textContent.trim()};
    const next=describeControl(info,latest.current.state);
    setHelp(previous=>JSON.stringify(previous)===JSON.stringify(next)?previous:next);
  }
  useEffect(()=>{
    let hideTimer;
    function dismiss(){
      clearTimeout(hideTimer);
      visible.current=false;target.current?.removeAttribute('aria-describedby');setHelp(null);
    }
    function hide(){dismiss();target.current=null;}
    function show(event){
      if(event.pointerType==='touch')return;
      const element=event.target instanceof Element?event.target.closest('#root button, #root [role="button"], #root input, #root select, #root textarea, #root summary'):null;
      // Keep the same target after timeout/click so polling or pointer movement
      // cannot immediately reopen a dismissed tip. Leave and re-enter to see it again.
      if(element===target.current)return;
      hide();if(!element)return;
      target.current=element;
      visible.current=true;element.setAttribute('aria-describedby','control-help');refresh(element);
      hideTimer=setTimeout(dismiss,2000);
    }
    function leave(event){
      if(target.current?.contains(event.target)&&!(event.relatedTarget instanceof Node&&target.current.contains(event.relatedTarget)))hide();
    }
    function key(event){if(event.key==='Escape')dismiss();}
    document.addEventListener('pointerover',show,true);
    document.addEventListener('pointermove',show,true);
    document.addEventListener('pointerout',leave,true);
    document.addEventListener('pointerdown',dismiss,true);
    document.addEventListener('focusin',show,true);
    document.addEventListener('focusout',hide,true);
    document.addEventListener('keydown',key,true);
    window.addEventListener('scroll',hide,true);window.addEventListener('blur',hide);window.addEventListener('resize',hide);
    return()=>{hide();document.removeEventListener('pointerover',show,true);document.removeEventListener('pointermove',show,true);document.removeEventListener('pointerout',leave,true);document.removeEventListener('pointerdown',dismiss,true);document.removeEventListener('focusin',show,true);document.removeEventListener('focusout',hide,true);document.removeEventListener('keydown',key,true);window.removeEventListener('scroll',hide,true);window.removeEventListener('blur',hide);window.removeEventListener('resize',hide);};
  },[]);
  useEffect(()=>{if(visible.current&&target.current)refresh(target.current);},[state,offline,busy]);
  useLayoutEffect(()=>{
    if(!help||!target.current||!box.current)return;
    const button=target.current.getBoundingClientRect(),tip=box.current.getBoundingClientRect();
    const right=Math.max(8,window.innerWidth-tip.width-8),bottom=Math.max(8,window.innerHeight-tip.height-8);
    const left=Math.max(8,Math.min(button.left+(button.width-tip.width)/2,right));
    const sideTop=Math.max(8,Math.min(button.top+(button.height-tip.height)/2,bottom));
    // Anchor to the hovered control; flip above or beside it at viewport edges.
    const candidates=[{left,top:button.bottom+8},{left,top:button.top-tip.height-8},
      {left:button.left-tip.width-8,top:sideTop},{left:button.right+8,top:sideTop}];
    const clear=candidates.find(p=>p.left>=8&&p.left<=right&&p.top>=8&&p.top<=bottom);
    setPosition(clear||{left,top:Math.max(8,Math.min(button.bottom+8,bottom))});
  },[help]);
  return help?createPortal(<div ref={box} id="control-help" role="tooltip" className="control-help" style={position}>
    <strong>{help.title}</strong><span>{help.description}</span>
    {help.disabledReason&&<b>Đang khóa: {help.disabledReason}</b>}
    <small>{help.context}</small>
  </div>,document.body):null;
}
