"use client";

import type { CSSProperties } from "react";
import { useEffect, useRef } from "react";

import { FoodBackground } from "@/components/atoms/food-background";

import "./juice-glass.css";

/** x/y in % of the viewport; dx/dy are how far (vh/vw) a cube drifts across the whole page. */
const ICE = [
  { x: 72, y: 6, size: 120, rot: 12, dx: -18, dy: 70, spin: 160 },
  { x: 86, y: 22, size: 90, rot: -20, dx: -40, dy: 40, spin: -220 },
  { x: 58, y: 18, size: 70, rot: 35, dx: 22, dy: 95, spin: 300 },
  { x: 8, y: 48, size: 100, rot: -8, dx: 30, dy: -30, spin: 140 },
  { x: 90, y: 70, size: 80, rot: 25, dx: -60, dy: -45, spin: -180 },
  { x: 30, y: 85, size: 110, rot: -30, dx: 45, dy: -70, spin: 240 },
  { x: 48, y: 60, size: 60, rot: 5, dx: -25, dy: 30, spin: -320 },
];

const BUBBLES = Array.from({ length: 14 }, (_, i) => ({
  x: (i * 37) % 100,
  size: 6 + ((i * 7) % 12),
  delay: (i * 0.9) % 8,
  duration: 7 + ((i * 3) % 6),
}));

/** Full-screen glass of juice: scrolling dives deeper, moving ice and narrowing the glass. */
export function JuiceGlass() {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const layer = ref.current;
    if (!layer) return;
    let frame = 0;
    const update = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const scrollable = document.documentElement.scrollHeight - window.innerHeight;
        const progress = scrollable > 0 ? window.scrollY / scrollable : 0;
        layer.style.setProperty("--depth", String(Math.min(1, Math.max(0, progress))));
      });
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, []);

  return (
    <div ref={ref} aria-hidden="true" className="juice-glass">
      <div className="juice-glass__liquid">
        <svg className="juice-glass__wave" viewBox="0 0 1440 60" preserveAspectRatio="none">
          <path d="M0 30 C240 0 480 60 720 30 C960 0 1200 60 1440 30 L1440 60 L0 60 Z" />
          <path d="M1440 30 C1680 0 1920 60 2160 30 C2400 0 2640 60 2880 30 L2880 60 L1440 60 Z" />
        </svg>
        <div className="juice-glass__body">
          <FoodBackground variant="suco" interactive={false} veil={false} />
        </div>
      </div>
      {BUBBLES.map((b, i) => (
        <span
          key={`b${i}`}
          className="juice-glass__bubble"
          style={
            {
              left: `${b.x}%`,
              width: b.size,
              height: b.size,
              animationDelay: `${b.delay}s`,
              animationDuration: `${b.duration}s`,
            } as CSSProperties
          }
        />
      ))}
      {ICE.map((c, i) => (
        <span
          key={`i${i}`}
          className="juice-glass__ice"
          style={
            {
              left: `${c.x}%`,
              top: `${c.y}%`,
              width: c.size,
              height: c.size,
              "--rot": `${c.rot}deg`,
              "--dx": `${c.dx}vw`,
              "--dy": `${c.dy}vh`,
              "--spin": `${c.spin}deg`,
            } as CSSProperties
          }
        />
      ))}
      <span className="juice-glass__wall juice-glass__wall--left" />
      <span className="juice-glass__wall juice-glass__wall--right" />
    </div>
  );
}
