<template>
  <div class="arm-control-page">
    <ArmTopNav :currentTab="currentTab" @switchTab="switchTab" />

    <main class="main-content">
      <div class="render-area" ref="renderContainer">
        <div v-if="!modelLoaded" class="placeholder-text">
          导入 URDF 机械臂模型并控制其运动，在这里会显示出机械臂模型的运动
        </div>
      </div>

      <div class="control-panel">
        <ArmMonitorPanel
          v-show="currentTab === 'monitor'"
          :joints="joints"
          :stepSize="stepSize"
          :robotEnabled="robotEnabled"
          :formatActual="formatActual"
          :onEnable="handleEnable"
          :onDisable="handleDisable"
          :onEmergencyStop="handleEmergencyStop"
          :onInputChange="handleInputChange"
          :onSliderInput="handleSliderInput"
          :onAdjustJoint="adjustJoint"
        />

        <ArmConfigPanel
          v-show="currentTab === 'config'"
          :globalSpeed="globalSpeed"
          :stepSize="stepSize"
          @update:globalSpeed="globalSpeed = $event"
          @update:stepSize="stepSize = $event"
          @toggleAxesHelper="toggleAxesHelper"
          @toggleGridHelper="toggleGridHelper"
        />
      </div>
    </main>
  </div>
</template>

<script>
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { markRaw } from 'vue';

import ArmTopNav from '../components/arm/ArmTopNav.vue'
import ArmMonitorPanel from '../components/arm/ArmMonitorPanel.vue'
import ArmConfigPanel from '../components/arm/ArmConfigPanel.vue'

