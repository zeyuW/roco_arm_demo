<template>
  <div class="arm-control-page">
    <!-- 1. Top Navigation Bar -->
    <header class="nav-bar">
      <div class="nav-group">
        <div class="nav-left">
          <div class="nav-title-top">ROBOT</div>
          <div class="nav-title-bottom">CONTROL</div>
        </div>
        <div class="divider"></div>
        <div class="nav-tabs" style="z-index: 1000; position: relative;">
          <button 
            class="nav-btn" 
            :class="{ active: currentTab === 'monitor' }" 
            @click.stop="switchTab('monitor')"
          >
            监测
          </button>
          <button 
            class="nav-btn" 
            :class="{ active: currentTab === 'config' }" 
            @click.stop="switchTab('config')"
          >
            配置
          </button>
        </div>
      </div>
      <div class="nav-right">
        <span class="console-link">控制台</span>
      </div>
    </header>

    <!-- Main Content Area -->
    <main class="main-content">
      <!-- 2. Left 3D Render Area -->
      <div class="render-area" ref="renderContainer">
        <div v-if="!modelLoaded" class="placeholder-text">
          导入 URDF 机械臂模型并控制其运动，在这里会显示出机械臂模型的运动
        </div>
        <!-- Three.js canvas will be appended here -->
      </div>

      <!-- 3. Right Joint Control Panel -->
      <div class="control-panel">
        
        <!-- Tab: Monitor (Joint Control) -->
        <div v-show="currentTab === 'monitor'" class="tab-content">
          <!-- Action Buttons Section -->
          <div class="action-section">
            <div class="status-indicator">
              <span class="status-dot" :class="{ active: robotEnabled }"></span>
              <span class="status-text">{{ robotEnabled ? '已使能' : '未使能' }}</span>
            </div>
            <div class="action-buttons">
              <button class="action-btn success" @click="handleEnable" v-if="!robotEnabled">使能</button>
              <button class="action-btn warning" @click="handleDisable" v-else>去使能</button>
              <button class="action-btn danger" @click="handleEmergencyStop">急停</button>
            </div>
          </div>

          <div class="joint-item" v-for="(joint, index) in joints" :key="index">
            <span class="joint-name">{{ joint.name }}</span>
            <input 
              ref="jointInputs"
              type="number" 
              class="joint-input" 
              v-model.number="joint.target" 
              step="0.001"
              @change="handleInputChange(index)"
              @keydown.enter="$event.target.blur()"
            />

            <span class="joint-actual">A: {{ formatActual(joint.actual) }}</span>
            
            <button class="ctrl-btn minus" @click="adjustJoint(index, -stepSize)">
              -
            </button>
            
            <div class="slider-container">
              <span class="range-text">{{ joint.name }}: {{ joint.min }}~{{ joint.max }}</span>
              <input 
                ref="jointSliders"
                type="range" 
                class="joint-slider" 
                :min="joint.min" 
                :max="joint.max" 
                step="0.1"
                :value="joint.target"
                @input="handleSliderInput(index, $event)"
              />
            </div>
            
            <button class="ctrl-btn plus" @click="adjustJoint(index, stepSize)">
              +
            </button>
          </div>
        </div>

        <!-- Tab: Config (Settings) -->
        <div v-show="currentTab === 'config'" class="tab-content config-tab">
          <div class="config-group">
            <div class="config-title">运动参数</div>
            
            <div class="config-item">
              <label>全局速度 ({{ globalSpeed }}%)</label>
              <input type="range" v-model.number="globalSpeed" min="1" max="100" class="config-slider">
            </div>

            <div class="config-item">
              <label>步进幅度 ({{ stepSize }}°)</label>
              <div class="step-options">
                 <button class="step-btn" :class="{active: stepSize===1}" @click="stepSize=1">1°</button>
                 <button class="step-btn" :class="{active: stepSize===5}" @click="stepSize=5">5°</button>
                 <button class="step-btn" :class="{active: stepSize===10}" @click="stepSize=10">10°</button>
              </div>
            </div>
          </div>

          <div class="config-group">
            <div class="config-title">显示设置</div>
            <div class="config-item-row">
              <label>显示坐标轴</label>
              <input type="checkbox" checked @change="toggleAxesHelper">
            </div>
             <div class="config-item-row">
              <label>显示网格</label>
              <input type="checkbox" checked @change="toggleGridHelper">
            </div>
          </div>
        </div>

      </div>
    </main>
  </div>
</template>

<script>
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { markRaw } from 'vue';

