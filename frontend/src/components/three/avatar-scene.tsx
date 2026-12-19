import { Canvas, useFrame, useLoader, useThree } from "@react-three/fiber";
import { useEffect, useMemo } from "react";
import { Euler, MathUtils, Mesh, Object3D, Quaternion, Vector3 } from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { clone } from "three/examples/jsm/utils/SkeletonUtils.js";

import type { OrbState } from "@/components/three/orb-states";
import { audioLevelStore } from "@/store/audio-level-store";

interface Props {
  state: OrbState;
  reduced: boolean;
  onFailure: () => void;
}

function pose(original: Object3D) {
  // Share geometry and textures, but give each mounted portrait its own bones.
  const model = clone(original);
  const head = model.getObjectByName("Bip01_Head")!;
  const spine = model.getObjectByName("Bip01_Spine2")!;
  const face: Mesh[] = [];
  model.traverse((node) => {
    if (node instanceof Mesh && node.morphTargetDictionary) face.push(node);
  });
  if (!head || !spine || !face.length) throw new Error("Missing interviewer rig");

  // Relax the arms from the bind pose. The upper arm's local +X points at its elbow.
  for (const side of ["L", "R"]) {
    const arm = model.getObjectByName(`Bip01_${side}_UpperArm`)!;
    const direction = new Vector3(side === "L" ? 0.12 : -0.12, -1, 0.06).normalize();
    direction.applyQuaternion(arm.parent!.getWorldQuaternion(new Quaternion()).invert());
    const axis = new Vector3(1, 0, 0).applyQuaternion(arm.quaternion);
    arm.quaternion.premultiply(new Quaternion().setFromUnitVectors(axis, direction));
  }
  model.position.y -= head.getWorldPosition(new Vector3()).y + 0.036;
  const rest = head.quaternion.clone();
  const chest = spine.quaternion.clone();
  const angles = new Euler();
  const offset = new Quaternion();

  function expression(name: string, value: number) {
    for (const mesh of face) {
      const index = mesh.morphTargetDictionary![name];
      if (index !== undefined) mesh.morphTargetInfluences![index] = value;
    }
  }

  let time = 0;
  let nextBlink = 2.1;
  let nod = 0;
  let nextNod = 1;
  let speaking = 0;
  let thinking = 0;
  let mouth = 0;
  const samples = new Float32Array(1024);

  function update(state: OrbState, reduced: boolean, delta: number) {
    const dt = Math.min(delta, 0.1);
    time += dt;
    const audio = audioLevelStore.getState();
    const talking = state === "speaking";
    const listening = state === "recording" || state === "listening";
    const busy = state === "thinking" || state === "transcribing" || state === "processing";
    thinking = MathUtils.damp(thinking, busy ? 1 : 0, 5, dt);
    speaking = MathUtils.damp(speaking, talking ? 1 : 0, 8, dt);

    // A short waveform window follows syllables more closely than the smoothed meter.
    // Zero crossings approximate the difference between rounded and bright sounds.
    let open = 0;
    let bright = 0;
    if (talking && audio.source === "playback" && audio.analyser) {
      audio.analyser.getFloatTimeDomainData(samples);
      let energy = 0;
      let crossings = 0;
      for (let i = 0; i < samples.length; i++) {
        energy += samples[i] ** 2;
        if (i && samples[i] * samples[i - 1] < 0) crossings++;
      }
      open = MathUtils.clamp((Math.sqrt(energy / samples.length) - 0.006) * 9, 0, 1);
      bright = Math.min(1, crossings * audio.analyser.context.sampleRate / (samples.length * 2400));
    } else if (talking && audio.source === "none") {
      // Browser speech synthesis exposes no waveform.
      open = 0.34 + 0.23 * Math.sin(time * 24) + 0.1 * Math.sin(time * 37);
      bright = 0.5;
    }
    mouth = talking && !reduced ? MathUtils.damp(mouth, open, 24, dt) : 0;
    expression("AA_VI_10_aa", mouth * 0.5);
    expression("AA_VI_11_E", mouth * bright * 0.45);
    expression("AA_VI_13_O", mouth * (1 - bright) * 0.5);

    if (time > nextBlink + 0.18) nextBlink = time + 2.6 + Math.random() * 3;
    const blink = reduced ? 0 : Math.max(0, 1 - Math.abs(time - nextBlink) / 0.11);
    const smile = state === "completed" ? 0.68 : state === "error" ? 0 : 0.32 - 0.18 * speaking - 0.15 * thinking;
    expression("AK_09_EyeBlinkLeft", blink);
    expression("AK_10_EyeBlinkRight", blink);
    expression("AK_19_EyeSquintLeft", 0.16 * (1 - blink));
    expression("AK_20_EyeSquintRight", 0.16 * (1 - blink));
    expression("AK_44_MouthSmileLeft", smile);
    expression("AK_45_MouthSmileRight", smile);
    expression("AK_03_BrowInnerUp", thinking * 0.22 + speaking * 0.12);
    expression("AK_11_EyeLookDownLeft", thinking * 0.22);
    expression("AK_12_EyeLookDownRight", thinking * 0.22);

    if (time > nextNod && ((listening && audio.source === "microphone" && audio.level > 0.12) || state === "completed")) {
      nod = time;
      nextNod = time + 4 + Math.random() * 3;
    }
    const dip = nod && time - nod < 0.65 ? Math.sin((time - nod) * Math.PI / 0.65) ** 2 : 0;
    const breath = Math.sin(time * 1.8);
    const pitch = 0.105 * dip + 0.065 * thinking + 0.016 * breath + speaking * 0.026 * Math.sin(time * 5);
    const yaw = 0.028 * Math.sin(time * 1.13) + thinking * 0.08;
    const tilt = 0.023 * Math.sin(time * 0.76) - 0.045 * thinking;
    head.quaternion.copy(rest);
    spine.quaternion.copy(chest);
    if (!reduced) {
      // The Biped head axes are yaw, roll, pitch.
      head.quaternion.multiply(offset.setFromEuler(angles.set(yaw, tilt, pitch)));
      spine.quaternion.multiply(offset.setFromEuler(angles.set(0, 0, breath * 0.007)));
    }
  }

  return { model, update };
}

