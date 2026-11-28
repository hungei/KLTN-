/**
 * buildRealisticModels.mjs
 *
 * Generates photorealistic, high-detail 3D models (.glb) with PBR materials
 * for the 3D PC Builder studio.
 */
import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import fs from 'fs';
import path from 'path';

// Polyfill FileReader for Node.js GLTFExporter
globalThis.FileReader = class FileReader {
  readAsArrayBuffer(blob) {
    blob.arrayBuffer().then((buf) => {
      this.result = buf;
      if (this.onload) this.onload({ target: this });
      if (this.onloadend) this.onloadend({ target: this });
    });
  }
  readAsDataURL(blob) {
    blob.arrayBuffer().then((buf) => {
      this.result = 'data:application/octet-stream;base64,' + Buffer.from(buf).toString('base64');
      if (this.onload) this.onload({ target: this });
      if (this.onloadend) this.onloadend({ target: this });
    });
  }
};

const MODELS_DIR = path.resolve('public/models');

function ensureDir(dir) {
  if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
}

function exportSceneToGLB(scene, outputPath) {
  return new Promise((resolve, reject) => {
    const exporter = new GLTFExporter();
    exporter.parse(
      scene,
      (glb) => {
        fs.writeFileSync(outputPath, Buffer.from(glb));
        const sizeMb = (glb.byteLength / (1024 * 1024)).toFixed(2);
        console.log(`[GLB BUILDER] Successfully generated: ${outputPath} (${sizeMb} MB)`);
        resolve(outputPath);
      },
      (err) => {
        console.error(`[GLB BUILDER] Failed generating ${outputPath}:`, err);
        reject(err);
      },
      { binary: true }
    );
  });
}

