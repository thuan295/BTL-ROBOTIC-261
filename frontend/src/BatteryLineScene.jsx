import React, {useEffect, useRef, useState} from 'react';
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {createIndustrialRobot} from './IndustrialRobot';
import {Line2} from 'three/addons/lines/Line2.js';
import {LineGeometry} from 'three/addons/lines/LineGeometry.js';
import {LineMaterial} from 'three/addons/lines/LineMaterial.js';

export default function BatteryLineScene(props) {
  const host=useRef(null), latest=useRef(props), api=useRef(null);
  const [error,setError]=useState('');latest.current=props;
  useEffect(()=>{
    let renderer,controls,observer,frame;
    const scene=new THREE.Scene(),textures=[];
    const material=(color,metalness=.3,roughness=.5)=>new THREE.MeshStandardMaterial({color,metalness,roughness});
    const steel=material('#a4bac5',.75,.3),frameMat=material('#30465b',.65),beltMat=material('#283c43',.1,.85);
      const machineBlue=material('#246caa',.6,.35),wallMat=material('#d6e0e5',.08,.85);
    const teal=material('#20aaa1'),amber=material('#f2b44c'),red=material('#dc685e'),white=material('#dbe9ed');
    const matrix=m=>new THREE.Matrix4().set(...m.flat());
    function box(parent,size,xyz,mat,radius=.006) {
      const m=new THREE.Mesh(new RoundedBoxGeometry(...size,2,radius),mat);
      m.position.set(...xyz);m.castShadow=true;m.receiveShadow=true;parent.add(m);return m;
    }
    function label(text,xyz,width=.58) {
      const canvas=document.createElement('canvas');canvas.width=1024;canvas.height=128;
      const ctx=canvas.getContext('2d');ctx.fillStyle='#102d41';ctx.fillRect(0,0,1024,128);
      ctx.fillStyle='#eefaff';ctx.font='600 48px Segoe UI';ctx.textAlign='center';ctx.fillText(text,512,82);
      const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;textures.push(texture);
      const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:texture}));sprite.position.set(...xyz);sprite.scale.set(width,width/8,1);scene.add(sprite);return sprite;
    }
    try {
      renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));
      renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;
      renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
      renderer.domElement.setAttribute('aria-label','Dây chuyền pin: hai băng tải, cảm biến, R3 cấp pin, R1 bu lông, R2 thành phẩm và thùng lỗi');
      host.current.appendChild(renderer.domElement);
      const camera=new THREE.PerspectiveCamera(39,1,.02,25);camera.up.set(0,0,1);
      controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=1;controls.maxDistance=9;controls.maxPolarAngle=Math.PI/2-.03;
      scene.add(new THREE.HemisphereLight(0xe5f6ff,0x667f8c,3));
      const sun=new THREE.DirectionalLight(0xffffff,3.5);sun.position.set(-2,-3,5);sun.castShadow=true;
      sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-4,right:4,top:4,bottom:-4,near:.1,far:12});sun.shadow.bias=-.0003;scene.add(sun);
      const parts=latest.current.state.layout.line_parts;
      for(const p of parts) {
        // Keep perimeter collision geometry in Python; omit its visual panels.
        if(p.name==='hàng rào')continue;
        let mat=steel;
        if(p.name==='sàn')mat=material('#b9cbd1',.1,.85);
        else if(p.name==='mặt băng tải')mat=beltMat;
        else if(p.name.includes('thùng lỗi'))mat=red;
        else if(p.name.includes('thùng thành phẩm'))mat=teal;
        else if(p.name.includes('chân')||p.name.includes('khung')||p.name.includes('bệ'))mat=frameMat;
        if(p.name==='khung băng tải'||p.name==='chân băng tải')mat=machineBlue;
        if(p.name.includes('chặn')||p.name.includes('xi lanh')||p.name==='cột màn sáng')mat=amber;
        if(p.name==='bộ cấp bu lông')mat=machineBlue;
        box(scene,p.size,p.xyz,mat,.004);
      }
      // Architectural backdrop stays outside the robot work envelope.
      // Machine solids and actual workpiece clearances still come from Python.
      box(scene,[5.3,4.5,.05],[.35,.15,-.10],material('#a5bac4',.05,.85));
      box(scene,[5.3,.06,2.4],[.35,2.37,1.1],wallMat);
      box(scene,[.06,4.5,2.4],[-2.32,.15,1.1],wallMat);
      box(scene,[5.3,.018,.10],[.35,2.33,.1],frameMat);
      box(scene,[.018,4.5,.10],[-2.28,.15,.1],frameMat);
      for(let x=-1.9;x<2.9;x+=.6)box(scene,[.008,.012,2.15],[x,2.33,1.15],white,.001);
      for(const x of [-1.4,-.2,1]){
        box(scene,[1.02,.025,.62],[x,2.32,1.42],frameMat);
        box(scene,[.96,.015,.56],[x,2.30,1.42],material('#9dc3d4',.3,.25));
        box(scene,[.018,.02,.56],[x,2.28,1.42],steel);
      }
      // Controller cabinet and preparation bench occupy the peripheral aisle.
      box(scene,[.42,.38,1.05],[2.65,1.60,.50],white);
      box(scene,[.37,.015,.96],[2.65,1.40,.52],steel);
      box(scene,[.18,.02,.13],[2.65,1.38,.83],frameMat);
      box(scene,[.15,.025,.09],[2.65,1.36,.83],teal);
      box(scene,[.018,.025,.16],[2.80,1.37,.50],frameMat);
      for(let i=0;i<5;i++)box(scene,[.20,.02,.008],[2.65,1.37,.20+i*.03],frameMat,.001);
      box(scene,[1.05,.45,.045],[-1.45,1.99,.72],steel);
      for(const x of [-1.9,-1])for(const y of [1.81,2.17])box(scene,[.035,.035,.72],[x,y,.34],machineBlue);
      for(const x of [-1.7,-1.35])box(scene,[.25,.23,.11],[x,1.99,.80],frameMat);
      label('ROBOTICS LAB  /  BATTERY PROCESSING',[.35,2.29,2.04],1.75);
      label('CONTROL',[2.65,1.35,1.14],.42);
      label('PREPARATION',[-1.45,1.84,1.04],.60);
      // Belt slats move only while the matching conveyor is powered.
      const slats=[];
      for(const [left,right] of [[-1.50,-.74],[-.71,.25]]) {
        const count=Math.round((right-left)/.05);
        for(let i=0;i<count;i++) {
          const m=box(scene,[.008,.425,.002],[left+(right-left)*i/count,.75,.421],steel,.001);
          slats.push({m,left,right,offset:(right-left)*i/count});
        }
        for(const x of [left+.025,right-.025]) {
          const roller=new THREE.Mesh(new THREE.CylinderGeometry(.035,.035,.46,24),steel);
          roller.position.set(x,.75,.397);scene.add(roller);
        }
      }
      // Sensor heads straddle the belt; beams change with simulated presence.
      const sensors=[];
      // Presence, inspection and the at-stop photo-eye (IN#1) in front of the stopper.
      for(const [x,z] of [[-1.18,.54],[-.55,.54],[.19,.48]]) {
        for(const y of [.48,1.02]) {
          box(scene,[.025,.025,z-.36],[x,y,(z+.36)/2-.01],frameMat);
          box(scene,[.035,.025,.045],[x,y,z],amber);
        }
        const beam=box(scene,[.004,.50,.004],[x,.75,z],new THREE.MeshBasicMaterial({color:'#f2b44c',transparent:true,opacity:.6}),.001);
        sensors.push(beam);
      }
      // Infeed light curtain. Perimeter panels and the door are not rendered.
      const curtainMat=new THREE.MeshBasicMaterial({color:'#40e4b1',transparent:true,opacity:.16,side:THREE.DoubleSide,depthWrite:false});
      const curtain=new THREE.Mesh(new THREE.PlaneGeometry(.52,1.1),curtainMat);curtain.rotation.y=Math.PI/2;curtain.position.set(-1.62,.75,.6);scene.add(curtain);
      box(scene,[.43,.12,.075],[-.55,.36,.47],frameMat);
      const pusher=box(scene,[.42,.028,.10],[-.55,.49,.47],amber);
      // Chute keeps the rejected battery above the bin rim before it descends.
      box(scene,[.45,.19,.015],[-.55,1.09,.40],steel);
      const robots={R1:createIndustrialRobot(scene,{color:'#367eae'}),
                    R2:createIndustrialRobot(scene,{color:'#21aaa0',gripper:true}),
                    R3:createIndustrialRobot(scene,{color:'#e7a443',gripper:true})};
      // Pack pool: live packs (belt / robots / fixture) plus stacked bin contents.
      const packPool=[];
      function makePack(){
        const g=new THREE.Group();scene.add(g);const mat=material('#359e95',.6,.35);
        box(g,[.4,.3,.08],[0,0,0],mat,.012);box(g,[.39,.29,.007],[0,0,.043],white);
        for(let i=0;i<7;i++)box(g,[.025,.24,.006],[-.15+i*.05,0,.049],steel,.002);
        box(g,[.06,.015,.024],[.12,-.157,0],frameMat);g.userData.mat=mat;g.visible=false;return g;
      }
      for(let i=0;i<12;i++)packPool.push(makePack());
      const fixtureParts=latest.current.state.line.fixture_parts||[];
      const fixtureMeshes=fixtureParts.map(part=>box(scene,part.size,part.xyz,part.name.includes('má kẹp')?amber:machineBlue));
      const bolts=Array.from({length:8*4},()=>{
        const b=new THREE.Mesh(new THREE.CylinderGeometry(.009,.009,.009,6),frameMat);b.rotation.x=Math.PI/2;scene.add(b);return b;
      });
      const labels=[label('01  /  CẤP PIN',[-1.1,.75,.69]),label('02  /  KIỂM TRA',[-.55,.4,.72]),
        label('R3  /  CẤP PHÔI',[.65,1.05,1.22]),label('R1  /  BU LÔNG',[.61,-.91,1.59]),
        label('R2  /  THÀNH PHẨM',[1.45,.05,1.06]),label('THÙNG LỖI',[-.55,1.43,.49]),
        label('THÙNG THÀNH PHẨM',[1.4,-1.02,.74],.66)];
      const grid=new THREE.GridHelper(4.4,32,'#7394a3','#9ab1ba');grid.rotation.x=Math.PI/2;grid.position.set(.35,0,-.017);scene.add(grid);
      for(const y of [-1.25,1.64])box(scene,[4.05,.018,.002],[.25,y,-.016],amber,.001);
      for(const x of [-1.77,2.27])box(scene,[.018,2.9,.002],[x,.19,-.016],amber,.001);
      const volumes=new THREE.Group();scene.add(volumes);let signature='';
      const collisionMat=new THREE.MeshBasicMaterial({color:'#f5ac41',wireframe:true,transparent:true,opacity:.5});
      function cameraView(view,robot) {
        let target=[.2,.2,.65],pos=[3.2,-4.4,3.4];
        if(view==='top')pos=[.2,.201,5.5];
        if(view==='front')pos=[.2,-5.1,1.5];
        if(view==='robot') {
          const mount=latest.current.state.layout.mounts[robot]||latest.current.state.layout.mounts.R1;
          target=[mount[0]/1000,mount[1]/1000,.85];pos=[target[0]+1.5,target[1]-1.8,1.8];
        }
        camera.position.set(...pos);controls.target.set(...target);controls.update();
      }
      api.current={cameraView};cameraView(latest.current.view,latest.current.selected);
      let pendingSize=null;
      observer=new ResizeObserver(entries=>{const r=entries[0].contentRect;pendingSize=[Math.max(1,r.width),Math.max(1,r.height)];});observer.observe(host.current);
      const traces=Object.fromEntries(Object.entries({R1:'#4dc5ff',R2:'#16f7a2',R3:'#ffbd38'}).map(([id,color])=>{
        const geometry=new LineGeometry();geometry.setPositions([0,0,0,0,0,0]);
        const material=new LineMaterial({color,linewidth:4,depthTest:false,transparent:false});
        const line=new Line2(geometry,material);line.frustumCulled=false;line.renderOrder=10;scene.add(line);
        return [id,{line,geometry,material,points:[],previous:null}];
      }));
      let traceEpoch='',lastElapsed=0,travel=0,previous=performance.now();
      function draw() {
        if(pendingSize){const [width,height]=pendingSize;pendingSize=null;renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();}
        const p=latest.current,s=p.state,l=s.line,f=s.station,now=performance.now(),dt=Math.min(.1,(now-previous)/1000);previous=now;
        (l.fixture_parts||[]).forEach((part,i)=>fixtureMeshes[i]?.position.set(...part.xyz));
        scene.background=new THREE.Color(p.dark?'#263d4b':'#dae8ed');grid.visible=p.grid;labels.forEach(o=>o.visible=p.labels);
        const epoch=String(p.trailReset);
        if(epoch!==traceEpoch||f.elapsed<lastElapsed-.01){Object.values(traces).forEach(t=>{t.points=[];t.previous=null;});traceEpoch=epoch;}
        lastElapsed=f.elapsed;
        for(const [id,t] of Object.entries(traces)){
          const frames=f[id.toLowerCase()+'_frames'],tip=frames[6].slice(0,3).map(r=>r[3]);
          if(!t.previous||Math.hypot(...tip.map((x,i)=>x-t.previous[i]))>.002){
            t.points.push(...tip);if(t.points.length>36000)t.points.splice(0,3);
            t.previous=tip;t.geometry.setPositions(t.points.length>=6?t.points:[...tip,...tip]);
          }
          t.material.resolution.set(renderer.domElement.clientWidth,renderer.domElement.clientHeight);
          t.line.visible=Boolean(p.trail)&&t.points.length>=6;
        }
        const packs=l.packs||[];
        for(const [id,robot] of Object.entries(robots))robot.update(f[id.toLowerCase()+'_frames'].map(matrix),{
          selected:p.selected===id,showAxes:p.axes,showDH:p.dh,holding:packs.some(x=>x.owner===id),grip:l.grip?.[id],
          turning:id==='R1'&&s.tool_turning,direction:1});
        // Live packs, then finished stack and reject bin contents.
        const shown=[...packs.map(x=>({...x,live:true})),...(l.bin_items||[]).map(x=>({...x,owner:'bin',bolts:s.bolts.map(()=>true)})),...(l.reject_items||[]).map(x=>({...x,owner:'reject',inspection:'fail'}))];
        let boltIndex=0;
        packPool.forEach((g,i)=>{
          const x=shown[i];g.visible=Boolean(x);if(!x)return;
          g.matrixAutoUpdate=true;g.rotation.set(0,0,0);
          if(x.owner==='R2'||x.owner==='R3'){
            g.matrixAutoUpdate=false;g.matrix.copy(robots[x.owner].tool.matrix).multiply(new THREE.Matrix4().makeTranslation(0,0,.04)).multiply(new THREE.Matrix4().makeRotationX(Math.PI));
          } else g.position.set(...x.xyz);
          g.userData.mat.color.set(x.inspection==='fail'&&(x.phase==='reject'||x.owner==='reject')?'#cc675b':'#359e95');
          if(x.owner==='fixture')(x.bolts||[]).forEach((done,k)=>{const b=bolts[boltIndex++];if(!b)return;b.visible=done&&Boolean(s.bolts[k]);if(s.bolts[k])b.position.set(s.bolts[k].x/1000,-s.bolts[k].y/1000,.845);});
        });
        for(let k=boltIndex;k<bolts.length;k++)bolts[k].visible=false;
        sensors[0].material.color.set(l.sensor_presence?'#40e4b1':'#f2b44c');
        const inspecting=packs.find(x=>x.phase==='inspect');
        sensors[1].material.color.set(l.sensor_inspection?(inspecting?.inspection==='fail'?'#ff615e':'#40e4b1'):'#f2b44c');
        sensors[2].material.color.set(l.sensor_stop?'#40e4b1':'#f2b44c');
        pusher.position.y=.49+.57*l.reject_progress;
        const safety=l.safety||{};
        curtainMat.color.set(safety.curtain_clear===false?'#ff615e':'#40e4b1');curtainMat.opacity=safety.curtain_clear===false?.35:.16;
        if(l.conveyor_running)travel+=dt*(l.conveyor_speed||.25);
        slats.forEach(({m,left,right,offset})=>{m.position.x=left+(offset+travel)%(right-left);});
        volumes.visible=p.collisionVolumes;
        if(p.collisionVolumes){
          const next=JSON.stringify(s.collision_geometry);
          if(next!==signature){volumes.children.slice().forEach(m=>{m.geometry.dispose();volumes.remove(m);});
            s.collision_geometry.forEach(b=>{const m=new THREE.Mesh(new THREE.BoxGeometry(...b.size),collisionMat);m.matrixAutoUpdate=false;m.matrix.copy(matrix(b.transform));volumes.add(m);});signature=next;}
        }
        controls.update();renderer.render(scene,camera);frame=requestAnimationFrame(draw);
      }
      draw();
    } catch(e){setError(e.message);}
    return()=>{cancelAnimationFrame(frame);observer?.disconnect();controls?.dispose();api.current=null;
      const geometries=new Set(),materials=new Set();scene.traverse(o=>{if(o.geometry)geometries.add(o.geometry);if(o.material)materials.add(o.material);});
      geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());textures.forEach(t=>t.dispose());renderer?.dispose();renderer?.domElement.remove();};
  },[]);
  useEffect(()=>{api.current?.cameraView(props.view,props.selected);},[props.view,props.selected]);
  return <div className="factory-canvas" ref={host}>{error&&<div role="alert" className="webgl-error">Không mở được WebGL: {error}</div>}</div>;
}
