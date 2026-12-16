"use client";

import { useEffect, useRef, useState } from "react";

import { MouseLoader } from "@/components/atoms/mouse-loader";
import { mouseActivities, mouseActivityIds } from "@/components/atoms/mouse-loader/artwork";
import { cn } from "@/lib/utils";

import "./loading-indicator.css";

export type LoadingVariant = "parade" | "single" | "scene";
interface ILoadingIndicatorProps {
  message?: string;
  compact?: boolean;
  variant?: LoadingVariant;
  animated?: boolean;
  className?: string;
}
const paradeMessages = [
  "Montando sua semana…",
  "Separando os ingredientes…",
  "Conferindo as restrições…",
  "Arrumando a mesa…",
];

export function LoadingIndicator({
  message,
  compact = false,
  variant = "scene",
  animated = true,
  className,
}: ILoadingIndicatorProps) {
  const [index, setIndex] = useState(0);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const surface = ref.current;
    if (!surface) return;
    if (typeof window.matchMedia !== "function") {
      surface.dataset.running = "false";
      return;
    }
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    let visible = true;
    let timer: ReturnType<typeof setInterval> | undefined;
    const sync = () => {
      clearInterval(timer);
      timer = undefined;
      const running = animated && visible && !document.hidden && !reduced.matches;
      surface.dataset.running = String(running);
      if (running && !compact) {
        timer = setInterval(
          () => {
            setIndex(
              (current) =>
                (current + 1 + Math.floor(Math.random() * (mouseActivityIds.length - 1))) %
                mouseActivityIds.length,
            );
          },
          variant === "single" ? 6000 : variant === "parade" ? 3500 : 4000,
        );
      }
    };
    const observer =
      typeof IntersectionObserver === "undefined"
        ? undefined
        : new IntersectionObserver(([entry]) => {
            visible = entry?.isIntersecting ?? false;
            sync();
          });
    observer?.observe(surface);
    reduced.addEventListener("change", sync);
    document.addEventListener("visibilitychange", sync);
    sync();
    return () => {
      clearInterval(timer);
      observer?.disconnect();
      reduced.removeEventListener("change", sync);
      document.removeEventListener("visibilitychange", sync);
    };
  }, [animated, compact, variant]);

  const activity = mouseActivityIds[index] ?? "feira";
  const text =
    message ??
    (compact
      ? "Preparando sua cozinha…"
      : variant === "parade"
        ? paradeMessages[index % paradeMessages.length]
        : `${mouseActivities[activity].msg}…`);

  return (
    <div ref={ref} className={cn("mouse-loading", compact && "mouse-loading--compact", className)}>
      {compact ? (
        <MouseLoader compact animated={animated} />
      ) : (
        <div
          aria-hidden="true"
          className={cn(
            "mouse-loading__stage",
            variant === "scene" && "mouse-loading__stage--scene",
          )}
        >
          {variant === "scene" && (
            <div className="mouse-loading__plate">
              <MouseLoader key={activity} activity={activity} stationary />
            </div>
          )}
          {variant === "single" && (
            <div className="mouse-loading__crossing">
              <MouseLoader activity={activity} />
            </div>
          )}
          {variant === "parade" && (
            <div className="mouse-loading__track">
              {[0, 1].map((copy) => (
                <div key={copy} className="mouse-loading__group">
                  {mouseActivityIds.map((id) => (
                    <figure key={id}>
                      <MouseLoader activity={id} />
                      <figcaption>{mouseActivities[id].nome}</figcaption>
                    </figure>
                  ))}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
      <div role="status" aria-live="polite" aria-atomic="true" className="mouse-loading__message">
        {!compact && (
          <span className="mouse-loading__dots" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        )}
        <p>{text}</p>
      </div>
    </div>
  );
}