// ─────────────────────────────────────────────────────────────────────────────
// 1. GPU: ASUS ROG STRIX GEFORCE RTX 4090 OC
// ─────────────────────────────────────────────────────────────────────────────
function buildRealisticGPU() {
  const root = new THREE.Group();
  root.name = 'ASUS_ROG_Strix_RTX_4090';

  // Materials
  const metalShroudMat = new THREE.MeshStandardMaterial({
    name: 'DieCast_Metal_Shroud',
    color: 0x1e222d,
    metalness: 0.92,
    roughness: 0.22,
  });

  const aluminumBackplateMat = new THREE.MeshStandardMaterial({
    name: 'Brushed_Aluminum_Backplate',
    color: 0x252b38,
    metalness: 0.95,
    roughness: 0.18,
  });

  const finStackMat = new THREE.MeshStandardMaterial({
    name: 'NickelPlated_FinStack',
    color: 0xd8dde6,
    metalness: 0.96,
    roughness: 0.12,
  });

  const heatpipeMat = new THREE.MeshStandardMaterial({
    name: 'Nickel_Heatpipes',
    color: 0xe2e8f0,
    metalness: 0.98,
    roughness: 0.08,
  });

  const fanBladeMat = new THREE.MeshStandardMaterial({
    name: 'AxialTech_Blades',
    color: 0x0f131a,
    metalness: 0.6,
    roughness: 0.35,
  });

  const rgbBarMat = new THREE.MeshStandardMaterial({
    name: 'RGB_Illuminated_Bar',
    color: 0x00f0ff,
    emissive: 0x00f0ff,
    emissiveIntensity: 3.5,
    metalness: 0.1,
    roughness: 0.1,
  });

  const pcieBracketMat = new THREE.MeshStandardMaterial({
    name: 'Mirror_Stainless_IO_Bracket',
    color: 0xf1f5f9,
    metalness: 0.99,
    roughness: 0.05,
  });

  const goldPinMat = new THREE.MeshStandardMaterial({
    name: 'Gold_Plated_PCIe_Pins',
    color: 0xf59e0b,
    metalness: 0.98,
    roughness: 0.15,
  });

  const length = 1.65;
  const height = 0.54;
  const thickness = 0.28;

  // 1.1 Main Exoskeleton Metal Shroud
  const shroud = new THREE.Mesh(
    new THREE.BoxGeometry(length, height, thickness * 0.4),
    metalShroudMat
  );
  shroud.position.set(0, 0, thickness * 0.3);
  root.add(shroud);

  // 1.2 Brushed Aluminum Backplate (Top/Back)
  const backplate = new THREE.Mesh(
    new THREE.BoxGeometry(length, height * 0.96, 0.015),
    aluminumBackplateMat
  );
  backplate.position.set(0, 0, -thickness * 0.5);
  root.add(backplate);

  // Flow-through vent cutout on backplate
  const vent = new THREE.Mesh(
    new THREE.BoxGeometry(0.42, height * 0.7, 0.018),
    finStackMat
  );
  vent.position.set(length * 0.32, 0, -thickness * 0.5);
  root.add(vent);

  // 1.3 Dense Heatsink Fin Array (Simulated with finely layered fins)
  const finCount = 28;
  const finSpacing = (length * 0.9) / finCount;
  for (let i = 0; i < finCount; i++) {
    const finX = -length * 0.45 + i * finSpacing;
    const fin = new THREE.Mesh(
      new THREE.BoxGeometry(0.008, height * 0.85, thickness * 0.65),
      finStackMat
    );
    fin.position.set(finX, 0, 0);
    root.add(fin);
  }

  // 1.4 Heatpipes running through the fin stack
  for (let h = 0; h < 5; h++) {
    const pipeY = -height * 0.3 + h * 0.15;
    const pipe = new THREE.Mesh(
      new THREE.CylinderGeometry(0.016, 0.016, length * 0.92, 16),
      heatpipeMat
    );
    pipe.rotation.z = Math.PI / 2;
    pipe.position.set(0, pipeY, 0.02);
    root.add(pipe);
  }

  // 1.5 Triple Axial-Tech Fans with Outer Barrier Rings
  const fanRadius = 0.22;
  const fanPositions = [-0.52, 0, 0.52];
  fanPositions.forEach((fx, idx) => {
    const fanGroup = new THREE.Group();
    fanGroup.position.set(fx, 0, thickness * 0.48);

    // Barrier ring
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(fanRadius * 0.96, 0.012, 16, 48),
      aluminumBackplateMat
    );
    fanGroup.add(ring);

    // RGB Halo ring
    const halo = new THREE.Mesh(
      new THREE.TorusGeometry(fanRadius * 0.88, 0.008, 12, 36),
      rgbBarMat
    );
    fanGroup.add(halo);

    // Motor Hub
    const hub = new THREE.Mesh(
      new THREE.CylinderGeometry(fanRadius * 0.32, fanRadius * 0.32, 0.02, 32),
      metalShroudMat
    );
    hub.rotation.x = Math.PI / 2;
    fanGroup.add(hub);

    // 9 Sickle Blades
    for (let b = 0; b < 9; b++) {
      const angle = (b / 9) * Math.PI * 2;
      const blade = new THREE.Mesh(
        new THREE.BoxGeometry(fanRadius * 0.55, 0.045, 0.006),
        fanBladeMat
      );
      blade.position.set(
        Math.cos(angle) * fanRadius * 0.55,
        Math.sin(angle) * fanRadius * 0.55,
        0
      );
      blade.rotation.z = angle + 0.45;
      blade.rotation.y = 0.35;
      fanGroup.add(blade);
    }

    root.add(fanGroup);
  });

  // 1.6 Full-length Illuminated ARGB Side Edge & Strix Logo Bar
  const rgbEdge = new THREE.Mesh(
    new THREE.BoxGeometry(length * 0.92, 0.035, 0.035),
    rgbBarMat
  );
  rgbEdge.position.set(0, height * 0.48, thickness * 0.35);
  root.add(rgbEdge);

  // 1.7 I/O Bracket & Display Ports (Rear)
  const ioBracket = new THREE.Mesh(
    new THREE.BoxGeometry(0.015, height * 1.15, thickness * 1.1),
    pcieBracketMat
  );
  ioBracket.position.set(-length * 0.51, 0, 0);
  root.add(ioBracket);

  // 1.8 PCIe x16 Gold Fingers & Bracket Tab
  const pciePCB = new THREE.Mesh(
    new THREE.BoxGeometry(0.65, 0.07, 0.012),
    goldPinMat
  );
  pciePCB.position.set(-0.25, -height * 0.53, 0);
  root.add(pciePCB);

  return root;
}

