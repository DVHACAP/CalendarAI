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

/** Marca: o barieră de semnal peste o liniatură de orar. */
export const Mark = (p: IconProps) => (
  <svg width={p.size ?? 22} height={p.size ?? 22} viewBox="0 0 22 22" aria-hidden="true" focusable="false">
    <rect x="1" y="1" width="20" height="20" rx="5" fill="var(--ink)" />
    <path d="M5 8.5h12M5 12h12M5 15.5h12" stroke="#ffffff" strokeOpacity=".22" strokeWidth="1" />
    <rect x="4.5" y="10.25" width="13" height="3.5" rx="1.75" fill="var(--wait)" />
    <path d="M7.5 10.25 9.25 13.75M11 10.25l1.75 3.5M14.5 10.25l1.75 3.5" stroke="var(--ink)" strokeWidth="1.3" />
    <circle cx="6" cy="6" r="1.6" fill="var(--go-bright)" />
  </svg>
);
