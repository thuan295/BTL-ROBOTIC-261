import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {createPortal} from 'react-dom';
import {describeControl} from './controlHelp';

export default function ControlHelp({state, offline, busy}) {
  const latest=useRef({state,offline,busy}),target=useRef(null),box=useRef(null);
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
    function hide(){target.current?.removeAttribute('aria-describedby');target.current=null;setHelp(null);}
    function show(event){
      const element=event.target instanceof Element?event.target.closest('#root button, #root [role="button"], #root input, #root select, #root textarea, #root summary'):null;
      if(element===target.current)return;
      hide();if(!element)return;
      target.current=element;element.setAttribute('aria-describedby','control-help');refresh(element);
    }
    function key(event){if(event.key==='Escape')hide();}
    document.addEventListener('pointerover',show,true);
    document.addEventListener('pointermove',show,true); // Covers disabled native controls.
    document.addEventListener('focusin',show,true);
    document.addEventListener('focusout',hide,true);
    document.addEventListener('keydown',key,true);
    window.addEventListener('scroll',hide,true);window.addEventListener('blur',hide);
    return()=>{hide();document.removeEventListener('pointerover',show,true);document.removeEventListener('pointermove',show,true);document.removeEventListener('focusin',show,true);document.removeEventListener('focusout',hide,true);document.removeEventListener('keydown',key,true);window.removeEventListener('scroll',hide,true);window.removeEventListener('blur',hide);};
  },[]);
  useEffect(()=>{if(target.current)refresh(target.current);},[state,offline,busy]);
  useLayoutEffect(()=>{
    if(!help||!target.current||!box.current)return;
    const button=target.current.getBoundingClientRect(),tip=box.current.getBoundingClientRect();
    const left=Math.max(8,Math.min(button.left,window.innerWidth-tip.width-8));
    const top=button.bottom+8+tip.height<=window.innerHeight-8?button.bottom+8:Math.max(8,button.top-tip.height-8);
    setPosition({left,top});
  },[help]);
  return help?createPortal(<div ref={box} id="control-help" role="tooltip" className="control-help" style={position}>
    <strong>{help.title}</strong><span>{help.description}</span>
    {help.disabledReason&&<b>Đang khóa: {help.disabledReason}</b>}
    <small>{help.context}</small>
  </div>,document.body):null;
}