function Portrait({ state, reduced, onFailure, scene }: Props & { scene: Object3D }) {
  const rig = useMemo(() => pose(scene), [scene]);
  const { gl, invalidate } = useThree();

  useEffect(() => {
    const canvas = gl.domElement;
    canvas.addEventListener("webglcontextlost", onFailure);
    let visible = true;
    const observer = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; });
    observer.observe(canvas);
    // Limit work during speech recognition, stop entirely for reduced motion.
    const fps = state === "speaking" ? 30 : 16;
    const timer = reduced ? undefined : window.setInterval(() => {
      if (visible && !document.hidden) invalidate();
    }, 1000 / fps);
    invalidate();
    return () => {
      window.clearInterval(timer);
      observer.disconnect();
      canvas.removeEventListener("webglcontextlost", onFailure);
    };
  }, [gl, invalidate, state, reduced, onFailure]);

  useFrame((_, delta) => rig.update(state, reduced, delta));
  return <primitive object={rig.model} dispose={null} />;
}

export default function AvatarScene(props: Props) {
  // Suspend outside Canvas to keep the orb visible while the GLB loads.
  const gltf = useLoader(GLTFLoader, "/interviewer/Business_Male_01.mid.glb",
    (loader) => loader.setMeshoptDecoder(MeshoptDecoder));
  return (
    <Canvas
      frameloop="demand"
      dpr={[1, 1.5]}
      camera={{ position: [0, 0, 1.15], fov: 25, near: 0.1, far: 4 }}
      gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}
    >
      <hemisphereLight args={["#fffafa", "#c7d5fb", 1.55]} />
      <directionalLight color="#fff1e3" position={[-2, 3, 4]} intensity={2.1} />
      <directionalLight color="#c0daff" position={[3, 2, -2]} intensity={2.6} />
      <Portrait {...props} scene={gltf.scene} />
    </Canvas>
  );
}
