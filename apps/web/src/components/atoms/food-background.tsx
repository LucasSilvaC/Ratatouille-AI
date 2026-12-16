"use client";

import { useEffect, useRef } from "react";

import { foodArtwork } from "@/components/atoms/food-background/artwork";
import { cn } from "@/lib/utils";

import "./food-background/food-background.css";

export type FoodBackgroundVariant = keyof typeof foodArtwork;

interface IFoodBackgroundProps {
  variant?: FoodBackgroundVariant;
  className?: string;
  animated?: boolean;
  interactive?: boolean;
  veil?: boolean;
}

/** Decorative layer. Place inside a positioned, isolated parent with its own height. */
export function FoodBackground({
  variant = "yakisoba",
  className,
  animated = true,
  interactive = true,
  veil = true,
}: IFoodBackgroundProps) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const layer = ref.current;
    const surface = layer?.parentElement;
    if (!layer || !surface || !animated || !interactive) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const fine = window.matchMedia("(pointer: fine)");
    const ingredients = [...layer.querySelectorAll<SVGGElement>(".peca-ing")].map((el) => ({
      el,
      x: Number(el.dataset.x),
      y: Number(el.dataset.y),
      original: el.getAttribute("transform") ?? "",
    }));
    let frame = 0;
    const reset = () => {
      cancelAnimationFrame(frame);
      ingredients.forEach(({ el, original }) => el.setAttribute("transform", original));
    };
    const move = (event: PointerEvent) => {
      if (reduced.matches || !fine.matches) return;
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const bounds = surface.getBoundingClientRect();
        if (!bounds.width || !bounds.height) return;
        const scale = Math.max(1440 / bounds.width, 820 / bounds.height);
        const px = (event.clientX - bounds.left) * scale + (1440 - bounds.width * scale) / 2;
        const py = (event.clientY - bounds.top) * scale + (820 - bounds.height * scale) / 2;
        ingredients.forEach(({ el, x, y }) => {
          const dx = x - px;
          const dy = y - py;
          const distance = Math.hypot(dx, dy) || 1;
          const force = Math.max(0, 1 - distance / 360) * 44;
          el.setAttribute(
            "transform",
            `translate(${x + (dx / distance) * force} ${y + (dy / distance) * force})`,
          );
        });
      });
    };
    surface.addEventListener("pointermove", move);
    surface.addEventListener("pointerleave", reset);
    reduced.addEventListener("change", reset);
    fine.addEventListener("change", reset);
    return () => {
      reset();
      surface.removeEventListener("pointermove", move);
      surface.removeEventListener("pointerleave", reset);
      reduced.removeEventListener("change", reset);
      fine.removeEventListener("change", reset);
    };
  }, [variant, animated, interactive]);

  return (
    <div
      ref={ref}
      aria-hidden="true"
      data-food={variant}
      data-animated={animated}
      className={cn("food-background", veil && "food-background--veil", className)}
    >
      <svg
        viewBox="0 0 1440 820"
        preserveAspectRatio="xMidYMid slice"
        focusable="false"
        // Only committed, generated artwork is used here; no external or user HTML.
        dangerouslySetInnerHTML={{ __html: foodArtwork[variant] }}
      />
    </div>
  );
}
