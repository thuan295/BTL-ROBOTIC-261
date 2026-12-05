import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { createIndustrialRobot } from './IndustrialRobot';

// Cảnh xưởng dùng chung model robot cơ khí; thay đổi camera/lớp quan sát không tạo lại WebGL.
export default function FactoryScene({ state, dark, selected, view, grid, axes, dh, labels, body, collisionVolumes }) {
  const host = useRef(null), latest = useRef(state), options = useRef({}), api = useRef(null);
  const [failure, setFailure] = useState('');
  latest.current = state; options.current = { dark, selected, view, grid, axes, dh, labels, body, collisionVolumes };
  useEffect(() => {
    let renderer, controls, observer, frame, disposed = false;
    const node = host.current;
    const scene = new THREE.Scene(), textures = [], labelObjects = [];
    const mat = (color, metalness = .25, roughness = .5) => new THREE.MeshStandardMaterial({ color, metalness, roughness });
    const steel = mat('#a1aeb7', .75, .3), frameMat = mat('#344552', .6), enamel = mat('#d9e0e2', .35);
    const rubber = mat('#18212a', .05, .8), teal = mat('#24a897'), amber = mat('#e2ac46');
    function box(parent, size, pos, material, radius = .008) {
      const object = new THREE.Mesh(new RoundedBoxGeometry(...size, 2, radius), material);
      object.position.set(...pos); object.castShadow = true; object.receiveShadow = true; parent.add(object); return object;
    }
    function cylinder(parent, radius, height, pos, material, top = radius) {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(top, radius, height, 32), material);
      m.rotation.x = Math.PI/2; m.position.set(...pos); m.castShadow = true; m.receiveShadow = true; parent.add(m); return m;
    }
    function rod(parent, a, b, radius, material) {
      const av = new THREE.Vector3(...a), bv = new THREE.Vector3(...b), d = bv.clone().sub(av);
      const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, d.length(), 16), material);
      m.position.copy(av).add(bv).multiplyScalar(.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); parent.add(m); return m;
    }
    function label(text, pos, width = .36, color = '#243a4d', background = '#edf5f5') {
      // Biển tên ngắn trên nền đặc, không đặt nhiều chữ nổi chồng lên cánh tay robot.
      const canvas = document.createElement('canvas'); canvas.width = 768; canvas.height = 128;
      const ctx = canvas.getContext('2d'); ctx.fillStyle = background; ctx.fillRect(0, 0, 768, 128);
      ctx.font = '600 44px Segoe UI'; ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.fillText(text, 384, 79);
      const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace; textures.push(texture);
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthTest: true }));
      sprite.position.set(...pos); sprite.scale.set(width, width/6, 1); scene.add(sprite); labelObjects.push(sprite); return sprite;
    }
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
      renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
      renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.domElement.setAttribute('aria-label', 'Xưởng thay pin với hai robot công nghiệp 6R, khung gầm xe và bàn nâng'); node.appendChild(renderer.domElement);
      const camera = new THREE.PerspectiveCamera(38, 1, .015, 30); camera.up.set(0, 0, 1);
      controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true;
      controls.minDistance = .45; controls.maxDistance = 7; controls.maxPolarAngle = Math.PI/2-.03;
      scene.add(new THREE.HemisphereLight(0xe9f5ff, 0x83949c, 2.7));
      const sun = new THREE.DirectionalLight(0xffffff, 3.7); sun.position.set(-1.5, -2.5, 4.5); sun.castShadow = true;
      sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left:-3, right:3, top:3, bottom:-3, near:.1, far:10 });
      sun.shadow.bias = -.0004; sun.shadow.normalBias = .008; scene.add(sun);
      const fill = new THREE.DirectionalLight(0xbfdfff, 1.3); fill.position.set(2, 1, 2.5); scene.add(fill);
      // Phòng xưởng dạng mặt cắt: sàn epoxy, chân tường, tấm ốp và ô kính lấy sáng.
      const floorMat = mat('#b9c6cb', .12, .8), wallMat = mat('#d7e0e3', .12, .8);
      box(scene, [3.65, 2.8, .07], [.65, .1, -.055], floorMat, .012);
      box(scene, [3.65, .06, 1.55], [.65, 1.5, .74], wallMat);
      box(scene, [.06, 2.8, .8], [-1.18, .1, .36], wallMat);
      box(scene, [3.6, .025, .07], [.65, 1.46, .025], frameMat);
      for (let i = 0; i < 7; i++) box(scene, [.008, .012, 1.42], [-1.08+i*.52, 1.46, .74], enamel, .002);
      const glass = new THREE.MeshStandardMaterial({ color:'#87b6c5', metalness:.35, roughness:.2 });
      for (let i = 0; i < 3; i++) {
        box(scene, [.62, .025, .34], [.26+i*.69, 1.453, .98], frameMat);
        box(scene, [.585, .012, .305], [.26+i*.69, 1.434, .98], glass);
      }
      box(scene, [1.9, .04, .035], [.85, 1.42, 1.4], mat('#f0fafc', 0, .2));
      label('EV / BATTERY SWAP CELL', [.75, 1.39, 1.26], .92);
      // Vạch giới hạn khu thao tác và đường đi kỹ thuật, không mô phỏng chứng nhận an toàn.
      for (const y of [-.93, .97]) box(scene, [2.9, .018, .002], [.65, y, -.014], amber, .001);
      for (const x of [-.8, 2.1]) box(scene, [.018, 1.9, .002], [x, .02, -.014], amber, .001);
      for (let i = 0; i < 16; i++) {
        const stripe = box(scene, [.05, .11, .002], [-.72+i*.18, -.99, -.013], frameMat, .001); stripe.rotation.z = -.55;
      }
      const gridHelper = new THREE.GridHelper(3, 24, '#6f959e', '#97abb3'); gridHelper.rotation.x = Math.PI/2; gridHelper.position.set(.65, .05, -.01); scene.add(gridHelper);
      // Tủ điện có cửa, chân đế, khe thoát nhiệt, tay nắm và đèn báo theo trạng thái mô phỏng.
      box(scene, [.34, .24, .065], [-.65, 1.12, .025], frameMat);
      box(scene, [.34, .24, .72], [-.65, 1.12, .41], enamel, .018);
      box(scene, [.29, .013, .65], [-.65, .991, .42], wallMat);
      box(scene, [.17, .014, .14], [-.65, .98, .61], frameMat);
      box(scene, [.145, .006, .11], [-.65, .969, .61], teal);
      box(scene, [.012, .018, .10], [-.54, .968, .4], frameMat);
      for (let k = 0; k < 6; k++) box(scene, [.17, .007, .007], [-.65, .98, .2+k*.018], frameMat, .002);
      const lamp = cylinder(scene, .018, .065, [-.65, 1.12, .82], mat('#6cd9b4'));
      label('CONTROLLER', [-.65, .99, .9], .32);
      // Khung gầm và bốn bánh có lốp, vành, moay-ơ; pin được quan sát từ dưới khung mở.
      const layout=latest.current.layout;
      const car = new THREE.Group(); car.position.set(.61,0,layout.vehicle_raise); scene.add(car);
      for (const y of [-.275, .275]) box(car, [1.2, .045, .055], [0, y, .545], steel);
      for (const x of [-.49, .49]) {
        box(car, [.055, .56, .05], [x, 0, .545], frameMat);
        rod(car, [x,-.35,.5], [x,.35,.5], .018, steel);
        for (const y of [-.355, .355]) {
          const wheel = new THREE.Group(); wheel.position.set(x, y, .5); wheel.rotation.x = Math.PI/2; car.add(wheel);
          const tire = new THREE.Mesh(new THREE.TorusGeometry(.112, .038, 16, 40), rubber); wheel.add(tire);
          cylinder(wheel, .092, .055, [0, 0, 0], steel);
          for (let k = 0; k < 5; k++) { const spoke = box(wheel, [.014, .15, .014], [0, 0, .032], enamel, .004); spoke.rotation.z = k*Math.PI/5; }
          box(scene, [.16, .16, .04], [x+.61, y, .015], frameMat);
          box(scene, [.048, .048, .29+layout.vehicle_raise], [x+.61, y, .17+layout.vehicle_raise/2], steel);
          box(scene, [.13, .12, .035], [x+.61, y, .32+layout.vehicle_raise], rubber);
        }
      }
      const mountTabs=Array.from({length:8},()=>box(car,[.04,.19,.017],[0,0,.445],steel));
      const carBody = new THREE.Group(); car.add(carBody);
      const ghost = new THREE.MeshStandardMaterial({ color:'#7cabbc', transparent:true, opacity:.17, depthWrite:false, metalness:.4, roughness:.3 });
      box(carBody, [1.28, .65, .12], [0, 0, .63], ghost, .05);
      box(carBody, [.70, .56, .22], [-.04, 0, .78], ghost, .075);
      label('01 / VEHICLE BAY', [.55, -.65, .64], .46);
      // Open load frame and telescoping columns use the same backend geometry.
      box(scene,[.54,.48,.035],[.61,.04,.025],frameMat);
      const platform=new THREE.Group();scene.add(platform);
      for(const part of layout.lift_frame)box(platform,part.size,part.xyz,steel,.003);
      for(const part of layout.lift_pads)box(platform,part.size,part.xyz,rubber,.002);
      const liftPosts=layout.lift_posts.map(([x,y])=>box(scene,[.05,1,.05],[x,y,.2],teal,.004));
      label('LIFT / HANDOVER', [.61, -.36, .12], .4);
      // Hai giá pin có mặt con lăn, chân tăng chỉnh và biển nhận dạng riêng.
      for (const [y, title] of [[-.65, '02 / RETURN'], [.65, '03 / READY']]) {
        for (const x of [1.19,1.61]) for (const dy of [-.16,.16]) {
          cylinder(scene,.035,.015,[x,y+dy,.015],rubber);
          box(scene,[.025,.025,.17],[x,y+dy,.105],steel);
        }
        for (const x of [1.17,1.63]) box(scene,[.025,.39,.035],[x,y,.19],enamel);
        for (let i=0;i<7;i++) {
          const roller = cylinder(scene,.013,.43,[1.4,y-.15+i*.05,.19],steel); roller.rotation.set(0,0,Math.PI/2);
        }
        label(title,[1.4,y-(y<0?.27:-.27),.28],.37);
      }
      const collisionGroup = new THREE.Group(); scene.add(collisionGroup);
      const collisionMaterial = new THREE.MeshBasicMaterial({color:'#f0a02f',wireframe:true,transparent:true,opacity:.6});
      let collisionSignature = '';
      const packs = {};
      for (const [id, color] of [['old','#b58b53'],['new','#35998e']]) {
        const group = new THREE.Group(); scene.add(group); packs[id] = group;
        box(group,[.4,.3,.08],[0,0,0],mat(color,.6,.35),.012);
        box(group,[.39,.29,.007],[0,0,.043],enamel,.008);
        for(let i=0;i<7;i++) box(group,[.025,.24,.006],[-.15+i*.05,0,.049],steel,.002);
        for(const x of [-.165,0,.165]) for(const y of [-.115,.115]) cylinder(group,.007,.004,[x,y,.05],frameMat);
        box(group,[.06,.015,.024],[.12,-.157,0],rubber);
      }
      // Giá đỡ gá ngược R1 được phân biệt với thân robot; R2 bắt trực tiếp vào bệ sàn.
      for(const part of layout.r1_support)box(scene,part.size,part.xyz,steel,.004);
      const r1 = createIndustrialRobot(scene,{color:'#347aaf'}), r2 = createIndustrialRobot(scene,{color:'#39a99a',gripper:true});
      label('R1 / FASTENING',[.61,-.8,1.55],.43);
      label('R2 / HANDLING',[layout.mounts.R2[0]/1000,0,.42],.42);
      const bolts = Array.from({length:8},()=>{const m=cylinder(scene,.009,.009,[0,0,0],frameMat);return m;});
      const trailBuffer = new Float32Array(900*3), trailGeometry = new THREE.BufferGeometry();
      trailGeometry.setAttribute('position',new THREE.BufferAttribute(trailBuffer,3)); trailGeometry.setDrawRange(0,0);
      const trail = new THREE.Line(trailGeometry,new THREE.LineBasicMaterial({color:'#239ab0',transparent:true,opacity:.6})); trail.frustumCulled=false; scene.add(trail);
      let trailCount=0, priorPoint=new THREE.Vector3(), priorSelection='';
      function cameraView(name, robot = 'R1') {
        // Góc nhìn cận cảnh luôn có preset phục hồi, tránh bị lạc sau khi xoay/zoom.
        let target=[.8,0,.65], position=[2.8,-3.2,2.6];
        if(name==='top') position=[.7,.001,3.1];
        if(name==='front') position=[.7,-2.8,.77];
        if(name==='robot') { target=robot==='R1'?[.61,-.3,.95]:[1.35,.25,.45]; position=robot==='R1'?[.9,-2.,1.25]:[2.5,-1.35,1.2]; }
        controls.target.set(...target); camera.position.set(...position); controls.update();
      }
      cameraView('iso'); api.current={cameraView};
      observer=new ResizeObserver(()=>{if(disposed)return;const {width,height}=node.getBoundingClientRect();renderer.setSize(width,height);camera.aspect=width/Math.max(height,1);camera.updateProjectionMatrix();});observer.observe(node);
      const axisY=new THREE.Vector3(0,1,0);
      function beamBetween(mesh,a,b) {const d=b.clone().sub(a);mesh.position.copy(a).add(b).multiplyScalar(.5);mesh.scale.y=d.length();mesh.quaternion.setFromUnitVectors(axisY,d.normalize());}
      function draw(){
        const s=latest.current,f=s.station,o=options.current;
        scene.background=new THREE.Color(o.dark?'#273b4a':'#dce7eb');
        floorMat.color.set(o.dark?'#83979e':'#bac8ce');wallMat.color.set(o.dark?'#8fa3ad':'#d7e0e3');
        collisionGroup.visible=Boolean(o.collisionVolumes);
        if(o.collisionVolumes){
          const geometry=s.collision_geometry||[],signature=JSON.stringify(geometry);
          if(signature!==collisionSignature){
            collisionGroup.children.slice().forEach(m=>{m.geometry.dispose();collisionGroup.remove(m);});
            geometry.forEach(b=>{const m=new THREE.Mesh(new THREE.BoxGeometry(...b.size),collisionMaterial);m.matrixAutoUpdate=false;m.matrix.set(...b.transform.flat());collisionGroup.add(m);});
            collisionSignature=signature;
          }
        }
        const tabX=[...new Set(s.bolts.map(b=>b.x/1000))].sort((a,b)=>a-b);
        mountTabs.forEach((tab,i)=>{tab.visible=i<tabX.length*2;if(tab.visible)tab.position.set(tabX[Math.floor(i/2)]-.61,i%2?.2:-.2,.445);});
        gridHelper.visible=o.grid; labelObjects.forEach(l=>{l.visible=o.labels && o.view!=='robot';});carBody.visible=o.body;
        const r1frames=f.r1_frames.map(m=>new THREE.Matrix4().set(...m.flat())),r2frames=f.r2_frames.map(m=>new THREE.Matrix4().set(...m.flat()));
        r1.update(r1frames,{selected:o.selected==='R1',showAxes:o.axes,showDH:o.dh,toolId:f.r1_coordinates?.tool,turning:s.tool_turning,direction:s.job==='REMOVE-BOLT'?1:-1});r2.update(r2frames,{selected:o.selected==='R2',showAxes:o.axes,showDH:o.dh,toolId:f.r2_coordinates?.tool,holding:Boolean(f.carry)});
        const height=s.layout.lift_low+s.layout.lift_stroke*f.lift; platform.position.set(.61,0,height);
        liftPosts.forEach((post,i)=>{const [x,y]=s.layout.lift_posts[i];beamBetween(post,new THREE.Vector3(x,y,.065),new THREE.Vector3(x,y,height));});
        lamp.material.color.set(s.estop?'#d74e4e':f.status==='running'?'#4bddb4':'#e2bb5d');
        for(const id of ['old','new']){
          const pack=packs[id],location=f[`${id}_at`];pack.matrixAutoUpdate=true;pack.rotation.set(0,0,0);
          if(location==='r2'){pack.matrixAutoUpdate=false;pack.matrix.copy(r2.tool.matrix).multiply(new THREE.Matrix4().makeTranslation(0,0,.04)).multiply(new THREE.Matrix4().makeRotationX(Math.PI));}
          else if(location.startsWith('rack'))pack.position.set(1.4,location==='rack-old'?-.65:.65,.25);
          else pack.position.set(.61,0,location==='vehicle'?.48+s.layout.vehicle_raise:.25+s.layout.lift_stroke*f.lift);
        }
        bolts.forEach((b,i)=>{const bolt=s.bolts[i];b.visible=Boolean(bolt?.installed);if(bolt)b.position.set(bolt.x/1000,-bolt.y/1000,s.layout.bolt_z);});
        const selectedFrames=o.selected==='R1'?r1frames:r2frames,p=new THREE.Vector3().setFromMatrixPosition(selectedFrames[6]);
        if(priorSelection!==o.selected){trailCount=0;priorSelection=o.selected;}
        if(trailCount<900&&p.distanceTo(priorPoint)>.004){p.toArray(trailBuffer,trailCount++*3);trailGeometry.attributes.position.needsUpdate=true;trailGeometry.setDrawRange(0,trailCount);priorPoint.copy(p);}
        trail.visible=o.axes;controls.update();renderer.render(scene,camera);frame=requestAnimationFrame(draw);
      }
      draw();
    }catch(error){setFailure(error.message);}
    return()=>{
      // Hủy một lần cho từng geometry/material dùng chung khi rời màn hình xưởng.
      disposed=true;cancelAnimationFrame(frame);observer?.disconnect();controls?.dispose();api.current=null;
      const geometries=new Set(),materials=new Set();scene.traverse(o=>{if(o.geometry)geometries.add(o.geometry);if(o.material)materials.add(o.material);});
      geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());textures.forEach(t=>t.dispose());renderer?.dispose();renderer?.domElement.remove();
    };
  },[]);
  useEffect(()=>{api.current?.cameraView(view,selected);},[view,selected]);
  return <div className="factory-canvas" ref={host}>{failure&&<div className="webgl-error" role="alert">Không mở được WebGL: {failure}</div>}</div>;
}
