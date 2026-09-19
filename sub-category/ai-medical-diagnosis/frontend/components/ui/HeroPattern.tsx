import { cn } from "@/lib/utils";

/**
 * Purely decorative backdrop for hero/header banners — a faint dot-grid
 * (fading toward the edges via an SVG mask) plus two soft blurred color
 * orbs. Built entirely from SVG + CSS (photos/illustrations live in
 * public/images and are layered on top separately) so it stays crisp at any size, costs no network request,
 * and matches the light/dark tokens in globals.css automatically.
 *
 * Usage: place as the first child of a `relative overflow-hidden`
 * container, then give the banner's real content `relative z-10` so it
 * paints above this layer. `aria-hidden` + `pointer-events-none` keep it
 * out of the accessibility tree and out of the way of real interactions.
 */

type Accent = "teal" | "blue" | "purple" | "sky";

const ORB_CLASSES: Record<Accent, { a: string; b: string }> = {
  teal: { a: "bg-teal-400/25 dark:bg-teal-500/15", b: "bg-sky-400/20 dark:bg-sky-500/10" },
  blue: { a: "bg-blue-400/25 dark:bg-blue-500/15", b: "bg-indigo-400/20 dark:bg-indigo-500/10" },
  purple: { a: "bg-purple-400/25 dark:bg-purple-500/15", b: "bg-indigo-400/20 dark:bg-indigo-500/10" },
  sky: { a: "bg-sky-400/25 dark:bg-sky-500/15", b: "bg-teal-400/20 dark:bg-teal-500/10" },
};

export function HeroPattern({
  accent = "teal",
  dense = false,
  className,
}: {
  /** Which brand hue family the orbs draw from — match the banner's own accent (teal/blue/purple/sky). */
  accent?: Accent;
  /** Larger, more saturated treatment for the landing-page hero; the smaller default suits in-app header banners. */
  dense?: boolean;
  className?: string;
}) {
  const orbs = ORB_CLASSES[accent];
  const gridId = `hero-grid-${accent}${dense ? "-dense" : ""}`;

  return (
    <div aria-hidden="true" className={cn("absolute inset-0 overflow-hidden pointer-events-none", className)}>
      <svg className="absolute inset-0 h-full w-full">
        <defs>
          <pattern id={gridId} width={dense ? 28 : 22} height={dense ? 28 : 22} patternUnits="userSpaceOnUse">
            <circle cx="1.4" cy="1.4" r="1.4" className="fill-slate-900/[0.05] dark:fill-white/[0.06]" />
          </pattern>
          <radialGradient id={`${gridId}-fade`} cx="50%" cy="30%" r="70%">
            <stop offset="0%" stopColor="white" />
            <stop offset="100%" stopColor="black" />
          </radialGradient>
          <mask id={`${gridId}-mask`}>
            <rect width="100%" height="100%" fill={`url(#${gridId}-fade)`} />
          </mask>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${gridId})`} mask={`url(#${gridId}-mask)`} />
      </svg>

      <div
        className={cn(
          "absolute rounded-full blur-3xl",
          dense ? "-top-32 -right-20 h-[26rem] w-[26rem]" : "-top-20 -right-14 h-56 w-56",
          orbs.a,
          "[animation:drift_18s_ease-in-out_infinite]"
        )}
      />
      <div
        className={cn(
          "absolute rounded-full blur-3xl",
          dense ? "-bottom-36 -left-24 h-[24rem] w-[24rem]" : "-bottom-24 -left-16 h-56 w-56",
          orbs.b,
          "[animation:drift_22s_ease-in-out_infinite_reverse]"
        )}
      />
    </div>
  );
}
