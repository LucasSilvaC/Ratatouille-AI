import {
  mouseActivities,
  mouseArtwork,
  mouseHeadArtwork,
  type MouseActivity,
} from "@/components/atoms/mouse-loader/artwork";
import { cn } from "@/lib/utils";

import "./mouse-loader/mouse-loader.css";

interface IMouseLoaderProps {
  activity?: MouseActivity;
  compact?: boolean;
  stationary?: boolean;
  animated?: boolean;
  className?: string;
}

/** Decorative artwork: the consumer supplies the accessible loading message. */
export function MouseLoader({
  activity = "feira",
  compact = false,
  stationary = false,
  animated = true,
  className,
}: IMouseLoaderProps) {
  return (
    <span
      aria-hidden="true"
      data-animated={animated}
      className={cn("mouse-loader", compact && "mouse-loader--compact", className)}
      dangerouslySetInnerHTML={{
        __html: compact ? mouseHeadArtwork : mouseArtwork(mouseActivities[activity], stationary),
      }}
    />
  );
}