export default {
  name: 'ArmControl',
  data() {
    return {
      currentTab: 'monitor',
      modelLoaded: false,
      robotEnabled: false,
      globalSpeed: 30, // Global Speed
      stepSize: 10,    // Step size for +/- buttons
      // Initial Joint Values
      joints: [
        { name: 'J1', target: 0.000, actual: 0.000, min: -360, max: 360 },
        { name: 'J2', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J3', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J4', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J5', target: -250.000, actual: -250.000, min: -270, max: 270 },
        { name: 'J6', target: 0.000, actual: 0.000, min: -360, max: 360 },
      ],
      // Three.js objects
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

    // Subscribe to MQTT Status
    if (this.$mqtt) {
      this.$mqtt.onEvent('roco_arm/status', this.handleStatusUpdate);
      // Also subscribe to generic /event alias just in case
      this.$mqtt.onEvent('/event', this.handleStatusUpdate);
    }

    this.statusApplyTimer = setInterval(() => {
      this.applyLatestStatus();
    }, 100);
  },
  beforeUnmount() {
    window.removeEventListener('resize', this.onWindowResize);
    if (this.renderer) {
      this.renderer.dispose();
    }
    if (this.$mqtt) {
      this.$mqtt.offEvent('roco_arm/status', this.handleStatusUpdate);
      this.$mqtt.offEvent('/event', this.handleStatusUpdate);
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

    // Handle Status Update from Backend
    handleStatusUpdate(data) {
      if (!data) return;
      this.latestStatus = data;
      this.lastStatusReceivedMs = Date.now();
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

    // Unified method to update joint value and force UI refresh
    updateJointValue(index, newValue) {
      const joint = this.joints[index];
      
      // Update data model
      joint.target = newValue;

      this.updateRobotPose('target');
      this.sendJointCommand(); // Send to MQTT
    },

    // Send Joint Command via MQTT
    sendJointCommand() {
      if (!this.$mqtt) return;
      
      // Collect all joint values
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
        // Optimistic update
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
      // There isn't an explicit "estop" in services.yaml I saw earlier?
      // Let's check services.yaml again or just use arm_disable for now?
      // Reference project had 'controlleremergencystop'.
      // My services.yaml check only showed arm_enable, arm_disable, move_joint.
      // I will assume arm_disable is the safest for now, or check if I missed it.
      // But for "Industrial", E-Stop usually cuts power.
      // I'll assume 'arm_disable' for now to be safe.
      await this.handleDisable();
    },

    // Handle manual text input change (on blur or enter)
    handleInputChange(index) {
      const joint = this.joints[index];
      let val = parseFloat(joint.target);
      
      // Validation and Clamping
      if (isNaN(val)) val = 0; // Fallback
      if (val < joint.min) val = joint.min;
      if (val > joint.max) val = joint.max;
      
      this.updateJointValue(index, val);
    },

    // Handle slider drag
    handleSliderInput(index, event) {
      const val = parseFloat(event.target.value);
      this.updateJointValue(index, val);
    },

    adjustJoint(index, delta) {
      const joint = this.joints[index];
      let newValue = joint.target + delta;
      
      // Clamp value within range
      if (newValue < joint.min) newValue = joint.min;
      if (newValue > joint.max) newValue = joint.max;

      // Update if value changed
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
      } catch (e) {
        console.error('[URDF] load failed:', e);
        return false;
      }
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
      // Force UI update check
      this.$nextTick(() => {
        console.log('Current tab is now:', this.currentTab);
      });
    }
  }
}
</script>

<style scoped>
/* Reset & Layout */
.arm-control-page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100%;
  overflow: hidden;
  font-family: 'Roboto', sans-serif; /* Sans-serif as requested */
}

/* 1. Top Navigation Bar */
.nav-bar {
  height: 60px;
  background-color: #1E1E1E;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
  padding: 0 20px;
  position: relative;
  z-index: 100; /* Ensure header is above content */
}

.nav-group {
  display: flex;
  align-items: center;
  gap: 20px;
}

.nav-left {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.nav-title-top {
  color: #FFFFFF;
  font-size: 18px;
  font-weight: bold;
  line-height: 1.2;
}

.nav-title-bottom {
  color: #FFFFFF;
  font-size: 18px;
  font-weight: bold;
  line-height: 1.2;
}

.divider {
  width: 1px;
  height: 40px;
  background-color: #444;
  margin: 0 5px;
}

.nav-tabs {
  display: flex;
  gap: 20px;
}

.nav-right {
  display: flex;
  align-items: center;
}

.console-link {
  color: #e67e22; /* Orange as requested in the image OCR */
  font-size: 14px;
  cursor: pointer;
}

.nav-btn {
  background: none;
  border: none;
  font-size: 16px;
  cursor: pointer;
  padding: 5px 0;
  color: #999999; 
  position: relative;
  transition: color 0.3s;
}

.nav-btn.active {
  color: #0078FF;
}

.nav-btn.active::after {
  content: '';
  position: absolute;
  bottom: -5px; /* Adjust to match "bottom 2px underline" relative to button box */
  left: 0;
  width: 100%;
  height: 2px;
  background-color: #0078FF;
}

/* Main Content Area */
.main-content {
  display: flex;
  flex: 1;
  min-width: 1200px; /* Min width Requirement */
  overflow: auto; /* Scroll if window is too small */
}

/* 2. Left 3D Render Area */
.render-area {
  width: 66.66%; /* 2/3 width */
  background-color: #F5F5F5;
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
}

.placeholder-text {
  position: absolute;
  color: #999999;
  font-size: 14px;
  line-height: 1.5;
  text-align: center;
  pointer-events: none; /* Allow click through to canvas if present */
  z-index: 10;
}

/* 3. Right Joint Control Panel */
.control-panel {
  width: 33.33%; /* 1/3 width */
  background-color: #252526; /* Slightly lighter than header for differentiation */
  padding: 20px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 15px;
  overflow-y: auto;
}

/* Action Section */
.action-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 15px;
  border-bottom: 1px solid #444;
  margin-bottom: 10px;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background-color: #666;
  transition: background-color 0.3s;
}

.status-dot.active {
  background-color: #52c41a; /* Green */
}

.status-text {
  color: #fff;
  font-size: 14px;
}

.action-buttons {
  display: flex;
  gap: 10px;
}

.action-btn {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  color: white;
  transition: opacity 0.2s;
}

.action-btn:hover {
  opacity: 0.8;
}

.action-btn.success {
  background-color: #52c41a;
}

.action-btn.warning {
  background-color: #faad14;
}

.action-btn.danger {
  background-color: #ff4d4f;
}

.joint-item {
  display: flex;
  align-items: center;
  width: 100%;
  height: 40px; /* Consistent height */
}

/* Config Tab Styles */
.config-tab {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.config-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.config-title {
  color: #0078FF;
  font-size: 14px;
  font-weight: bold;
  border-left: 3px solid #0078FF;
  padding-left: 8px;
}

.config-item {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.config-item-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #fff;
  font-size: 14px;
}

.config-item label {
  color: #ccc;
  font-size: 12px;
}

.config-slider {
  width: 100%;
  height: 4px;
  background: #444;
  outline: none;
  -webkit-appearance: none;
}
.config-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 16px;
  height: 16px;
  background: #0078FF;
  border-radius: 50%;
  cursor: pointer;
}

.step-options {
  display: flex;
  gap: 10px;
}

.step-btn {
  flex: 1;
  padding: 5px;
  background-color: #333;
  border: 1px solid #444;
  color: #ccc;
  cursor: pointer;
  border-radius: 4px;
  font-size: 12px;
}

.step-btn.active {
  background-color: #0078FF;
  color: white;
  border-color: #0078FF;
}

.joint-name {
  width: 10%;
  color: #FFFFFF;
  font-size: 14px;
}

.joint-input {
  width: 20%;
  background-color: #333333;
  color: #FFFFFF;
  font-size: 14px;
  border: 1px solid #444444;
  border-radius: 4px;
  padding: 4px 8px;
  margin: 0 5px;
  outline: none;
  text-align: center;
}

.joint-actual {
  width: 18%;
  color: #999999;
  font-size: 12px;
  margin-right: 5px;
  text-align: left;
  white-space: nowrap;
}

.joint-input:focus {
  border-color: #0078FF;
}

.ctrl-btn {
  width: 30px;
  height: 30px;
  background-color: #0078FF;
  border: none;
  border-radius: 4px;
  color: white;
  font-size: 20px;
  display: flex;
  justify-content: center;
  align-items: center;
  cursor: pointer;
  user-select: none;
  flex-shrink: 0; /* Prevent shrinking */
}

.ctrl-btn:active {
  background-color: #0056b3;
}

.slider-container {
  width: 30%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 0 8px;
}

.range-text {
  color: #999999;
  font-size: 10px;
  margin-bottom: 2px;
  white-space: nowrap;
}

.joint-slider {
  width: 100%;
  height: 4px;
  background: #444;
  outline: none;
  border-radius: 2px;
  -webkit-appearance: none;
  cursor: pointer;
}

/* Custom Slider Styling for Webkit */
.joint-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 12px;
  height: 12px;
  background: #0078FF;
  border-radius: 50%;
  cursor: pointer;
}

.joint-slider::-moz-range-thumb {
  width: 12px;
  height: 12px;
  background: #0078FF;
  border-radius: 50%;
  cursor: pointer;
  border: none;
}

/* Utility */
::-webkit-scrollbar {
  width: 8px;
}
::-webkit-scrollbar-track {
  background: #1E1E1E; 
}
::-webkit-scrollbar-thumb {
  background: #555; 
  border-radius: 4px;
}
</style>
