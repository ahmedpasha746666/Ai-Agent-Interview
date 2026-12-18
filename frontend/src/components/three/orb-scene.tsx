import { AdaptiveDpr, Float, MeshDistortMaterial, Sparkles } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState, type ComponentRef } from "react";
import { CanvasTexture, Color, type Group, type Mesh, type PointLight, type Sprite } from "three";

import { ORB_STATES, type OrbState } from "@/components/three/orb-states";
import { audioLevelStore } from "@/store/audio-level-store";

interface SceneProps {
  state: OrbState;
  reduced: boolean;
  /** Called once the first frame is on screen. */
  onDrawn: () => void;
}

/** Soft radial falloff for the light around the orb. */
function createGlowTexture() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const context = canvas.getContext("2d")!;
  const gradient = context.createRadialGradient(64, 64, 0, 64, 64, 64);
  gradient.addColorStop(0, "rgba(255,255,255,0.9)");
  gradient.addColorStop(0.45, "rgba(255,255,255,0.35)");
  gradient.addColorStop(1, "rgba(255,255,255,0)");
  context.fillStyle = gradient;
  context.fillRect(0, 0, 128, 128);
  return new CanvasTexture(canvas);
}

function Orb({ state, reduced, onDrawn }: SceneProps) {
  const frames = useRef(0);
  const core = useRef<Mesh>(null);
  const rings = useRef<Group>(null);
  const halo = useRef<Sprite>(null);
  const light = useRef<PointLight>(null);
  const material = useRef<ComponentRef<typeof MeshDistortMaterial>>(null);
  const level = useRef(0);
  const target = ORB_STATES[state];
  const colors = useMemo(() => ({ main: new Color(target.color), accent: new Color(target.accent) }), [target]);
  // Colors are animated per frame, so JSX only supplies the first one.
  const [initial] = useState(target);
  const glow = useMemo(createGlowTexture, []);
  useEffect(() => () => glow.dispose(), [glow]);

  useFrame((_, rawDelta) => {
    // This runs before each draw, so the second call means one frame is done.
    if (frames.current < 2 && ++frames.current === 2) onDrawn();
    const delta = Math.min(rawDelta, 0.05);
    const ease = 1 - Math.exp(-delta * 4);
    // The real analyser level from the microphone or question audio.
    level.current += ((reduced ? 0 : audioLevelStore.getState().level) - level.current) * 0.35;
    const energy = level.current;

    if (material.current) {
      material.current.color.lerp(colors.main, ease);
      material.current.emissive.lerp(colors.main, ease);
      material.current.distort += ((reduced ? 0.12 : target.distort + energy * 0.4) - material.current.distort) * ease;
    }
    core.current?.scale.setScalar(1 + energy * 0.22);
    if (halo.current) {
      halo.current.scale.setScalar(3.9 + energy * 1.2);
      halo.current.material.color.lerp(colors.main, ease);
      halo.current.material.opacity = 0.45 + energy * 0.35;
    }
    light.current?.color.lerp(colors.accent, ease);
    if (rings.current && !reduced) {
      rings.current.rotation.z += delta * (0.12 + target.speed * 0.08 + energy * 0.6);
      rings.current.rotation.x += delta * 0.07;
    }
  });

  return (
    <>
      <ambientLight intensity={0.55} />
      <directionalLight position={[3, 4, 5]} intensity={2.1} />
      <pointLight ref={light} position={[-3, -2, 3]} intensity={28} color={initial.accent} />
      <Float speed={reduced ? 0 : 1.4} rotationIntensity={reduced ? 0 : 0.35} floatIntensity={reduced ? 0 : 0.45}>
        <mesh ref={core}>
          <icosahedronGeometry args={[1, 24]} />
          <MeshDistortMaterial
            ref={material}
            color={initial.color}
            emissive={initial.color}
            emissiveIntensity={0.3}
            roughness={0.2}
            metalness={0.35}
            distort={0.2}
            speed={reduced ? 0 : 2}
          />
        </mesh>
        <sprite ref={halo} position={[0, 0, -1.2]} scale={3.9}>
          <spriteMaterial map={glow} color={initial.color} transparent opacity={0.45} depthWrite={false} />
        </sprite>
        <group ref={rings}>
          <mesh rotation={[1.2, 0.3, 0]}>
            <torusGeometry args={[1.62, 0.008, 8, 128]} />
            <meshBasicMaterial color={target.accent} transparent opacity={0.6} />
          </mesh>
          <mesh rotation={[0.5, 1.1, 0.4]}>
            <torusGeometry args={[1.8, 0.006, 8, 128]} />
            <meshBasicMaterial color={target.color} transparent opacity={0.45} />
          </mesh>
        </group>
      </Float>
      {!reduced && <Sparkles count={36} scale={4.4} size={1.8} speed={0.35} color={target.accent} opacity={0.6} />}
    </>
  );
}

export default function OrbScene(props: SceneProps) {
  const wrapper = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(true);

  // Stop rendering while scrolled out of view.
  useEffect(() => {
    const node = wrapper.current;
    if (!node) return;
    const observer = new IntersectionObserver(([entry]) => setVisible(Boolean(entry?.isIntersecting)));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  return (
    <div ref={wrapper} className="size-full">
      <Canvas
        dpr={[1, 1.75]}
        camera={{ position: [0, 0, 5], fov: 45 }}
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
        frameloop={visible ? "always" : "never"}
      >
        <Orb {...props} />
        <AdaptiveDpr />
      </Canvas>
    </div>
  );
}
