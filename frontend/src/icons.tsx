import type { SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement> & { size?: number };

function Icon({ size = 16, children, ...rest }: IconProps & { children: React.ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...rest}
    >
      {children}
    </svg>
  );
}

export const ChevronLeft = (p: IconProps) => (
  <Icon {...p}><path d="M10 3.5 5.5 8l4.5 4.5" /></Icon>
);

export const ChevronRight = (p: IconProps) => (
  <Icon {...p}><path d="M6 3.5 10.5 8 6 12.5" /></Icon>
);

export const Repeat = (p: IconProps) => (
  <Icon {...p}>
    <path d="M3 7V6a2 2 0 0 1 2-2h7.5" />
    <path d="m10.5 2 2 2-2 2" />
    <path d="M13 9v1a2 2 0 0 1-2 2H3.5" />
    <path d="m5.5 14-2-2 2-2" />
  </Icon>
);

export const Undo = (p: IconProps) => (
  <Icon {...p}>
    <path d="M5.5 3 2.5 6l3 3" />
    <path d="M2.5 6h7a4 4 0 0 1 0 8H7" />
  </Icon>
);

export const Send = (p: IconProps) => (
  <Icon {...p}>
    <path d="M8 13V3" />
    <path d="M3.5 7.5 8 3l4.5 4.5" />
  </Icon>
);

export const Check = (p: IconProps) => (
  <Icon {...p}><path d="m3 8.5 3.2 3L13 4.5" /></Icon>
);

export const Cross = (p: IconProps) => (
  <Icon {...p}><path d="m4 4 8 8M12 4l-8 8" /></Icon>
);

export const ArrowRight = (p: IconProps) => (
  <Icon {...p}><path d="M3 8h10M9 4l4 4-4 4" /></Icon>
);

export const Reset = (p: IconProps) => (
  <Icon {...p}>
    <path d="M2.75 8a5.25 5.25 0 1 0 1.6-3.78" />
    <path d="M2.5 2.5v3h3" />
  </Icon>
);

/** Marca: un apus retro peste o planetă, cu o orbită ca bariera porții. */
export const Mark = (p: IconProps) => (
  <svg width={p.size ?? 24} height={p.size ?? 24} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <defs>
      <clipPath id="mark-planet"><circle cx="12" cy="12" r="8.5" /></clipPath>
    </defs>
    <circle cx="12" cy="12" r="8.5" fill="var(--ink)" />
    <g clipPath="url(#mark-planet)">
      <rect x="2" y="12.2" width="20" height="2.1" fill="var(--retro-1)" />
      <rect x="2" y="15.1" width="20" height="2.1" fill="var(--retro-2)" />
      <rect x="2" y="18" width="20" height="2.1" fill="var(--retro-3)" />
    </g>
    <ellipse cx="12" cy="12" rx="11" ry="3.6" fill="none" stroke="var(--ink)" strokeWidth="1.4" transform="rotate(-18 12 12)" />
    <circle cx="17.6" cy="6.2" r="1.7" fill="var(--go-bright)" stroke="var(--paper)" strokeWidth="1" />
  </svg>
);
