import React, { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { createIndustrialRobot } from './IndustrialRobot';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// Three.js chỉ trình bày các ma trận FK do Python trả về; không có bộ IK thứ hai ở frontend.
export default function Workcell({ state, view, gridVisible, axesVisible, trailVisible, dark, dhVisible, connected = true }) {
  const host = useRef(null);
  const latest = useRef(state);
  const online = useRef(connected);
  const controlsApi = useRef(null);
  const [failure, setFailure] = useState('');
  latest.current = state;
  online.current = connected;

  useEffect(() => {
    const node = host.current;
    let renderer, controls, observer, animation;
    const scene = new THREE.Scene();
    const textures = [];
    try {
      // Không gian robot dùng Z hướng lên, đơn vị mét, trùng hệ trục trong Python.
      scene.background = new THREE.Color('#e9eef3');
      scene.fog = new THREE.Fog('#e9eef3', 3.5, 8);
      renderer = new THREE.WebGLRenderer({ antialias: true });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.35;
      renderer.domElement.setAttribute('aria-label', 'Mô hình 3D robot sáu khớp và bộ pin xe điện');
      node.appendChild(renderer.domElement);
      const camera = new THREE.PerspectiveCamera(37, 1, 0.01, 30);
      camera.up.set(0, 0, 1);
      controls = new OrbitControls(camera, renderer.domElement);
      controls.enableDamping = true;
      controls.minDistance = 0.6;
      controls.maxDistance = 4.5;
      controls.maxPolarAngle = Math.PI / 2 - 0.025;
      controls.target.set(0.44, 0, 0.34);

      // Ánh sáng, nền và bóng đổ giúp đọc rõ cơ cấu robot mà không cần tải model ngoài.
      scene.add(new THREE.HemisphereLight(0xffffff, 0xa6b1c2, 2.8));
      const sun = new THREE.DirectionalLight(0xffffff, 3.2);
      sun.position.set(-0.3, -1.5, 3.2);
      sun.castShadow = true;
      sun.shadow.mapSize.set(2048, 2048);
      Object.assign(sun.shadow.camera, { left: -1.8, right: 1.8, top: 1.8, bottom: -1.8, near: 0.1, far: 7 });
      sun.shadow.bias = -0.00025;
      scene.add(sun);
      const fill = new THREE.DirectionalLight(0xc7e5ff, 1.3);
      fill.position.set(1.5, 1.2, 1.6);
      scene.add(fill);
      const material = (color, metalness = 0.25, roughness = 0.45) => new THREE.MeshStandardMaterial({ color, metalness, roughness });
      const orange = material('#ed7139', 0.45, 0.32);
      const dark = material('#29394b', 0.65, 0.3);
      const steel = material('#b1bdc9', 0.8, 0.28);
      const teal = material('#29b6ac', 0.35, 0.3);
      const blue = material('#4e6f91', 0.4, 0.4);
      const floorMat = material('#e3e9ee', 0.05, 0.85);

      // Các helper hình học đều nhận kích thước mét trong hệ tọa độ Z-up.
      function box(parent, size, position, mat) {
        const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), mat);
        mesh.position.set(...position);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        parent.add(mesh);
        return mesh;
      }
      function cylinder(parent, radius, height, position, mat, top = radius, segments = 40) {
        const mesh = new THREE.Mesh(new THREE.CylinderGeometry(top, radius, height, segments), mat);
        mesh.rotation.x = Math.PI / 2;
        mesh.position.set(...position);
        mesh.castShadow = true;
        mesh.receiveShadow = true;
        parent.add(mesh);
        return mesh;
      }
      function label(text, color = '#5e7085', width = 0.2) {
        const canvas = document.createElement('canvas');
        canvas.width = 512;
        canvas.height = 96;
        const ctx = canvas.getContext('2d');
        ctx.font = '600 36px Segoe UI';
        ctx.fillStyle = color;
        ctx.textAlign = 'center';
        ctx.fillText(text, 256, 58);
        const texture = new THREE.CanvasTexture(canvas);
        textures.push(texture);
        const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthTest: false }));
        sprite.scale.set(width, width * 96 / 512, 1);
        return sprite;
      }
      box(scene, [200, 200, 0.02], [0, 0, -0.025], floorMat);
      const grid = new THREE.GridHelper(4, 40, '#b9c6d2', '#cdd7e0');
      grid.rotation.x = Math.PI / 2;
      grid.position.z = -0.012;
      scene.add(grid);
      // Dùng cùng vỏ cơ khí với xưởng, giữ ma trận động học EDU-6R của Python.
      const robot = createIndustrialRobot(scene, { color: '#347aaf' });
      const tcpAxes = robot.axes, dhAxes = robot.dh;
      const baseAxes = new THREE.AxesHelper(0.17);
      baseAxes.position.z = state.model.dh[0].d_mm/1000;
      scene.add(baseAxes);

      // Bàn gá và bộ pin cùng nhóm để thay đổi vị trí/góc đặt theo Settings.
      const fixture = new THREE.Group();
      box(fixture, [0.55, 0.43, 0.035], [0, 0, 0.32], steel);
      for (const x of [-0.22, 0.22]) for (const y of [-0.16, 0.16]) {
        box(fixture, [0.035, 0.035, 0.28], [x, y, 0.16], dark);
        box(fixture, [0.07, 0.07, 0.015], [x, y, 0.015], dark);
      }
      box(fixture, [0.4, 0.3, 0.078], [0, 0, 0.378], dark);
      box(fixture, [0.395, 0.295, 0.009], [0, 0, 0.417], steel);
      for (let i = 0; i < 6; i++) box(fixture, [0.047, 0.17, 0.008], [-0.14 + i * 0.056, 0, 0.425], blue);
      box(fixture, [0.36, 0.012, 0.012], [0, 0.146, 0.412], orange);
      box(fixture, [0.36, 0.012, 0.012], [0, -0.146, 0.412], orange);
      const packLabel = label('EV BATTERY PACK', '#3d5268', 0.25);
      packLabel.position.set(0, -0.23, 0.36);
      fixture.add(packLabel);
      scene.add(fixture);
      const tray = new THREE.Group();
      box(tray, [0.14, 0.21, 0.018], [0.98, 0.29, 0.10], dark);
      scene.add(tray);
      const boltGroup = new THREE.Group();
      scene.add(boltGroup);
      const boltMeshes = [];
      for (let i = 0; i < 8; i++) {
        const group = new THREE.Group();
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.014, 0.0025, 8, 24), material('#8ea2b5'));
        const head = cylinder(group, 0.009, 0.009, [0, 0, 0.007], dark, 0.009, 6);
        group.add(ring);
        const marker = label(`B${String(i + 1).padStart(2, '0')}`, '#3f6275', 0.08);
        marker.position.set(0, 0, 0.043);
        group.add(marker);
        boltGroup.add(group);
        boltMeshes.push({ group, head, ring });
      }

      // Lưu đường TCP thực tế, giới hạn 1500 điểm để tránh tăng bộ nhớ khi chạy lâu.
      const trailPoints = [];
      const trailGeometry = new THREE.BufferGeometry();
      // Cấp phát trước buffer cố định: setFromPoints không tự tăng dung lượng khi thêm điểm.
      const trailBuffer = new Float32Array(1500 * 3);
      const trailAttribute = new THREE.BufferAttribute(trailBuffer, 3);
      trailAttribute.setUsage(THREE.DynamicDrawUsage);
      trailGeometry.setAttribute('position', trailAttribute);
      trailGeometry.setDrawRange(0, 0);
      const trailLine = new THREE.Line(trailGeometry, new THREE.LineBasicMaterial({ color: '#21a8a5', transparent: true, opacity: 0.7 }));
      trailLine.frustumCulled = false;
      scene.add(trailLine);
      let lastPoint = new THREE.Vector3();
      let priorElapsed = 0;
      let firstFrame = true;
      const axisY = new THREE.Vector3(0, 1, 0);
      const matrix = new THREE.Matrix4();
      const points = Array.from({ length: 7 }, () => new THREE.Vector3());
      function setView(name) {
        const target = controls.target;
        if (name === 'top') camera.position.set(target.x + 0.001, target.y, 2.7);
        else if (name === 'front') camera.position.set(target.x, -2.5, 0.65);
        else camera.position.set(1.65, -1.85, 1.35);
        camera.lookAt(target);
        controls.update();
      }
      setView('iso');
      controlsApi.current = { setView, grid, tcpAxes, baseAxes, trailLine, dhAxes, scene, floorMat };
      observer = new ResizeObserver(() => {
        const { width, height } = node.getBoundingClientRect();
        renderer.setSize(width, height);
        camera.aspect = width / Math.max(height, 1);
        camera.updateProjectionMatrix();
      });
      observer.observe(node);

      function draw() {
        const s = latest.current;
        if (s) {
          s.frames.forEach((frame, i) => points[i].set(frame[0][3], frame[1][3], frame[2][3]));
          robot.update(s.frames.map(frame => new THREE.Matrix4().set(...frame.flat())), {
            toolId:s.coordinates?.tool,
            showAxes: controlsApi.current?.tcpAxes.visible,
            turning: online.current && s.tool_turning, direction: s.job === 'REMOVE-BOLT' ? 1 : -1,
            showDH: controlsApi.current?.dhAxes[0].visible,
          });
          fixture.position.set(s.settings.battery_x / 1000, s.settings.battery_y / 1000, 0);
          fixture.rotation.z = THREE.MathUtils.degToRad(s.settings.battery_yaw);
          boltMeshes.forEach(({ group, head, ring }, i) => {
            const bolt = s.bolts[i];
            group.visible = Boolean(bolt);
            if (!bolt) return;
            group.position.set(bolt.x / 1000, bolt.y / 1000, bolt.z / 1000 + 0.003);
            head.visible = bolt.installed;
            ring.material.color.set(s.active_bolt === bolt.id ? '#ed7139' : bolt.installed ? '#6b7d91' : '#1aaf93');
            ring.scale.setScalar(s.active_bolt === bolt.id ? 1.25 : 1);
          });
          if (s.elapsed < priorElapsed) {
            trailPoints.length = 0;
            trailGeometry.setDrawRange(0, 0);
          }
          priorElapsed = s.elapsed;
          if (firstFrame || (s.status === 'running' && lastPoint.distanceTo(points[6]) > 0.003)) {
            trailPoints.push(points[6].clone());
            if (trailPoints.length > 1500) trailPoints.shift();
            trailPoints.forEach((p, i) => p.toArray(trailBuffer, i * 3));
            trailAttribute.needsUpdate = true;
            trailGeometry.setDrawRange(0, trailPoints.length);
            lastPoint.copy(points[6]);
            firstFrame = false;
          }
        }
        controls.update();
        renderer.render(scene, camera);
        animation = requestAnimationFrame(draw);
      }
      draw();
    } catch (error) {
      setFailure(`Không khởi tạo được WebGL: ${error.message}`);
    }
    return () => {
      // Thu hồi canvas, WebGL và listener khi React unmount, kể cả Strict Mode.
      cancelAnimationFrame(animation);
      observer?.disconnect();
      controls?.dispose();
      const geometries = new Set(), materials = new Set();
      scene.traverse(object => {
        if (object.geometry) geometries.add(object.geometry);
        if (object.material) (Array.isArray(object.material) ? object.material : [object.material]).forEach(m => materials.add(m));
      });
      geometries.forEach(g => g.dispose());
      materials.forEach(m => m.dispose());
      textures.forEach(t => t.dispose());
      renderer?.dispose();
      renderer?.domElement.remove();
      controlsApi.current = null;
    };
  }, []);

  // Chuyển góc nhìn hoặc bật/tắt lớp quan sát mà không khởi tạo lại scene.
  useEffect(() => { controlsApi.current?.setView(view); }, [view]);
  useEffect(() => {
    // Theme của canvas đồng bộ với bảng điều khiển; giữ các vật thể được chiếu sáng rõ.
    const api = controlsApi.current;
    if (!api) return;
    api.scene.background.set(dark ? '#111b2a' : '#e9eef3');
    api.scene.fog.color.copy(api.scene.background);
    api.floorMat.color.set(dark ? '#27364b' : '#e3e9ee');
  }, [dark]);
  useEffect(() => {
    const api = controlsApi.current;
    if (api) {
      api.grid.visible = gridVisible;
      api.tcpAxes.visible = axesVisible;
      api.baseAxes.visible = axesVisible;
      api.trailLine.visible = trailVisible;
      api.dhAxes.forEach(axis => { axis.visible = dhVisible; });
    }
  }, [gridVisible, axesVisible, trailVisible, dhVisible]);

  return <div className="canvas-host" ref={host}>{failure && <div className="webgl-error" role="alert">{failure}<p>Kiểm tra tăng tốc đồ họa của trình duyệt rồi tải lại trang.</p></div>}</div>;
}
