"""Panda-robotin PyBullet-simulaatio: lataus, liikkeet, tarttuminen ja kuva."""
import time

import numpy as np
import pybullet as p
import pybullet_data

ARM = list(range(7))        # käsivarren 7 niveltä
FINGERS = [9, 10]           # tarttujan sormet
TOOL = 11                   # "grasptarget": piste sormien välissä
HOME = [0, -0.785, 0, -2.356, 0, 1.571, 0.785]   # Pandan tavallinen aloitusasento
DOWN = p.getQuaternionFromEuler([np.pi, 0, 0])   # tarttuja osoittaa alas
HZ = 240                    # PyBulletin oletusaskel on 1/240 s
SLOW = 2                    # ikkunassa liike näytetään puolella nopeudella
OPEN = 0.04                 # sormen asento auki (m), aukko on kaksi kertaa tämä


class PandaSim:
    def __init__(self, gui=False):
        # DIRECT = ei ikkunaa: kevyt ja nopea. GUI = ikkuna demoa varten.
        self.gui = gui
        self.cid = p.connect(p.GUI if gui else p.DIRECT)
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        if gui:                     # sivupaneelit pois ja kamera viistosti edestä
            p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)
            p.resetDebugVisualizerCamera(cameraDistance=1.3, cameraYaw=60, cameraPitch=-30,
                                         cameraTargetPosition=[0.35, 0, 0.2])
        self.reset()

    def reset(self):
        """Rakenna maailma alusta, jotta edellinen ajo ei vaikuta seuraavaan."""
        p.resetSimulation()
        p.setGravity(0, 0, -9.81)
        self.plane = p.loadURDF("plane.urdf")
        self.robot = p.loadURDF("franka_panda/panda.urdf", useFixedBase=True)
        # Nivelrajat ja suurimmat momentit luetaan robottimallista.
        info = [p.getJointInfo(self.robot, j) for j in ARM]
        self.lower = [i[8] for i in info]
        self.upper = [i[9] for i in info]
        self.force = [i[10] for i in info]
        self.grip = None            # tarttumisen kiinnitysrajoite
        self.finger = OPEN
        self.steps = 0
        self.on_step = None         # tarkistus, joka ajetaan jokaisella askeleella
        for j, q in zip(ARM, HOME):
            p.resetJointState(self.robot, j, q)
        for j in FINGERS:
            p.resetJointState(self.robot, j, OPEN)
        self._command(HOME)

    # --- perustoiminnot ---
    def step(self):
        p.stepSimulation()
        self.steps += 1
        if self.gui:
            time.sleep(SLOW / HZ)   # ikkunassa liike hidastetaan katsottavaksi
        if self.on_step:
            self.on_step()

    def wait(self, seconds):
        for _ in range(int(seconds * HZ)):
            self.step()

    def _command(self, q):
        """Anna nivelille tavoitekulmat. PyBulletin säätimet ajavat ne sinne."""
        p.setJointMotorControlArray(self.robot, ARM, p.POSITION_CONTROL,
                                    targetPositions=q, forces=self.force)
        p.setJointMotorControlArray(self.robot, FINGERS, p.POSITION_CONTROL,
                                    targetPositions=[self.finger] * 2, forces=[20, 20])

    def joints(self):
        return np.array([p.getJointState(self.robot, j)[0] for j in ARM])

    def tool_pos(self):
        return np.array(p.getLinkState(self.robot, TOOL, computeForwardKinematics=True)[4])

    def add_box(self, pos, half, mass, color):
        """Lisää laatikko. Massa 0 tarkoittaa, että se ei liiku."""
        col = p.createCollisionShape(p.GEOM_BOX, halfExtents=half)
        vis = p.createVisualShape(p.GEOM_BOX, halfExtents=half, rgbaColor=color)
        return p.createMultiBody(mass, col, vis, pos)

    # --- liikkeet ---
    def solve_ik(self, pos):
        """Käänteiskinematiikka: mitkä nivelkulmat vievät työkalun pisteeseen pos?"""
        q = p.calculateInverseKinematics(
            self.robot, TOOL, pos, DOWN,
            lowerLimits=self.lower, upperLimits=self.upper,
            jointRanges=[u - l for l, u in zip(self.lower, self.upper)],
            restPoses=HOME, maxNumIterations=200, residualThreshold=1e-5)
        # Ratkaisija voi ylittää nivelrajan, joten kulmat leikataan rajoihin.
        return np.clip(q[:7], self.lower, self.upper)

    def error_to(self, pos):
        return float(np.linalg.norm(self.tool_pos() - np.array(pos)))

    def move_to(self, pos, seconds=2.0):
        """Aja pisteeseen nivelet tasaisesti kääntäen (työkalun rata kaartuu).
        Palauttaa mitatun paikkavirheen metreinä."""
        start, goal = self.joints(), self.solve_ik(pos)
        n = int(seconds * HZ)
        for i in range(n):
            # Tavoite siirtyy tasaisesti alusta loppuun, jotta liike ei nyi.
            self._command(start + (goal - start) * (i + 1) / n)
            self.step()
        self.wait(0.5)              # asettumisaika
        return self.error_to(pos)

    def move_line(self, pos, speed=0.25):
        """Aja pisteeseen suoraa viivaa pitkin (m/s). Palauttaa paikkavirheen."""
        start, pos = self.tool_pos(), np.array(pos)
        n = max(1, int(np.linalg.norm(pos - start) / speed * HZ))
        for i in range(n):
            if i % 4 == 0:          # uusi välipiste 60 kertaa sekunnissa riittää
                self._command(self.solve_ik(start + (pos - start) * (i + 1) / n))
            self.step()
        self._command(self.solve_ik(pos))
        self.wait(0.3)
        return self.error_to(pos)

    # --- tarttuminen (yksinkertaistettu) ---
    def grab(self, body, half, max_force=20.0):
        """Sulje sormet ja kiinnitä kappale rajoitteella. Kitkaa ei mallinneta:
        ote pettää, jos rajoitteen pitäisi kantaa enemmän kuin max_force newtonia."""
        self.finger = half
        self._command(self.joints())
        self.wait(0.3)
        tool_pos, tool_orn = p.getLinkState(self.robot, TOOL)[:2]
        inv = p.invertTransform(tool_pos, tool_orn)
        rel_pos, rel_orn = p.multiplyTransforms(*inv, *p.getBasePositionAndOrientation(body))
        self.grip = p.createConstraint(self.robot, TOOL, body, -1, p.JOINT_FIXED,
                                       [0, 0, 0], rel_pos, [0, 0, 0], rel_orn)
        p.changeConstraint(self.grip, maxForce=max_force)
        self._finger_contact(body, False)
        self.held = body

    def _finger_contact(self, body, on):
        """Otteen ajaksi sormien kosketus pois. Muuten niiden kitka kantaisi osan
        kuormasta ja ote kestäisi enemmän kuin max_force sanoo."""
        for f in FINGERS:
            p.setCollisionFilterPair(self.robot, body, f, -1, int(on))

    def release(self):
        p.removeConstraint(self.grip)
        self.grip = None
        self.finger = OPEN
        self._command(self.joints())
        self.wait(0.3)
        self._finger_contact(self.held, True)   # vasta kun sormet ovat auki

    def photo(self, path, size=(800, 600)):
        """Tallenna kuva simulaatiosta (toimii myös ilman ikkunaa)."""
        from PIL import Image
        view = p.computeViewMatrix([1.5, -1.2, 1.0], [0.3, 0, 0.3], [0, 0, 1])
        proj = p.computeProjectionMatrixFOV(45, size[0] / size[1], 0.1, 5)
        rgba = p.getCameraImage(*size, view, proj, renderer=p.ER_TINY_RENDERER)[2]
        rgba = np.reshape(rgba, (size[1], size[0], 4)).astype(np.uint8)
        Image.fromarray(rgba[:, :, :3]).save(path)

    def hold(self, seconds):
        """Pidä ikkuna auki lopputuloksen katsomista varten."""
        end = time.time() + seconds
        while self.gui and p.isConnected() and time.time() < end:
            time.sleep(0.1)

    def close(self):
        p.disconnect(self.cid)
