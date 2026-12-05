import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

// Vỏ cơ khí tham khảo bố cục base/shoulder/L-arm/U-arm/wrist ở PDF trang 3.
// Đây là model EDU-6R tự dựng; mọi vị trí khớp vẫn lấy từ FK Python, không giả làm CAD MotoMINI.
export function createIndustrialRobot(scene, { color = '#2877b7', gripper = false } = {}) {
  const paint = new THREE.MeshStandardMaterial({ color, metalness: .36, roughness: .31 });
  const enamel = new THREE.MeshStandardMaterial({ color: '#e4e9ed', metalness: .3, roughness: .33 });
  const graphite = new THREE.MeshStandardMaterial({ color: '#23303c', metalness: .45, roughness: .42 });
  const steel = new THREE.MeshStandardMaterial({ color: '#adb9c2', metalness: .8, roughness: .25 });
  const rubber = new THREE.MeshStandardMaterial({ color: '#131c23', roughness: .8 });
  function mesh(parent, geometry, mat, position = [0, 0, 0]) {
    const object = new THREE.Mesh(geometry, mat); object.position.set(...position);
    object.castShadow = true; object.receiveShadow = true; parent.add(object); return object;
  }
  function cylinder(parent, radius, depth, z, mat, top = radius) {
    const m = mesh(parent, new THREE.CylinderGeometry(top, radius, depth, 32), mat, [0, 0, z]);
    m.rotation.x = Math.PI/2; return m;
  }
  function roundBox(parent, size, position, mat, radius = .012) {
    return mesh(parent, new RoundedBoxGeometry(...size, 3, radius), mat, position);
  }
  function fixedGroup() {
    const group = new THREE.Group(); group.matrixAutoUpdate = false; scene.add(group); return group;
  }
  function boltCircle(parent, radius, z, count = 6) {
    // Bu lông chìm trên mặt bích cho phép đọc rõ chi tiết gá lắp ở góc nhìn gần.
    for (let i = 0; i < count; i++) {
      const a = i*2*Math.PI/count;
      const b = cylinder(parent, .005, .004, z, graphite);
      b.position.x = radius*Math.cos(a); b.position.y = radius*Math.sin(a);
    }
  }
  const base = fixedGroup();
  roundBox(base, [.25, .22, .032], [0, 0, .016], graphite, .008);
  for (const x of [-.1, .1]) for (const y of [-.082, .082]) {
    const screw = cylinder(base, .008, .007, .034, steel); screw.position.set(x, y, .034);
  }
  cylinder(base, .105, .045, .052, steel);
  cylinder(base, .092, .115, .115, paint, .076);
  cylinder(base, .08, .025, .183, graphite);
  const column = new THREE.Group(); scene.add(column);
  roundBox(column, [.12, 1, .115], [0, 0, 0], paint, .02);
  // Cụm động cơ khớp quay: trục theo Z của frame trước khớp trong DH tiêu chuẩn.
  const bearings = [];
  for (let i = 1; i <= 5; i++) {
    const group = fixedGroup(), radius = i === 1 ? .087 : i === 2 ? .074 : .048;
    cylinder(group, radius, i < 3 ? .125 : .075, 0, paint);
    cylinder(group, radius*.84, .012, (i < 3 ? .069 : .043), graphite);
    cylinder(group, radius*.64, .008, (i < 3 ? .078 : .051), steel);
    cylinder(group, radius*.31, .009, (i < 3 ? .084 : .056), enamel);
    boltCircle(group, radius*.48, i < 3 ? .085 : .056);
    if (i < 3) {
      roundBox(group, [.085, .07, .065], [0, -.06, -.075], graphite);
      for (let k = 0; k < 4; k++) roundBox(group, [.052, .004, .004], [0, -.04-k*.012, -.111], steel, .001);
    }
    bearings.push(group);
  }
  // Hai vỏ tay bo tròn có gân tăng cứng, mặt bích và dây dẫn chạy ngoài.
  const arms = [];
  for (let i = 0; i < 2; i++) {
    const group = new THREE.Group(); scene.add(group);
    roundBox(group, [i === 0 ? .125 : .105, 1, .09], [0, 0, 0], paint, .025);
    roundBox(group, [i === 0 ? .088 : .07, .79, .016], [0, 0, .052], enamel, .008);
    roundBox(group, [.013, .60, .008], [0, 0, .064], graphite, .003);
    for (const y of [-.36, .36]) roundBox(group, [.055, .016, .006], [0, y, .065], steel, .003);
    const path = new THREE.CatmullRomCurve3([new THREE.Vector3(-.08,-.43,0),new THREE.Vector3(-.09,-.25,.025),new THREE.Vector3(-.09,.25,.025),new THREE.Vector3(-.065,.43,0)]);
    mesh(group, new THREE.TubeGeometry(path, 22, .009, 8, false), rubber);
    arms.push(group);
  }
  const wrist = fixedGroup();
  cylinder(wrist, .039, .065, .035, enamel);
  cylinder(wrist, .035, .018, .078, graphite);
  cylinder(wrist, .029, .012, .092, steel);
  boltCircle(wrist, .022, .101);
  const tool = fixedGroup(), flange = fixedGroup();
  const spindle = new THREE.Group(), jaws = [];
  tool.add(spindle);
  if (gripper) {
    // Liền cơ khí từ mặt bích (TCP z=-113 mm) tới thân kẹp z=-46.5 mm.
    // Hai đầu chồng ống gá; không đổi DH, TCP hoặc chiều dài tay robot.
    const adapter = cylinder(tool, .027, .078, -.079, steel); adapter.name = 'gripper-adapter';
    cylinder(tool, .032, .012, -.109, graphite);
    cylinder(tool, .035, .010, -.043, steel);
    // Thanh ngang và hai má kẹp nằm hai bên pin, không xuyên qua tâm pin.
    const palm = roundBox(tool, [.13, .065, .035], [0, 0, -.038], graphite); palm.name = 'gripper-palm';
    const rail = roundBox(tool, [.50, .04, .025], [0, 0, -.0375], steel); rail.name = 'gripper-rail';
    for (const x of [-.21, .21]) {
      const jaw = new THREE.Group(); tool.add(jaw); jaws.push(jaw);
      jaw.position.x = x;
      const finger = roundBox(jaw, [.026, .21, .105], [0, 0, .0075], paint); finger.name = 'gripper-finger';
      roundBox(jaw, [.008, .19, .035], [x > 0 ? -.017 : .017, 0, .041], rubber, .003);
    }
  } else {
    // Thân đầu vặn nằm phía sau TCP, mũi dụng cụ kết thúc đúng tại TCP.
    cylinder(tool, .023, .065, -.083, graphite);
    cylinder(tool, .02, .03, -.041, paint);
    cylinder(spindle, .008, .031, -.014, steel);
    const socket = mesh(spindle, new THREE.CylinderGeometry(.011, .011, .009, 6), graphite, [0, 0, -.001]);
    socket.rotation.x = Math.PI/2;
  }
  cylinder(flange, .03, .014, -.113, steel).name = 'tool-flange';
  const axes = new THREE.AxesHelper(.10); scene.add(axes); axes.matrixAutoUpdate = false;
  const dh = Array.from({ length: 7 }, () => { const a = new THREE.AxesHelper(.055); a.matrixAutoUpdate = false; scene.add(a); return a; });
  const directionY = new THREE.Vector3(0, 1, 0);
  function between(object, a, b) {
    const delta = b.clone().sub(a); object.position.copy(a).add(b).multiplyScalar(.5);
    object.scale.y = delta.length();
    if (delta.lengthSq() > 1e-12) object.quaternion.setFromUnitVectors(directionY, delta.normalize());
  }
  return {
    tool, axes, dh,
    update(frames, { selected = true, showAxes = false, showDH = false, turning = false, direction = 1, holding = false, grip = null, toolId = 1 } = {}) {
      const points = frames.map(m => new THREE.Vector3().setFromMatrixPosition(m));
      // Chỉ quay đầu khẩu khi FSM báo vặn; má kẹp phản ánh trạng thái giữ phôi.
      if (turning) spindle.rotation.z += direction*.16;
      // grip 0..1 is the timed gripper stroke from the backend (0.2 s), else holding.
      const closed = grip === null || grip === undefined ? (holding ? 1 : 0) : Math.max(0, Math.min(1, grip));
      jaws.forEach((jaw, i) => { jaw.position.x = (i === 0 ? -1 : 1)*(.24 - .027*closed); });
      base.matrix.copy(frames[0]);
      between(column, points[0], points[1]);
      bearings.forEach((bearing, i) => bearing.matrix.copy(frames[i+1]));
      arms.forEach((arm, i) => between(arm, points[i+1], points[i+2]));
      wrist.matrix.copy(frames[5]); tool.matrix.copy(frames[6]); flange.matrix.copy(frames[6]);
      axes.visible = selected && showAxes; axes.matrix.copy(frames[6]);
      if (toolId === 0) axes.matrix.multiply(new THREE.Matrix4().makeTranslation(0,0,-.113));
      dh.forEach((a, i) => { a.visible = selected && showDH; a.matrix.copy(frames[i]); });
    },
  };
}
