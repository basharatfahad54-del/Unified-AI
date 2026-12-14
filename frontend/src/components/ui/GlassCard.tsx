import { motion, useReducedMotion } from 'framer-motion';
import clsx from 'clsx';
import type { ReactNode } from 'react';

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  delay?: number;
  hover?: boolean;
  glow?: boolean;
  padded?: boolean;
  id?: string;
}

export default function GlassCard({
  children,
  className,
  delay = 0,
  hover = false,
  glow = false,
  padded = true,
  id,
}: GlassCardProps) {
  const reduce = useReducedMotion();
  return (
    <motion.div
      id={id}
      initial={reduce ? false : { opacity: 0, y: 18 }}
      animate={reduce ? undefined : { opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay, ease: [0.22, 1, 0.36, 1] }}
      className={clsx(
        'glass',
        padded && 'p-5 sm:p-6',
        hover && 'glass-hover',
        glow && 'panel-gradient',
        className,
      )}
    >
      {children}
    </motion.div>
  );
}