export default {
  name: 'ArmControlPage',
  components: {
    ArmTopNav,
    ArmMonitorPanel,
    ArmConfigPanel,
  },
  data() {
    return {
      currentTab: 'monitor',
      modelLoaded: false,
      robotEnabled: false,
      globalSpeed: 30,
      stepSize: 10,
      joints: [
        { name: 'J1', target: 0.000, actual: 0.000, min: -360, max: 360 },
        { name: 'J2', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J3', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J4', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J5', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J6', target: 0.000, actual: 0.000, min: -360, max: 360 },
      ],
      scene: null,
      camera: null,
      renderer: null,
      controls: null,
      robotGroup: null,
      urdfRobot: null,
      useUrdfModel: true,
      urdfModelUrl: '/urdf/elfin5.urdf',
      urdfPackages: {
        elfin_description: '/ros_pkgs/elfin_description',
        elfin5_ros2_gazebo: '/ros_pkgs/elfin5_ros2_gazebo',
      },
      urdfJointMap: ['elfin_joint1', 'elfin_joint2', 'elfin_joint3', 'elfin_joint4', 'elfin_joint5', 'elfin_joint6'],
      urdfRootRotation: { x: -Math.PI / 2, y: 0, z: 0 },
      gridHelper: null,
      axesHelper: null,
      latestStatus: null,
      lastStatusReceivedMs: 0,
      statusApplyTimer: null,
      didInitTargetFromActual: false,
      commandDebounceTimer: null,
    };
  },
  watch: {
    globalSpeed(newValue) {
      const n = Number(newValue);
      if (!Number.isFinite(n)) return;
      const clamped = Math.max(1, Math.min(100, n));
      if (clamped !== n) {
        this.globalSpeed = clamped;
        return;
      }
      if (!this.didInitTargetFromActual) return;
      this.sendJointCommand();
    }
  },
  mounted() {
    this.initThree();
    this.animate();
    window.addEventListener('resize', this.onWindowResize);
    this.initRobotModel();

    if (this.$mqtt) {
      this.$mqtt.onEvent('roco_arm/status', this.handleStatusUpdate);
    }
  },
  beforeUnmount() {
    window.removeEventListener('resize', this.onWindowResize);
    if (this.renderer) {
      this.renderer.dispose();
    }
    if (this.$mqtt) {
      this.$mqtt.offEvent('roco_arm/status', this.handleStatusUpdate);
    }
    if (this.statusApplyTimer) {
      clearInterval(this.statusApplyTimer);
      this.statusApplyTimer = null;
    }
    if (this.commandDebounceTimer) {
      clearTimeout(this.commandDebounceTimer);
      this.commandDebounceTimer = null;
    }
  },
  methods: {
    formatValue(val) {
      return val.toFixed(3);
    },

    formatActual(val) {
      const num = Number(val);
      if (!Number.isFinite(num)) return '--';
      return num.toFixed(2);
    },

    async initRobotModel() {
      if (this.useUrdfModel) {
        const ok = await this.loadURDF(this.urdfModelUrl);
        if (ok) {
          this.modelLoaded = true;
          return;
        }
      }
      this.createDummyRobot();
      this.modelLoaded = true;
    },

    handleStatusUpdate(data) {
      if (!data) return;
      this.latestStatus = data;
      this.lastStatusReceivedMs = Date.now();
      this.applyLatestStatus();
    },

    applyLatestStatus() {
      const data = this.latestStatus;
      if (!data) return;

      if (data.is_enabled !== undefined) {
        this.robotEnabled = !!data.is_enabled;
      }

      if (!data.joint_angles || !Array.isArray(data.joint_angles)) return;
      if (data.joint_angles.length < 6) return;

      let changed = false;
      for (let i = 0; i < 6; i++) {
        const angle = Number(data.joint_angles[i]);
        if (!Number.isFinite(angle)) continue;
        if (!this.joints[i]) continue;
        if (Math.abs(this.joints[i].actual - angle) > 0.0001) changed = true;
        this.joints[i].actual = angle;
      }
      if (!this.didInitTargetFromActual) {
        for (let i = 0; i < 6; i++) {
          if (!this.joints[i]) continue;
          const a = Number(this.joints[i].actual);
          if (!Number.isFinite(a)) continue;
          this.joints[i].target = a;
        }
        this.didInitTargetFromActual = true;
      }
      if (changed) this.updateRobotPose('actual');
    },

    updateJointValue(index, newValue) {
      const joint = this.joints[index];
      joint.target = newValue;
      this.updateRobotPose('target');
      this.sendJointCommand();
    },

    sendJointCommand() {
      if (!this.$mqtt) return;
      const jointValues = this.joints.map(j => j.target);

      if (this.commandDebounceTimer) {
        clearTimeout(this.commandDebounceTimer);
      }
      this.commandDebounceTimer = setTimeout(() => {
        this.commandDebounceTimer = null;
        this.$mqtt.command('move_joint', {
          joints: jointValues,
          speed: this.globalSpeed
        }).catch(err => {
          console.error('Failed to send move_joint:', err);
        });
      }, 80);
    },

    async handleEnable() {
      try {
        await this.$mqtt.command('arm_enable', { enable: true });
        this.robotEnabled = true;
      } catch (err) {
        console.error('Enable failed:', err);
        alert('使能失败: ' + err.message);
      }
    },

    async handleDisable() {
      try {
        await this.$mqtt.command('arm_disable', { enable: false });
        this.robotEnabled = false;
      } catch (err) {
        console.error('Disable failed:', err);
      }
    },

    async handleEmergencyStop() {
      await this.handleDisable();
    },

    handleInputChange(index) {
      const joint = this.joints[index];
      let val = parseFloat(joint.target);

      if (isNaN(val)) val = 0;
      if (val < joint.min) val = joint.min;
      if (val > joint.max) val = joint.max;

      this.updateJointValue(index, val);
    },

    handleSliderInput(index, event) {
      const val = parseFloat(event.target.value);
      this.updateJointValue(index, val);
    },

    adjustJoint(index, delta) {
      const joint = this.joints[index];
      let newValue = joint.target + delta;

      if (newValue < joint.min) newValue = joint.min;
      if (newValue > joint.max) newValue = joint.max;

      if (Math.abs(joint.target - newValue) > 0.0001) {
        this.updateJointValue(index, newValue);
      }
    },

    /**
     * Initialize Three.js Scene
     */
    initThree() {
      const container = this.$refs.renderContainer;
      const width = container.clientWidth;
      const height = container.clientHeight;

      // 1. Scene
      this.scene = markRaw(new THREE.Scene());
      this.scene.background = new THREE.Color(0xF5F5F5); // Background #F5F5F5

      // 2. Camera
      this.camera = markRaw(new THREE.PerspectiveCamera(45, width / height, 0.1, 1000));
      this.camera.position.set(20, 20, 20);
      this.camera.lookAt(0, 0, 0);

      // 3. Renderer
      this.renderer = markRaw(new THREE.WebGLRenderer({ antialias: true }));
      this.renderer.setSize(width, height);
      this.renderer.shadowMap.enabled = true;
      container.appendChild(this.renderer.domElement);

      // 4. Lights
      const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
      this.scene.add(ambientLight);

      const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
      dirLight.position.set(10, 20, 10);
      dirLight.castShadow = true;
      this.scene.add(dirLight);

      // 5. Grid Helper (Colors: Center=DarkGrey, Grid=Grey)
      // Adjusted colors for better visibility on #F5F5F5 background
      this.gridHelper = markRaw(new THREE.GridHelper(20, 20, 0x444444, 0x999999));
      this.scene.add(this.gridHelper);

      // 5.1 Axes Helper
      this.axesHelper = markRaw(new THREE.AxesHelper(5));
      this.scene.add(this.axesHelper);

      // 6. Controls
      this.controls = markRaw(new OrbitControls(this.camera, this.renderer.domElement));
      this.controls.enableDamping = true;
    },

    /**
     * Animation Loop
     */
    animate() {
      requestAnimationFrame(this.animate);
      if (this.controls) this.controls.update();
      if (this.renderer && this.scene && this.camera) {
        this.renderer.render(this.scene, this.camera);
      }
    },

    /**
     * Handle Window Resize
     */
    onWindowResize() {
      if (!this.$refs.renderContainer || !this.camera || !this.renderer) return;
      
      const container = this.$refs.renderContainer;
      const width = container.clientWidth;
      const height = container.clientHeight;
      this.camera.aspect = width / height;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(width, height);
    },

    /**
     * Placeholder for URDF Loader
     * Call this when you have the URDF file and loader set up.
     */
    async loadURDF(url) {
      try {
        const [{ default: URDFLoader }, stlMod, daeMod, gltfMod] = await Promise.all([
          import('urdf-loader'),
          import('three/examples/jsm/loaders/STLLoader.js'),
          import('three/examples/jsm/loaders/ColladaLoader.js'),
          import('three/examples/jsm/loaders/GLTFLoader.js'),
        ]);

        const { STLLoader } = stlMod;
        const { ColladaLoader } = daeMod;
        const { GLTFLoader } = gltfMod;

        const manager = new THREE.LoadingManager();
        const loader = new URDFLoader(manager);
        const urlStr = String(url || '');
        const basePath = urlStr.includes('/') ? urlStr.slice(0, urlStr.lastIndexOf('/') + 1) : '';

        loader.workingPath = basePath;
        loader.packages = this.urdfPackages || {};
        const joinUrl = (base, tail) => {
          const b = String(base || '').replace(/\/+$/, '');
          const t = String(tail || '').replace(/^\/+/, '');
          if (!b) return '/' + t;
          return `${b}/${t}`;
        };

        const resolvePackageUrl = (pkgName, pkgRelativePath) => {
          const pkg = String(pkgName || '').trim();
          if (!pkg) return null;
          const base = loader.packages?.[pkg] || this.urdfPackages?.[pkg] || `/ros_pkgs/${pkg}`;
          return joinUrl(base, pkgRelativePath);
        };

        const rewriteMeshUrl = (originalPath) => {
          let p = String(originalPath || '').trim();
          if (!p) return p;

          if (p.startsWith('package://')) {
            const rest = p.slice('package://'.length);
            const slash = rest.indexOf('/');
            const pkg = slash >= 0 ? rest.slice(0, slash) : rest;
            const rel = slash >= 0 ? rest.slice(slash + 1) : '';
            return resolvePackageUrl(pkg, rel) || p;
          }

          if (p.startsWith('file://')) {
            p = p.slice('file://'.length);
          }

          const findMatch = p.match(/^\$\(\s*find\s+([^)]+?)\s*\)(\/.*)$/);
          if (findMatch) {
            const pkg = findMatch[1];
            const rel = findMatch[2].replace(/^\/+/, '');
            return resolvePackageUrl(pkg, rel) || p;
          }

          const pkgEntries = Object.entries(loader.packages || {});
          for (const [pkg, base] of pkgEntries) {
            const shareToken = `/share/${pkg}/`;
            const pkgToken = `/${pkg}/`;
            const idxShare = p.indexOf(shareToken);
            if (idxShare >= 0) {
              const rel = p.slice(idxShare + shareToken.length);
              return joinUrl(base, rel);
            }
            const idxPkg = p.indexOf(pkgToken);
            if (idxPkg >= 0) {
              const rel = p.slice(idxPkg + pkgToken.length);
              return joinUrl(base, rel);
            }
          }

          const meshesIdx = p.indexOf('/meshes/');
          if (meshesIdx >= 0) {
            const rel = p.slice(meshesIdx + '/meshes/'.length);
            return joinUrl('/meshes', rel);
          }

          if (p.startsWith('/')) return p;
          return p;
        };

        loader.loadMeshCb = (pathToModel, meshManager, onComplete) => {
          const path = rewriteMeshUrl(pathToModel);
          const ext = path.split('?')[0].split('#')[0].split('.').pop()?.toLowerCase();

          if (ext === 'stl') {
            const stlLoader = new STLLoader(meshManager);
            stlLoader.load(
              path,
              geometry => {
                const material = new THREE.MeshStandardMaterial({ color: 0x999999 });
                const mesh = new THREE.Mesh(geometry, material);
                onComplete(mesh);
              },
              undefined,
              err => onComplete(null, err),
            );
            return;
          }

          if (ext === 'dae') {
            const daeLoader = new ColladaLoader(meshManager);
            daeLoader.load(
              path,
              result => onComplete(result.scene),
              undefined,
              err => onComplete(null, err),
            );
            return;
          }

          if (ext === 'glb' || ext === 'gltf') {
            const gltfLoader = new GLTFLoader(meshManager);
            gltfLoader.load(
              path,
              result => onComplete(result.scene),
              undefined,
              err => onComplete(null, err),
            );
            return;
          }

          onComplete(null, new Error(`Unsupported mesh: ${path}`));
        };

        const robot = await loader.loadAsync(urlStr);
        this.urdfRobot = markRaw(robot);
        this.urdfRobot.rotation.set(
          this.urdfRootRotation.x,
          this.urdfRootRotation.y,
          this.urdfRootRotation.z,
        );

        const loadedJointNames = Object.keys(this.urdfRobot.joints || {});
        const buildJointMap = (names) => {
          const n = new Set(names);
          if (['elfin_joint1', 'elfin_joint2', 'elfin_joint3', 'elfin_joint4', 'elfin_joint5', 'elfin_joint6'].every(k => n.has(k))) {
            return ['elfin_joint1', 'elfin_joint2', 'elfin_joint3', 'elfin_joint4', 'elfin_joint5', 'elfin_joint6'];
          }
          if (['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6'].every(k => n.has(k))) {
            return ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6'];
          }
          const ordered = [];
          for (let i = 1; i <= 6; i++) {
            const suffix = String(i);
            const hit = names.find(k => k.endsWith(suffix));
            if (hit) ordered.push(hit);
          }
          return ordered.length === 6 ? ordered : null;
        };

        const suggested = buildJointMap(loadedJointNames);
        if (suggested && (!Array.isArray(this.urdfJointMap) || this.urdfJointMap.length !== 6 || !this.urdfJointMap.every(j => loadedJointNames.includes(j)))) {
          this.urdfJointMap = suggested;
        }

        if (this.robotGroup) {
          this.scene.remove(this.robotGroup);
        }
        this.robotGroup = this.urdfRobot;
        this.scene.add(this.urdfRobot);
        this.updateRobotPose('target');

        console.log('[URDF] joints:', Object.keys(this.urdfRobot.joints || {}));
        return true;
      } catch (err) {
        console.error('[URDF] load failed:', err);
        return false;
      }
    },

    /**
     * Create a simplified 6-axis robot structure to visualize joint movements
     * Structure: Base -> Link1 (J1: Yaw) -> Link2 (J2: Pitch) -> Link3 (J3: Pitch) 
     *            -> Link4 (J4: Roll) -> Link5 (J5: Pitch) -> Link6 (J6: Roll)
     */
    createDummyRobot() {
      this.robotGroup = markRaw(new THREE.Group());
      this.scene.add(this.robotGroup);

      const materialColor = 0x0078FF; // Blue
      const jointColor = 0x333333;    // Dark Grey
      
      // Helper function to create links
      const createLink = (width, height, depth, color, yOffset) => {
        const geometry = new THREE.BoxGeometry(width, height, depth);
        const material = new THREE.MeshStandardMaterial({ color: color });
        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.y = yOffset; // Center of geometry relative to joint
        return mesh;
      };

      const createJoint = (radius = 0.8, length = 1.2, axis = 'y') => {
         const geometry = new THREE.CylinderGeometry(radius, radius, length, 32);
         const material = new THREE.MeshStandardMaterial({ color: jointColor });
         const mesh = new THREE.Mesh(geometry, material);
         if (axis === 'x') mesh.rotation.z = Math.PI / 2;
         if (axis === 'z') mesh.rotation.x = Math.PI / 2;
         return mesh;
      }

      // --- Base ---
      const baseGeo = new THREE.CylinderGeometry(2, 2.5, 1, 32);
      const baseMat = new THREE.MeshStandardMaterial({ color: 0x222222 });
      const base = new THREE.Mesh(baseGeo, baseMat);
      base.position.y = 0.5;
      this.robotGroup.add(base);

      // --- J1 (Base Rotation - Yaw) ---
      this.link1 = new THREE.Group();
      this.link1.position.y = 1; 
      this.robotGroup.add(this.link1);

      // J1 Visual Body
      const l1Mesh = createLink(1.5, 2, 1.5, materialColor, 1);
      this.link1.add(l1Mesh);

      // --- J2 (Shoulder - Pitch) ---
      this.link2 = new THREE.Group();
      this.link2.position.y = 2; // Top of Link1
      this.link1.add(this.link2);

      // J2 Joint Visual
      const j2Visual = createJoint(0.9, 2.2, 'z');
      this.link2.add(j2Visual);

      // J2 Arm Body (Upper Arm)
      const l2Mesh = createLink(1, 4, 1, 0xFFFFFF, 2); // White
      this.link2.add(l2Mesh);

      // --- J3 (Elbow - Pitch) ---
      this.link3 = new THREE.Group();
      this.link3.position.y = 4; // Length of Link2
      this.link2.add(this.link3);

      // J3 Joint Visual
      const j3Visual = createJoint(0.8, 2.0, 'z');
      this.link3.add(j3Visual);

      // J3 Forearm Body
      const l3Mesh = createLink(0.9, 3.5, 0.9, materialColor, 1.75);
      this.link3.add(l3Mesh);

      // --- J4 (Wrist 1 - Roll/Pitch depending on config, usually Roll for 6-axis) ---
      // Let's assume standard industrial 6-axis: J4 rotates around forearm axis (Y in our local frame)
      // But for visual simplicity in this dummy model, let's make it a pitch/roll combo structure
      this.link4 = new THREE.Group();
      this.link4.position.y = 3.5;
      this.link3.add(this.link4);

      const j4Visual = createJoint(0.7, 1.5, 'y'); // Roll axis visual
      this.link4.add(j4Visual);
      
      const l4Mesh = createLink(0.8, 1.5, 0.8, 0xFFFFFF, 0.75);
      this.link4.add(l4Mesh);

      // --- J5 (Wrist 2 - Pitch) ---
      this.link5 = new THREE.Group();
      this.link5.position.y = 1.5;
      this.link4.add(this.link5);

      const j5Visual = createJoint(0.6, 1.6, 'z'); // Pitch axis
      this.link5.add(j5Visual);

      const l5Mesh = createLink(0.7, 1.2, 0.7, materialColor, 0.6);
      this.link5.add(l5Mesh);

      // --- J6 (Wrist 3 - Roll) ---
      this.link6 = new THREE.Group();
      this.link6.position.y = 1.2;
      this.link5.add(this.link6);

      // Flange/Tool
      const flangeGeo = new THREE.CylinderGeometry(0.5, 0.5, 0.2, 32);
      const flangeMat = new THREE.MeshStandardMaterial({ color: 0x333333 });
      const flange = new THREE.Mesh(flangeGeo, flangeMat);
      flange.rotation.x = Math.PI / 2; // Face forward/Z
      flange.position.y = 0.1;
      this.link6.add(flange);
      
      // Add a small pointer to see rotation
      const pointerGeo = new THREE.BoxGeometry(0.1, 0.5, 0.1);
      const pointer = new THREE.Mesh(pointerGeo, new THREE.MeshStandardMaterial({color: 0xFF0000}));
      pointer.position.y = 0.5;
      this.link6.add(pointer);
      
      this.updateRobotPose('target');
    },

    /**
     * Update robot pose based on joint values
     */
    updateRobotPose(source = 'target') {
      if (!this.robotGroup) return;

      const degToRad = (deg) => deg * (Math.PI / 180);
      const getAngleDeg = (i) => {
        const joint = this.joints?.[i];
        if (!joint) return 0;
        const v = source === 'actual' ? joint.actual : joint.target;
        const n = Number(v);
        return Number.isFinite(n) ? n : 0;
      };

      if (this.urdfRobot) {
        for (let i = 0; i < 6; i++) {
          const jointName = this.urdfJointMap?.[i];
          if (!jointName) continue;
          const angleDeg = getAngleDeg(i);
          const angleRad = degToRad(angleDeg);
          if (!Number.isFinite(angleRad)) continue;
          try {
            this.urdfRobot.setJointValue(jointName, angleRad);
          } catch (e) {
          }
        }
        return;
      }

      // Standard 6-Axis Articulated Robot Kinematics Mapping (Approximate)
      // J1: Yaw (Rotate around Y)
      if (this.link1) this.link1.rotation.y = degToRad(-getAngleDeg(0)); // Invert if needed to match RH rule

      // J2: Pitch (Rotate around Z or X)
      if (this.link2) this.link2.rotation.z = degToRad(getAngleDeg(1));

      // J3: Pitch
      if (this.link3) this.link3.rotation.z = degToRad(getAngleDeg(2));

      // J4: Roll (Rotate around Y axis of forearm)
      if (this.link4) this.link4.rotation.y = degToRad(getAngleDeg(3));

      // J5: Pitch
      if (this.link5) this.link5.rotation.z = degToRad(getAngleDeg(4));

      // J6: Roll (Rotate around Tool axis)
      if (this.link6) this.link6.rotation.y = degToRad(getAngleDeg(5));
    },

    toggleAxesHelper(e) {
      if (this.axesHelper) this.axesHelper.visible = e.target.checked;
    },

    toggleGridHelper(e) {
      if (this.gridHelper) this.gridHelper.visible = e.target.checked;
    },

    switchTab(tab) {
      console.log('Switching tab to:', tab);
      this.currentTab = tab;
      this.$nextTick(() => {
        console.log('Current tab is now:', this.currentTab);
      });
    }
  }
}
</script>
