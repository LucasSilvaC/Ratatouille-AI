"use client";

import { motion, useReducedMotion } from "motion/react";
import type { ReactNode } from "react";

export function AuthMotion({ children }: { children: ReactNode }) {
  const reduced = useReducedMotion();

  return (
    <motion.div
      initial={reduced ? false : { opacity: 0.75, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.32, ease: "easeOut" }}
      className="motion-reduce:transform-none!"
    >
      {children}
    </motion.div>
  );
}
