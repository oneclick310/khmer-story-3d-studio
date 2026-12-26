import * as THREE from 'three';

/**
 * Interactive Three.js 3D Khmer Storytelling Stage
 * Models a warm Cambodian wooden kitchen, candlelit dinner table, and 3 evolving stylized 3D characters:
 * Mother (ម៉ែ), Son (កូនប្រុស), and Father (ពុក with krama scarf).
 */
export class KhmerStage3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.active = false;
    this.isSpeaking = false;
    this.currentCamera = 'over_shoulder';
    this.currentLighting = 'morning_warm';
    this.currentEmotion = 'gentle';
    this.currentStage = 'childhood';
    this.clock = new THREE.Clock();
    this.steamParticles = [];

    this._initRenderer();
    this._initScene();
    this._buildEnvironment();
    this._buildCharacters();
    this.applySceneConfig({
      cameraPreset: 'over_shoulder',
      lighting: 'morning_warm',
      emotion: 'gentle',
      evolutionStage: 'childhood',
    });
    this._animate();
  }

  _initRenderer() {
    this.renderer = new THREE.WebGLRenderer({
      canvas: this.canvas,
      antialias: true,
      preserveDrawingBuffer: true,
      alpha: false,
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.1;
  }

  _initScene() {
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x2a180d);
    this.scene.fog = new THREE.FogExp2(0x2a180d, 0.055);

    this.camera = new THREE.PerspectiveCamera(42, 9 / 16, 0.1, 60);
    this.cameraTarget = new THREE.Vector3(0, 1.35, 0);
    this.desiredCamPos = new THREE.Vector3(1.15, 1.72, 2.35);
    this.desiredCamTarget = new THREE.Vector3(0.05, 1.35, 0);
    this.camera.position.copy(this.desiredCamPos);

    // Lighting rig
    this.ambientLight = new THREE.AmbientLight(0xffdcb8, 0.65);
    this.scene.add(this.ambientLight);

    this.sunLight = new THREE.DirectionalLight(0xffc985, 1.85);
    this.sunLight.position.set(4.5, 5.2, 3.0);
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(1024, 1024);
    this.scene.add(this.sunLight);

    this.rimLight = new THREE.DirectionalLight(0xff9b54, 0.75);
    this.rimLight.position.set(-3.5, 2.8, -2.5);
    this.scene.add(this.rimLight);

    this.lampLight = new THREE.PointLight(0xffaa44, 0.4, 7.5, 1.6);
    this.lampLight.position.set(0, 0.92, 2.75);
    this.scene.add(this.lampLight);

    this.stoveGlow = new THREE.PointLight(0xff6b2b, 1.1, 3.5, 2);
    this.stoveGlow.position.set(0.65, 0.88, 0.25);
    this.scene.add(this.stoveGlow);
  }

  _createWoodMaterial(baseColor = 0x6f3c21) {
    return new THREE.MeshStandardMaterial({
      color: baseColor,
      roughness: 0.82,
      metalness: 0.04,
    });
  }

  _buildEnvironment() {
    const woodWallMat = this._createWoodMaterial(0x7c4324);
    const woodBeamMat = this._createWoodMaterial(0x4e2814);
    const floorMat = this._createWoodMaterial(0x5b321a);

    // Floor
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), floorMat);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    this.scene.add(floor);

    // Back & Side Wooden Plank Walls
    const backWall = new THREE.Mesh(new THREE.PlaneGeometry(12, 6), woodWallMat);
    backWall.position.set(0, 3, -1.6);
    backWall.receiveShadow = true;
    this.scene.add(backWall);

    const leftWall = new THREE.Mesh(new THREE.PlaneGeometry(10, 6), woodWallMat);
    leftWall.rotation.y = Math.PI / 2;
    leftWall.position.set(-3.4, 3, 2);
    this.scene.add(leftWall);

    // Wooden plank strips for KC Talk look
    for (let y = 0.5; y <= 3.8; y += 0.55) {
      const strip = new THREE.Mesh(new THREE.BoxGeometry(10, 0.04, 0.04), woodBeamMat);
      strip.position.set(0, y, -1.56);
      this.scene.add(strip);
    }

    // Bamboo Dish Rack + White Plates (iconic detail from photo-1, 2, 3, 8)
    const rackGroup = new THREE.Group();
    const bambooMat = new THREE.MeshStandardMaterial({ color: 0xb78b46, roughness: 0.65 });
    const plateMat = new THREE.MeshStandardMaterial({ color: 0xf4eee2, roughness: 0.35 });
    const hBarTop = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 1.55, 8), bambooMat);
    hBarTop.rotation.z = Math.PI / 2;
    hBarTop.position.set(0, 0.35, 0);
    const hBarBot = hBarTop.clone();
    hBarBot.position.set(0, -0.25, 0);
    rackGroup.add(hBarTop, hBarBot);

    for (let i = -3; i <= 3; i++) {
      const vBar = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.72, 8), bambooMat);
      vBar.position.set(i * 0.23, 0.05, 0.04);
      rackGroup.add(vBar);
    }
    for (let p = 0; p < 4; p++) {
      const plate = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.03, 20), plateMat);
      plate.rotation.x = Math.PI / 2;
      plate.position.set(-0.42 + p * 0.28, 0.06, -0.02);
      rackGroup.add(plate);
    }
    rackGroup.position.set(0.35, 2.08, -1.45);
    this.scene.add(rackGroup);

    // Kitchen Counter + Clay Charcoal Stove + Rice Pot (photo-1)
    const counter = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.72, 0.9), woodBeamMat);
    counter.position.set(0.75, 0.36, 0.25);
    counter.receiveShadow = true;
    this.scene.add(counter);

    const clayMat = new THREE.MeshStandardMaterial({ color: 0x994a28, roughness: 0.85 });
    const stove = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.22, 0.34, 18), clayMat);
    stove.position.set(0.62, 0.89, 0.25);
    this.scene.add(stove);

    const potMat = new THREE.MeshStandardMaterial({ color: 0x5c626b, roughness: 0.4, metalness: 0.55 });
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.23, 0.21, 0.22, 20), potMat);
    pot.position.set(0.62, 1.12, 0.25);
    this.scene.add(pot);

    const rice = new THREE.Mesh(
      new THREE.CylinderGeometry(0.21, 0.21, 0.03, 18),
      new THREE.MeshStandardMaterial({ color: 0xf4efe6, roughness: 0.9 })
    );
    rice.position.set(0.62, 1.21, 0.25);
    this.scene.add(rice);

    // Steam particles rising from rice pot
    const steamMat = new THREE.MeshBasicMaterial({
      color: 0xfff7eb,
      transparent: true,
      opacity: 0.24,
      depthWrite: false,
    });
    for (let i = 0; i < 8; i++) {
      const puff = new THREE.Mesh(new THREE.SphereGeometry(0.08 + i * 0.012, 10, 10), steamMat.clone());
      puff.position.set(0.62 + (Math.random() - 0.5) * 0.14, 1.25 + i * 0.16, 0.25 + (Math.random() - 0.5) * 0.12);
      puff.userData = { speed: 0.28 + Math.random() * 0.16, offset: i * 0.4 };
      this.scene.add(puff);
      this.steamParticles.push(puff);
    }

    // Low Round Wooden Dining Table + Oil Lamp (photo-10)
    this.dinnerGroup = new THREE.Group();
    this.dinnerGroup.position.set(0, 0, 2.75);

    const matMesh = new THREE.Mesh(
      new THREE.CylinderGeometry(1.7, 1.7, 0.02, 28),
      new THREE.MeshStandardMaterial({ color: 0xa47d43, roughness: 0.92 })
    );
    matMesh.position.y = 0.01;
    this.dinnerGroup.add(matMesh);

    const tableTop = new THREE.Mesh(
      new THREE.CylinderGeometry(0.74, 0.74, 0.06, 28),
      this._createWoodMaterial(0x884826)
    );
    tableTop.position.y = 0.44;
    tableTop.castShadow = true;
    this.dinnerGroup.add(tableTop);

    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2 + Math.PI / 4;
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.03, 0.44, 8), woodBeamMat);
      leg.position.set(Math.cos(a) * 0.48, 0.22, Math.sin(a) * 0.48);
      this.dinnerGroup.add(leg);
    }

    // Glowing Kerosene Oil Lamp
    const lampBase = new THREE.Mesh(
      new THREE.CylinderGeometry(0.075, 0.09, 0.16, 14),
      new THREE.MeshStandardMaterial({ color: 0x2d3238, roughness: 0.5 })
    );
    lampBase.position.y = 0.55;
    this.lampFlame = new THREE.Mesh(
      new THREE.ConeGeometry(0.035, 0.11, 10),
      new THREE.MeshBasicMaterial({ color: 0xffdf6b })
    );
    this.lampFlame.position.y = 0.69;
    this.dinnerGroup.add(lampBase, this.lampFlame);

    // 3 Rice bowls on table
    const bowlAngles = [Math.PI * 0.92, -Math.PI * 0.5, 0.12];
    for (const a of bowlAngles) {
      const bowl = new THREE.Mesh(
        new THREE.CylinderGeometry(0.11, 0.07, 0.07, 16),
        new THREE.MeshStandardMaterial({ color: 0x32528f, roughness: 0.4 })
      );
      bowl.position.set(Math.cos(a) * 0.46, 0.505, Math.sin(a) * 0.46);
      const bRice = new THREE.Mesh(
        new THREE.SphereGeometry(0.095, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2),
        new THREE.MeshStandardMaterial({ color: 0xf7f4ed })
      );
      bRice.position.set(bowl.position.x, 0.525, bowl.position.z);
      bRice.scale.y = 0.45;
      this.dinnerGroup.add(bowl, bRice);
    }
    this.scene.add(this.dinnerGroup);

    // Subtle Warm Sunbeam Planes
    const beamMat = new THREE.MeshBasicMaterial({
      color: 0xffd596,
      transparent: true,
      opacity: 0.07,
      side: THREE.DoubleSide,
      depthWrite: false,
    });
    this.sunBeams = new THREE.Group();
    for (let i = 0; i < 3; i++) {
      const beam = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 4.5), beamMat);
      beam.position.set(-0.9 + i * 0.8, 1.8, -0.5);
      beam.rotation.z = -0.55;
      this.sunBeams.add(beam);
    }
    this.scene.add(this.sunBeams);
  }

  _buildStylizedCharacter({
    skinColor = 0xd99b6c,
    shirtColor = 0x6b282c,
    pantsColor = 0x2f3b4a,
    hairColor = 0x1d1816,
    hasBun = false,
    hasKrama = false,
    heightScale = 1.0,
  }) {
    const root = new THREE.Group();
    const skinMat = new THREE.MeshStandardMaterial({ color: skinColor, roughness: 0.65 });
    const shirtMat = new THREE.MeshStandardMaterial({ color: shirtColor, roughness: 0.78 });
    const pantsMat = new THREE.MeshStandardMaterial({ color: pantsColor, roughness: 0.85 });
    const hairMat = new THREE.MeshStandardMaterial({ color: hairColor, roughness: 0.75 });

    // Lower body / sampot or pants
    const lower = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.22, 0.78, 16), pantsMat);
    lower.position.y = 0.39;
    lower.castShadow = true;
    root.add(lower);

    // Torso
    const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.185, 0.34, 8, 16), shirtMat);
    torso.position.y = 1.04;
    torso.castShadow = true;
    root.add(torso);

    // Optional Cambodian Krama scarf (Father)
    if (hasKrama) {
      const kramaMat = new THREE.MeshStandardMaterial({ color: 0xb9453c, roughness: 0.8 });
      const collar = new THREE.Mesh(new THREE.TorusGeometry(0.145, 0.038, 10, 20), kramaMat);
      collar.rotation.x = Math.PI / 2;
      collar.position.set(0, 1.31, 0.01);
      const tailL = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.34, 0.03), kramaMat);
      tailL.position.set(-0.11, 1.13, 0.16);
      const tailR = tailL.clone();
      tailR.position.x = 0.11;
      root.add(collar, tailL, tailR);
    }

    // Neck + Head Group
    const headGroup = new THREE.Group();
    headGroup.position.set(0, 1.38, 0);
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.075, 0.12, 12), skinMat);
    neck.position.y = -0.02;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.185, 22, 20), skinMat);
    head.position.y = 0.16;
    head.scale.set(0.95, 1.06, 0.98);
    head.castShadow = true;
    headGroup.add(neck, head);

    // Hair Cap + Bun
    const hairCap = new THREE.Mesh(
      new THREE.SphereGeometry(0.194, 20, 16, 0, Math.PI * 2, 0, Math.PI * 0.48),
      hairMat
    );
    hairCap.position.set(0, 0.205, -0.02);
    hairCap.rotation.x = -0.18;
    headGroup.add(hairCap);

    if (hasBun) {
      const bun = new THREE.Mesh(new THREE.SphereGeometry(0.085, 14, 14), hairMat);
      bun.position.set(0, 0.17, -0.2);
      headGroup.add(bun);
    }

    // Eyes
    const eyeWhiteMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const pupilMat = new THREE.MeshBasicMaterial({ color: 0x1e130c });
    const browMat = new THREE.MeshStandardMaterial({ color: 0x221712 });

    const leftEye = new THREE.Mesh(new THREE.SphereGeometry(0.028, 12, 12), eyeWhiteMat);
    leftEye.position.set(-0.065, 0.175, 0.155);
    const rightEye = leftEye.clone();
    rightEye.position.x = 0.065;

    const leftPupil = new THREE.Mesh(new THREE.SphereGeometry(0.016, 10, 10), pupilMat);
    leftPupil.position.set(-0.065, 0.175, 0.176);
    const rightPupil = leftPupil.clone();
    rightPupil.position.x = 0.065;

    const leftBrow = new THREE.Mesh(new THREE.BoxGeometry(0.058, 0.013, 0.015), browMat);
    leftBrow.position.set(-0.066, 0.222, 0.165);
    const rightBrow = leftBrow.clone();
    rightBrow.position.x = 0.066;

    // Animated Mouth
    const mouth = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.012, 0.036, 6, 10),
      new THREE.MeshStandardMaterial({ color: 0x8e4238, roughness: 0.6 })
    );
    mouth.rotation.z = Math.PI / 2;
    mouth.position.set(0, 0.085, 0.165);

    headGroup.add(leftEye, rightEye, leftPupil, rightPupil, leftBrow, rightBrow, mouth);
    root.add(headGroup);

    // Arms
    const armL = new THREE.Group();
    armL.position.set(-0.22, 1.24, 0);
    const armLMesh = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.36, 6, 12), shirtMat);
    armLMesh.position.y = -0.2;
    const handL = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 12), skinMat);
    handL.position.y = -0.42;
    armL.add(armLMesh, handL);

    const armR = new THREE.Group();
    armR.position.set(0.22, 1.24, 0);
    const armRMesh = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.36, 6, 12), shirtMat);
    armRMesh.position.y = -0.2;
    const handR = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 12), skinMat);
    handR.position.y = -0.42;
    armR.add(armRMesh, handR);

    root.add(armL, armR);
    root.scale.setScalar(heightScale);

    return {
      root,
      headGroup,
      armL,
      armR,
      leftBrow,
      rightBrow,
      mouth,
      shirtMat,
      hairMat,
    };
  }

  _buildCharacters() {
    // Mother (ម៉ែ) — maroon blouse & bun
    this.mother = this._buildStylizedCharacter({
      skinColor: 0xdca072,
      shirtColor: 0x6b282e,
      pantsColor: 0x2c3c47,
      hairColor: 0x1b1716,
      hasBun: true,
      heightScale: 1.0,
    });
    this.mother.root.position.set(0.05, 0, 0.05);
    this.mother.root.rotation.y = 0.45;
    // Wooden cooking spoon in Mother's right hand
    const spoon = new THREE.Mesh(
      new THREE.CylinderGeometry(0.015, 0.018, 0.62, 8),
      this._createWoodMaterial(0x7c4623)
    );
    spoon.position.set(0, -0.45, 0.16);
    spoon.rotation.x = 0.55;
    this.mother.armR.add(spoon);
    this.mother.spoon = spoon;
    this.scene.add(this.mother.root);

    // Son (កូនប្រុស) — evolves from child (yellow shirt) -> youth (blue) -> adult (white)
    this.son = this._buildStylizedCharacter({
      skinColor: 0xd99968,
      shirtColor: 0xd89a32,
      pantsColor: 0x3b4859,
      hairColor: 0x141212,
      hasBun: false,
      heightScale: 0.78,
    });
    this.son.root.position.set(-0.78, 0, 0.92);
    this.son.root.rotation.y = 2.45;
    this.scene.add(this.son.root);

    // Father (ពុក) — khaki shirt & checkered red krama scarf (at dinner table)
    this.father = this._buildStylizedCharacter({
      skinColor: 0xc98859,
      shirtColor: 0x6e563c,
      pantsColor: 0x2c2b29,
      hairColor: 0x1e1a18,
      hasKrama: true,
      heightScale: 1.04,
    });
    this.father.root.position.set(0, -0.34, 2.02);
    this.father.root.rotation.y = 0;
    this.scene.add(this.father.root);
  }

  applySceneConfig({ cameraPreset, lighting, emotion, evolutionStage }) {
    this.currentCamera = cameraPreset || 'over_shoulder';
    this.currentLighting = lighting || 'morning_warm';
    this.currentEmotion = emotion || 'gentle';
    this.currentStage = evolutionStage || 'childhood';

    // 1. Character Appearance Evolution (ការវិវត្តន៍រូបរាង)
    if (this.currentStage === 'childhood') {
      this.son.root.scale.setScalar(0.78);
      this.son.shirtMat.color.setHex(0xd89a32); // Mustard yellow child shirt
      this.mother.hairMat.color.setHex(0x1b1716);
      this.mother.shirtMat.color.setHex(0x6b282e);
    } else if (this.currentStage === 'youth') {
      this.son.root.scale.setScalar(0.94);
      this.son.shirtMat.color.setHex(0x4e77a6); // Teenage school blue shirt
      this.mother.hairMat.color.setHex(0x302b29);
      this.mother.shirtMat.color.setHex(0x64272d);
    } else {
      // adult evolved
      this.son.root.scale.setScalar(1.07);
      this.son.shirtMat.color.setHex(0xf1ede4); // Crisp grown-up white shirt
      this.mother.hairMat.color.setHex(0x7c7975); // Silver-streaked older mother hair
      this.mother.shirtMat.color.setHex(0x7a2f39);
    }

    // 2. Lighting Moods
    if (this.currentLighting === 'evening_lamp') {
      this.scene.background.setHex(0x140d09);
      this.scene.fog.color.setHex(0x140d09);
      this.ambientLight.intensity = 0.34;
      this.sunLight.intensity = 0.35;
      this.lampLight.intensity = 2.6;
      this.sunBeams.visible = false;
    } else if (this.currentLighting === 'sunset_gold') {
      this.scene.background.setHex(0x4c2817);
      this.scene.fog.color.setHex(0x4c2817);
      this.ambientLight.intensity = 0.78;
      this.sunLight.color.setHex(0xff9f52);
      this.sunLight.intensity = 2.2;
      this.lampLight.intensity = 0.25;
      this.sunBeams.visible = true;
    } else {
      this.scene.background.setHex(0x2a180d);
      this.scene.fog.color.setHex(0x2a180d);
      this.ambientLight.intensity = 0.68;
      this.sunLight.color.setHex(0xffc985);
      this.sunLight.intensity = 1.85;
      this.lampLight.intensity = 0.35;
      this.sunBeams.visible = true;
    }

    // 3. Facial Emotions (eyebrows & head tilt)
    const setEmotion = (char, emo) => {
      if (emo === 'worried' || emo === 'sad') {
        char.leftBrow.rotation.z = 0.26;
        char.rightBrow.rotation.z = -0.26;
      } else if (emo === 'happy') {
        char.leftBrow.rotation.z = -0.14;
        char.rightBrow.rotation.z = 0.14;
      } else {
        char.leftBrow.rotation.z = 0;
        char.rightBrow.rotation.z = 0;
      }
    };
    setEmotion(this.mother, this.currentEmotion);
    setEmotion(this.son, this.currentEmotion);
    setEmotion(this.father, 'gentle');

    // 4. Character Positions & Camera Framing (matching KC Talk shots)
    if (this.currentCamera === 'dinner_table') {
      this.mother.root.position.set(-0.92, -0.34, 2.85);
      this.mother.root.rotation.y = 1.35;
      this.mother.spoon.visible = false;
      this.son.root.position.set(0.92, -0.26, 2.85);
      this.son.root.rotation.y = -1.35;
      this.father.root.visible = true;
      this.desiredCamPos.set(0.0, 2.15, 4.75);
      this.desiredCamTarget.set(0.0, 0.72, 2.55);
    } else if (this.currentCamera === 'evolved_sunset') {
      this.mother.root.position.set(0.32, 0, 0.45);
      this.mother.root.rotation.y = -0.15;
      this.mother.spoon.visible = false;
      this.son.root.position.set(-0.36, 0, 0.45);
      this.son.root.rotation.y = 0.15;
      this.father.root.visible = false;
      this.desiredCamPos.set(0.0, 1.65, 2.45);
      this.desiredCamTarget.set(0.0, 1.38, 0.45);
    } else {
      // Kitchen setup (photo-1 through photo-9)
      this.mother.root.position.set(0.05, 0, 0.05);
      this.mother.root.rotation.y = this.currentCamera === 'mother_medium' ? -0.12 : 0.45;
      this.mother.spoon.visible = true;
      this.son.root.position.set(-0.78, 0, 0.92);
      this.son.root.rotation.y = this.currentCamera === 'boy_closeup' ? 0.35 : 2.35;
      this.father.root.visible = false;

      if (this.currentCamera === 'mother_medium') {
        this.desiredCamPos.set(-0.22, 1.56, 1.48);
        this.desiredCamTarget.set(0.05, 1.44, 0.05);
      } else if (this.currentCamera === 'boy_closeup') {
        this.desiredCamPos.set(-0.46, 1.25 * this.son.root.scale.y + 0.1, 1.78);
        this.desiredCamTarget.set(-0.76, 1.35 * this.son.root.scale.y, 0.92);
      } else if (this.currentCamera === 'mother_stirring') {
        this.desiredCamPos.set(0.38, 1.56, 1.35);
        this.desiredCamTarget.set(0.16, 1.38, 0.1);
      } else {
        // over_shoulder
        this.desiredCamPos.set(-1.18, 1.68, 1.82);
        this.desiredCamTarget.set(0.18, 1.25, 0.1);
      }
    }
  }

  resize(width, height) {
    if (!width || !height) return;
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);
  }

  setSpeaking(speaking) {
    this.isSpeaking = Boolean(speaking);
  }

  captureSnapshotDataUrl() {
    this.renderer.render(this.scene, this.camera);
    return this.canvas.toDataURL('image/jpeg', 0.92);
  }

  /** Record a live animated WebM clip directly from the Three.js WebGL canvas */
  captureAnimatedClip(durationMs = 4000) {
    return new Promise((resolve, reject) => {
      try {
        const stream = this.canvas.captureStream(25);
        const mimeType = MediaRecorder.isTypeSupported('video/webm;codecs=vp9')
          ? 'video/webm;codecs=vp9'
          : 'video/webm';
        const recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 2_800_000 });
        const chunks = [];
        recorder.ondataavailable = (e) => {
          if (e.data && e.data.size > 0) chunks.push(e.data);
        };
        recorder.onstop = () => {
          resolve(new Blob(chunks, { type: 'video/webm' }));
        };
        recorder.onerror = (e) => reject(e);
        recorder.start();
        setTimeout(() => {
          if (recorder.state !== 'inactive') recorder.stop();
        }, durationMs);
      } catch (err) {
        reject(err);
      }
    });
  }

  _animate() {
    requestAnimationFrame(() => this._animate());
    if (!this.active) return;

    const t = this.clock.getElapsedTime();

    // Smooth camera lerp + subtle handheld storytelling breath
    const breathX = Math.sin(t * 0.65) * 0.035;
    const breathY = Math.cos(t * 0.5) * 0.022;
    this.camera.position.lerp(
      new THREE.Vector3(this.desiredCamPos.x + breathX, this.desiredCamPos.y + breathY, this.desiredCamPos.z),
      0.06
    );
    this.cameraTarget.lerp(this.desiredCamTarget, 0.08);
    this.camera.lookAt(this.cameraTarget);

    // Mother stirring & breathing animation
    this.mother.armR.rotation.x = -0.68 + Math.sin(t * 2.1) * 0.14;
    this.mother.armR.rotation.z = -0.15 + Math.cos(t * 2.1) * 0.08;
    this.mother.headGroup.rotation.x =
      this.currentEmotion === 'sad' ? 0.24 : 0.05 + Math.sin(t * 1.1) * 0.04;
    this.mother.headGroup.rotation.y = Math.sin(t * 0.7) * 0.08;

    // Son subtle breathing & sad look-down
    this.son.headGroup.rotation.x =
      this.currentEmotion === 'sad' ? 0.34 : 0.02 + Math.sin(t * 0.9 + 1) * 0.03;

    // Talking mouth movement synced when audio plays
    const mouthScale = this.isSpeaking ? 1.0 + Math.abs(Math.sin(t * 15)) * 1.7 : 0.85;
    this.mother.mouth.scale.set(1, mouthScale, 1);
    this.son.mouth.scale.set(1, this.isSpeaking && this.currentCamera === 'boy_closeup' ? mouthScale : 0.85, 1);

    // Flickering kerosene oil lamp & stove embers
    if (this.lampFlame) {
      const flick = 1 + Math.sin(t * 14) * 0.12 + Math.cos(t * 23) * 0.08;
      this.lampFlame.scale.set(1, flick, 1);
      if (this.currentLighting === 'evening_lamp') {
        this.lampLight.intensity = 2.45 + Math.sin(t * 12) * 0.25;
      }
    }
    this.stoveGlow.intensity = 0.95 + Math.sin(t * 7) * 0.2;

    // Rising rice pot steam
    for (const puff of this.steamParticles) {
      puff.position.y += puff.userData.speed * 0.012;
      puff.position.x += Math.sin(t * 1.5 + puff.userData.offset) * 0.0012;
      if (puff.position.y > 2.45) {
        puff.position.y = 1.24;
        puff.position.x = 0.62 + (Math.random() - 0.5) * 0.12;
      }
      const norm = (puff.position.y - 1.24) / 1.21;
      puff.material.opacity = Math.sin(norm * Math.PI) * 0.22;
    }

    this.renderer.render(this.scene, this.camera);
  }
}