// ─────────────────────────────────────────────────────────────────────────────
// 2. RAM: G.SKILL TRIDENT Z5 RGB DDR5
// ─────────────────────────────────────────────────────────────────────────────
function buildRealisticRAM() {
  const root = new THREE.Group();
  root.name = 'GSKILL_Trident_Z5_RGB_DDR5';

  const heatsinkBlackMat = new THREE.MeshStandardMaterial({
    name: 'Anodized_Matte_Aluminum',
    color: 0x181c24,
    metalness: 0.92,
    roughness: 0.2,
  });

  const heatsinkSilverMat = new THREE.MeshStandardMaterial({
    name: 'Brushed_Silver_Inlay',
    color: 0xccd5e1,
    metalness: 0.96,
    roughness: 0.12,
  });

  const diffuserRGBMat = new THREE.MeshStandardMaterial({
    name: 'RGB_Lightbar_Diffuser',
    color: 0x00f0ff,
    emissive: 0x00f0ff,
    emissiveIntensity: 3.2,
    roughness: 0.15,
    metalness: 0.05,
  });

  const goldContactMat = new THREE.MeshStandardMaterial({
    name: 'Gold_DDR5_Contacts',
    color: 0xd97706,
    metalness: 0.98,
    roughness: 0.18,
  });

  const length = 0.65;
  const height = 0.22;
  const thickness = 0.04;

  // Main Black Heatsink Plate
  const mainPlate = new THREE.Mesh(
    new THREE.BoxGeometry(length, height * 0.78, thickness),
    heatsinkBlackMat
  );
  mainPlate.position.set(0, 0, 0);
  root.add(mainPlate);

  // Brushed Silver Sweeping Fin Accent
  const silverAccent = new THREE.Mesh(
    new THREE.BoxGeometry(length * 0.75, height * 0.35, thickness * 1.05),
    heatsinkSilverMat
  );
  silverAccent.position.set(0.02, -0.01, 0);
  root.add(silverAccent);

  // Sculpted ARGB Crystalline Diffuser Top
  const lightbar = new THREE.Mesh(
    new THREE.BoxGeometry(length * 0.98, 0.038, thickness * 1.1),
    diffuserRGBMat
  );
  lightbar.position.set(0, height * 0.42, 0);
  root.add(lightbar);

  // DDR5 Gold-plated contact edge
  const contacts = new THREE.Mesh(
    new THREE.BoxGeometry(length * 0.92, 0.035, 0.008),
    goldContactMat
  );
  contacts.position.set(0, -height * 0.42, 0);
  root.add(contacts);

  return root;
}

