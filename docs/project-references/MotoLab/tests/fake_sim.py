"""fake_sim.py - CoppeliaSim GIẢ (chỉ để kiểm thử world_coppelia.py khi không có CoppeliaSim thật).
Mô phỏng: cây đối tượng, khớp quay / tịnh tiến, pose tương đối, script Lua chạy bằng lupa (Lua thật)
với bảng 'sim' nối về đây."""
import math, os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app"))
from mathx import tf, tinv, q2R, R2q, rotz


class O:
    def __init__(self, typ, alias, parent=-1):
        self.typ, self.alias, self.parent = typ, alias, parent
        self.local = np.eye(4); self.q = 0.0; self.kind = None; self.size = None; self.rgb = (0.5, 0.5, 0.5)
        self.code = None; self.res = None; self.fov = None; self.prism = False


class FakeSim:
    handle_world, handle_all, handle_scene, handle_self = -1, -2, -12, -11
    sceneobject_shape, sceneobject_joint, sceneobject_dummy, sceneobject_visionsensor, sceneobject_script = 0, 1, 4, 9, 22
    joint_revolute, joint_prismatic = 10, 11
    jointmode_kinematic = 0
    primitiveshape_cuboid, primitiveshape_cylinder, primitiveshape_spheroid = 3, 10, 1
    colorcomponent_ambient_diffuse = 0
    shapeintparam_static, shapeintparam_respondable = 3003, 3004
    simulation_stopped, simulation_advancing_running = 0, 17
    scripttype_simulation = 6
    intparam_program_version = 0
    stringparam_application_path = 0
    boolparam_dynamics_handling_enabled = 0
    floatparam_simulation_time_step = 0

    def __init__(self):
        self.o = {}; self.n = 100; self.state = 0; self.dt = 0.05; self.stepping = False
        self.app = tempfile.mkdtemp()
        self.lua = None; self.calls = {"step": 0, "rc_step": 0}
        self.dyn = True
        self.add(O(self.sceneobject_dummy, "DefaultCamera"))

    # ---------------------------------------------------------- cây
    def add(self, ob):
        self.n += 1; self.o[self.n] = ob; return self.n

    def W(self, h):
        """khung thế giới của đối tượng (khớp: KHÔNG gồm góc quay của chính nó)."""
        ob = self.o[h]
        if ob.parent == -1: return ob.local
        return self.Wc(ob.parent) @ ob.local

    def Wc(self, h):
        """khung mà con của h gắn vào (khớp: có góc quay)."""
        T = self.W(h)
        ob = self.o[h]
        if ob.typ != self.sceneobject_joint:
            return T
        return T @ (tf(None, [0, 0, ob.q]) if ob.prism else tf(rotz(ob.q)))

    def children(self, h):
        return [k for k, v in self.o.items() if v.parent == h]

    def getObjectsInTree(self, base, typ=-2, opt=0):
        out = []
        def dfs(h, first):
            if not (first and opt & 1):
                if typ == -2 or self.o[h].typ == typ: out.append(h)
            if opt & 2 and not first: return
            for c in self.children(h): dfs(c, False)
        if base == self.handle_scene:
            for h in [k for k, v in self.o.items() if v.parent == -1]:
                if opt & 2: out.append(h) if typ in (-2, self.o[h].typ) else None
                else: dfs(h, False)
            return out
        dfs(base, True); return out

    def getObjectType(self, h): return self.o[h].typ
    def getJointType(self, h): return self.joint_prismatic if self.o[h].prism else self.joint_revolute
    def getObjectParent(self, h): return self.o[h].parent
    def getObjectAlias(self, h, opt=0): return self.o[h].alias
    def setObjectAlias(self, h, a): self.o[h].alias = a

    def getObject(self, path, opts=None):
        parts = [p for p in path.split("/") if p]
        cand = [k for k, v in self.o.items() if v.parent == -1 and v.alias == parts[0]]
        for p in parts[1:]:
            cand = [k for c in cand for k in self.getObjectsInTree(c, -2, 1) if self.o[k].alias == p]
        if cand: return cand[0]
        if opts and opts.get("noError"): return -1
        raise RuntimeError("object not found " + path)

    def removeObjects(self, hs):
        for h in hs:
            if h in self.o: del self.o[h]
        for k, v in list(self.o.items()):
            if v.parent != -1 and v.parent not in self.o: del self.o[k]

    # ---------------------------------------------------------- pose
    @staticmethod
    def _T(p): return tf(q2R([p[6], p[3], p[4], p[5]]), p[:3])

    def getObjectPose(self, h, rel=-1):
        assert rel == -1
        T = self.W(h); q = R2q(T[:3, :3])
        return [float(v) for v in T[:3, 3]] + [q[1], q[2], q[3], q[0]]

    def getObjectPosition(self, h, rel=-1): return [float(v) for v in self.W(h)[:3, 3]]

    def setObjectPose(self, h, pose, rel=-1):
        assert rel == -1, "chi ho tro relativeTo = world trong fake"
        ob = self.o[h]; T = self._T(list(pose))
        ob.local = T if ob.parent == -1 else tinv(self.Wc(ob.parent)) @ T

    def setObjectParent(self, h, parent, keep=True):
        T = self.W(h); self.o[h].parent = parent
        self.o[h].local = T if parent == -1 else tinv(self.Wc(parent)) @ T

    def setJointPosition(self, h, v): self.o[h].q = float(v)
    def getJointPosition(self, h): return self.o[h].q
    def setJointInterval(self, h, cyc, iv): pass
    def createJoint(self, jt, mode, opts=0, sizes=None):
        ob = O(self.sceneobject_joint, "Joint"); ob.prism = (jt == self.joint_prismatic); return self.add(ob)
    def setJointMode(self, h, m, o): pass

    # ---------------------------------------------------------- tạo
    def createDummy(self, size): return self.add(O(self.sceneobject_dummy, "Dummy"))

    def createPrimitiveShape(self, typ, sizes, opt=0):
        ob = O(self.sceneobject_shape, "Shape"); ob.kind = {self.primitiveshape_cuboid: "box", self.primitiveshape_spheroid: "sph"}.get(typ, "cyl")
        ob.size = [v * 1000 for v in sizes]; return self.add(ob)

    def setShapeColor(self, h, name, comp, rgb): self.o[h].rgb = tuple(rgb)
    def setObjectInt32Param(self, h, p, v): pass
    def setBoolParam(self, p, v): self.dyn = v
    def setBoolProperty(self, h, n, v): raise RuntimeError("no property api in fake")
    def setFloatProperty(self, h, n, v): raise RuntimeError("no property api in fake")
    def setFloatParam(self, p, v): self.dt = v
    def getSimulationTimeStep(self): return self.dt
    def getInt32Param(self, p): return 41000
    def getStringParam(self, p): return self.app

    def createScript(self, typ, code, opt, lang):
        ob = O(self.sceneobject_script, "Script"); ob.code = code; return self.add(ob)

    # ---------------------------------------------------------- mô phỏng + Lua
    def getSimulationState(self): return self.state
    def setStepping(self, b): self.stepping = b
    def startSimulation(self):
        self.state = self.simulation_advancing_running
        import lupa
        self.lua = lupa.LuaRuntime(unpack_returned_tuples=True)
        simtab = self.lua.table_from({"handle_world": -1})
        fake = self
        def pyfn(name):
            def f(*a):
                a = [fake._from_lua(x) for x in a]
                r = getattr(fake, name)(*a)
                return fake._to_lua(r)
            return f
        for nm in ("setJointPosition", "setObjectPose"):
            simtab[nm] = pyfn(nm)
        self.lua.globals().package.loaded["sim"] = simtab
        for k, v in self.o.items():
            if v.typ == self.sceneobject_script and v.code and "rc_step" in v.code:
                self.lua.execute(v.code); self.lua.globals().sysCall_init()
    def stopSimulation(self): self.state = 0
    def step(self): self.calls["step"] += 1

    def _from_lua(self, x):
        if lupa.lua_type(x) == "table":
            ks = list(x.keys())
            if ks and all(isinstance(k, int) for k in ks):
                return [self._from_lua(x[i]) for i in sorted(ks)]
            return {k: self._from_lua(v) for k, v in x.items()}
        return x

    def _to_lua(self, x):
        if isinstance(x, (list, tuple)): return self.lua.table_from([self._to_lua(v) for v in x])
        if isinstance(x, dict): return self.lua.table_from({k: self._to_lua(v) for k, v in x.items()})
        return x

    def callScriptFunction(self, name, scr, *args):
        assert self.state != 0, "script chi chay khi mo phong dang chay"
        assert self.o[scr].typ == self.sceneobject_script
        self.calls[name] = self.calls.get(name, 0) + 1
        r = self.lua.globals()[name](*[self._to_lua(a) for a in args])
        if isinstance(r, tuple):
            return tuple(self._from_lua(v) if not isinstance(v, (bytes, str)) else v for v in r)
        return self._from_lua(r) if lupa.lua_type(r) == "table" else r



import lupa  # noqa: E402