// ─────────────────────────────────────────────────────────────────────────────
// 3. MOTHERBOARD: ASUS ROG MAXIMUS Z790 HERO
// ─────────────────────────────────────────────────────────────────────────────
function buildRealisticMotherboard() {
  const root = new THREE.Group();
  root.name = 'ASUS_ROG_Maximus_Z790_HERO';

  const pcbMat = new THREE.MeshStandardMaterial({
    name: 'Matte_Black_8Layer_PCB',
    color: 0x0c0f14,
    metalness: 0.3,
    roughness: 0.8,
  });

  const vrmHeatsinkMat = new THREE.MeshStandardMaterial({
    name: 'Massive_VRM_Heatsink',
    color: 0x1b202c,
    metalness: 0.94,
    roughness: 0.18,
  });

  const mirrorCoverMat = new THREE.MeshStandardMaterial({
    name: 'Polymo_Lighting_Mirror_Cover',
    color: 0x0f172a,
    metalness: 0.98,
    roughness: 0.04,
  });

  const rgbLogoMat = new THREE.MeshStandardMaterial({
    name: 'RGB_ROG_Eye_Aura',
    color: 0x00f0ff,
    emissive: 0x00f0ff,
    emissiveIntensity: 3.0,
    metalness: 0.2,
  });

  const pcieReinforcedMat = new THREE.MeshStandardMaterial({
    name: 'SafeSlot_PCIe_Shielding',
    color: 0xd1d5db,
    metalness: 0.96,
    roughness: 0.14,
  });

  const socketNickelMat = new THREE.MeshStandardMaterial({
    name: 'LGA1700_Socket_Lever',
    color: 0xe5e7eb,
    metalness: 0.98,
    roughness: 0.1,
  });

  const w = 1.30;
  const h = 1.50;

  // PCB Base
  const pcb = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.016), pcbMat);
  root.add(pcb);

  // Massive VRM L-Shaped Heatsinks (Top & Left of CPU)
  const vrmTop = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.18, 0.09), vrmHeatsinkMat);
  vrmTop.position.set(-0.15, 0.52, 0.05);
  root.add(vrmTop);

  const vrmLeft = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.58, 0.09), vrmHeatsinkMat);
  vrmLeft.position.set(-0.5, 0.22, 0.05);
  root.add(vrmLeft);

  // Integrated I/O Cover with Mirror Polymo Lighting
  const ioCover = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.72, 0.12), mirrorCoverMat);
  ioCover.position.set(-0.52, 0.28, 0.065);
  root.add(ioCover);

  // RGB ROG Eye Logo
  const rgbEye = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.12, 0.01), rgbLogoMat);
  rgbEye.position.set(-0.52, 0.35, 0.13);
  root.add(rgbEye);

  // LGA1700 Socket Area
  const socketPlate = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.32, 0.02), socketNickelMat);
  socketPlate.position.set(-0.15, 0.22, 0.02);
  root.add(socketPlate);

  // 4x DDR5 Slots
  for (let r = 0; r < 4; r++) {
    const ramSlot = new THREE.Mesh(
      new THREE.BoxGeometry(0.04, 0.7, 0.03),
      new THREE.MeshStandardMaterial({ color: 0x111827, metalness: 0.5, roughness: 0.5 })
    );
    ramSlot.position.set(0.18 + r * 0.07, 0.22, 0.02);
    root.add(ramSlot);
  }

  // 2x PCIe 5.0 x16 Reinforced SafeSlots
  [-0.18, -0.45].forEach((yPos) => {
    const pcie = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.055, 0.045), pcieReinforcedMat);
    pcie.position.set(-0.05, yPos, 0.03);
    root.add(pcie);
  });

  // M.2 Shield Frozr / Armor Armor Heatsink Blocks
  const m2Shield = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.22, 0.04), vrmHeatsinkMat);
  m2Shield.position.set(-0.05, 0.0, 0.03);
  root.add(m2Shield);

  const chipsetShield = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.38, 0.04), vrmHeatsinkMat);
  chipsetShield.position.set(0.35, -0.42, 0.03);
  root.add(chipsetShield);

  return root;
}

// ─────────────────────────────────────────────────────────────────────────────
// 4. COOLER: NZXT KRAKEN ELITE 360 RGB LCD
// ─────────────────────────────────────────────────────────────────────────────
function buildRealisticCooler() {
  const root = new THREE.Group();
  root.name = 'NZXT_Kraken_Elite_360_RGB';

  const radMat = new THREE.MeshStandardMaterial({
    name: 'Black_Aluminum_Radiator',
    color: 0x11161f,
    metalness: 0.9,
    roughness: 0.25,
  });

  const pumpMat = new THREE.MeshStandardMaterial({
    name: 'Pump_Cylinder_Housing',
    color: 0x18202d,
    metalness: 0.95,
    roughness: 0.15,
  });

  const lcdMat = new THREE.MeshStandardMaterial({
    name: 'RGB_LCD_Display_24Inch',
    color: 0x00f0ff,
    emissive: 0x00f0ff,
    emissiveIntensity: 2.8,
    roughness: 0.1,
  });

  const fanHaloMat = new THREE.MeshStandardMaterial({
    name: 'RGB_AER_Fan_Ring',
    color: 0x00f0ff,
    emissive: 0x00f0ff,
    emissiveIntensity: 3.2,
  });

  const tubingMat = new THREE.MeshStandardMaterial({
    name: 'Braided_Sleeved_Tubing',
    color: 0x1f2937,
    roughness: 0.7,
  });

  // 4.1 Pump Head with 2.36" LCD Screen
  const pumpHead = new THREE.Group();
  pumpHead.position.set(0, 0, 0.06);

  const pumpBody = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.09, 48), pumpMat);
  pumpBody.rotation.x = Math.PI / 2;
  pumpHead.add(pumpBody);

  const screen = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.01, 48), lcdMat);
  screen.rotation.x = Math.PI / 2;
  screen.position.set(0, 0, 0.05);
  pumpHead.add(screen);

  root.add(pumpHead);

  // 4.2 360mm Radiator + 3x 120mm RGB Fans (Top Mount Offset)
  const radGroup = new THREE.Group();
  radGroup.position.set(0, 0.86, -0.06);

  const radiator = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.08, 0.45), radMat);
  radGroup.add(radiator);

  [-0.48, 0, 0.48].forEach((fx) => {
    const fan = new THREE.Mesh(new THREE.TorusGeometry(0.19, 0.015, 16, 48), fanHaloMat);
    fan.rotation.x = Math.PI / 2;
    fan.position.set(fx, -0.045, 0);
    radGroup.add(fan);
  });

  root.add(radGroup);

  // 4.3 Flexible Sleeved Tubing connecting Pump to Radiator
  for (let t = -1; t <= 1; t += 2) {
    const curve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(0.08 * t, 0.05, 0.06),
      new THREE.Vector3(0.35 * t, 0.5, 0.25),
      new THREE.Vector3(0.3 * t, 0.82, -0.02)
    );
    const tubeGeo = new THREE.TubeGeometry(curve, 32, 0.022, 16, false);
    const tube = new THREE.Mesh(tubeGeo, tubingMat);
    root.add(tube);
  }

  return root;
}

// ─────────────────────────────────────────────────────────────────────────────
// 5. CASE: HYTE Y70 TOUCH SNOW WHITE
// ─────────────────────────────────────────────────────────────────────────────
function buildRealisticCase() {
  const root = new THREE.Group();
  root.name = 'HYTE_Y70_Touch_Snow_White';

  const chassisWhiteMat = new THREE.MeshStandardMaterial({
    name: 'Snow_White_Chassis',
    color: 0xf8fafc,
    metalness: 0.45,
    roughness: 0.35,
  });

  const darkSteelMat = new THREE.MeshStandardMaterial({
    name: 'Interior_Dark_Steel',
    color: 0x1e293b,
    metalness: 0.85,
    roughness: 0.25,
  });

  const glassMat = new THREE.MeshPhysicalMaterial({
    name: 'Ultra_Clear_Tempered_Glass',
    color: 0xffffff,
    transparent: true,
    opacity: 0.25,
    roughness: 0.05,
    metalness: 0.1,
    transmission: 0.9,
    ior: 1.52,
  });

  const touchscreenMat = new THREE.MeshStandardMaterial({
    name: 'RGB_Touchscreen_4K_Corner',
    color: 0x00f0ff,
    emissive: 0x00f0ff,
    emissiveIntensity: 2.2,
    roughness: 0.1,
  });

  const w = 2.2;
  const h = 2.5;
  const d = 1.3;

  // Floor Base & PSU Chamber
  const floor = new THREE.Mesh(new THREE.BoxGeometry(w, 0.12, d), chassisWhiteMat);
  floor.position.set(0, -h * 0.5, 0);
  root.add(floor);

  // Roof with Airflow Grille
  const roof = new THREE.Mesh(new THREE.BoxGeometry(w, 0.12, d), chassisWhiteMat);
  roof.position.set(0, h * 0.5, 0);
  root.add(roof);

  // Rear I/O Frame
  const rear = new THREE.Mesh(new THREE.BoxGeometry(0.12, h, d), darkSteelMat);
  rear.position.set(-w * 0.5, 0, 0);
  root.add(rear);

  // Interior Motherboard Tray Plate
  const tray = new THREE.Mesh(new THREE.BoxGeometry(w * 0.65, h * 0.72, 0.02), darkSteelMat);
  tray.position.set(-0.18, 0.22, -d * 0.45);
  root.add(tray);

  // Corner 4K Capacitive Touchscreen (HYTE Y70 Signature Corner)
  const screenCorner = new THREE.Mesh(new THREE.BoxGeometry(0.28, h * 0.85, 0.03), touchscreenMat);
  screenCorner.position.set(w * 0.44, 0, d * 0.44);
  screenCorner.rotation.y = -Math.PI / 4;
  root.add(screenCorner);

  // Front Tempered Glass
  const frontGlass = new THREE.Mesh(new THREE.BoxGeometry(w * 0.68, h * 0.85, 0.02), glassMat);
  frontGlass.position.set(0.08, 0, d * 0.5);
  root.add(frontGlass);

  // Side Tempered Glass
  const sideGlass = new THREE.Mesh(new THREE.BoxGeometry(0.02, h * 0.85, d * 0.68), glassMat);
  sideGlass.position.set(w * 0.5, 0, 0.08);
  root.add(sideGlass);

  return root;
}

// ─────────────────────────────────────────────────────────────────────────────
// Build and export all models
// ─────────────────────────────────────────────────────────────────────────────
async function generateAll() {
  ensureDir(path.join(MODELS_DIR, 'gpu'));
  ensureDir(path.join(MODELS_DIR, 'ram'));
  ensureDir(path.join(MODELS_DIR, 'motherboard'));
  ensureDir(path.join(MODELS_DIR, 'cooler'));
  ensureDir(path.join(MODELS_DIR, 'case'));

  console.log('--- Generating Photorealistic 3D GLB Models ---');

  // 1. GPU
  const gpuScene = new THREE.Scene();
  gpuScene.add(buildRealisticGPU());
  await exportSceneToGLB(gpuScene, path.join(MODELS_DIR, 'gpu/rtx4090_strix.glb'));

  // 2. RAM
  const ramScene = new THREE.Scene();
  ramScene.add(buildRealisticRAM());
  await exportSceneToGLB(ramScene, path.join(MODELS_DIR, 'ram/trident_z5.glb'));

  // 3. Motherboard
  const mbScene = new THREE.Scene();
  mbScene.add(buildRealisticMotherboard());
  await exportSceneToGLB(mbScene, path.join(MODELS_DIR, 'motherboard/rog_maximus_z790.glb'));

  // 4. Cooler
  const coolerScene = new THREE.Scene();
  coolerScene.add(buildRealisticCooler());
  await exportSceneToGLB(coolerScene, path.join(MODELS_DIR, 'cooler/kraken_elite_360.glb'));

  // 5. Case
  const caseScene = new THREE.Scene();
  caseScene.add(buildRealisticCase());
  await exportSceneToGLB(caseScene, path.join(MODELS_DIR, 'case/hyte_y70_touch.glb'));

  console.log('✅ ALL GLB MODELS COMPILED SUCCESSFULLY!');
}

generateAll().catch((err) => {
  console.error('Fatal error generating models:', err);
  process.exit(1);
});
