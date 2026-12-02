export type IconName =
  | "calendar"
  | "calendar-days"
  | "chevron-down"
  | "chevron-right"
  | "credit-card"
  | "eye"
  | "eye-off"
  | "file"
  | "grid"
  | "home"
  | "log-out"
  | "menu"
  | "pencil"
  | "package"
  | "plus"
  | "search"
  | "settings"
  | "sliders-horizontal"
  | "trash-2"
  | "users"
  | "x";

const paths: Record<IconName, string[]> = {
  calendar: ["M7 3v3M17 3v3M4 9h16M5 5h14a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z"],
  "calendar-days": ["M7 3v3M17 3v3M4 9h16M5 5h14a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z", "M8 13h.01M12 13h.01M16 13h.01M8 17h.01M12 17h.01M16 17h.01"],
  "chevron-down": ["m6 9 6 6 6-6"],
  "chevron-right": ["m9 18 6-6-6-6"],
  "credit-card": ["M3 6h18v12H3z", "M3 10h18", "M7 15h3"],
  eye: ["M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z", "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"],
  "eye-off": ["m3 3 18 18", "M10.6 10.6a2 2 0 0 0 2.8 2.8", "M9.9 5.1A10.7 10.7 0 0 1 12 5c6.5 0 10 7 10 7a18.3 18.3 0 0 1-3.1 3.8", "M6.6 6.6C3.8 8.4 2 12 2 12s3.5 7 10 7a10 10 0 0 0 3.5-.6"],
  file: ["M6 3h8l4 4v14H6z", "M14 3v5h5"],
  grid: ["M4 4h6v6H4z", "M14 4h6v6h-6z", "M4 14h6v6H4z", "M14 14h6v6h-6z"],
  home: ["m3 10 9-7 9 7", "M5 9v11h14V9", "M9 20v-6h6v6"],
  "log-out": ["M10 17l5-5-5-5", "M15 12H3", "M21 19V5a2 2 0 0 0-2-2h-5"],
  menu: ["M4 6h16M4 12h16M4 18h16"],
  pencil: ["m4 16.5-.7 3.2 3.2-.7L19 6.5 16.5 4 4 16.5Z", "m14.5 6 2.5 2.5"],
  package: ["m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z", "m4 7.5 8 4.5 8-4.5", "M12 12v9"],
  plus: ["M12 5v14M5 12h14"],
  search: ["m21 21-4.3-4.3", "M10.8 18a7.2 7.2 0 1 0 0-14.4 7.2 7.2 0 0 0 0 14.4Z"],
  settings: ["M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z", "M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M3 12h2M19 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4M12 3v2M12 19v2"],
  "sliders-horizontal": ["M4 6h16M4 12h16M4 18h16", "M8 4v4M16 10v4M10 16v4"],
  "trash-2": ["M3 6h18", "M8 6V4h8v2", "M19 6l-1 15H6L5 6", "M10 11v6M14 11v6"],
  users: ["M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2", "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z", "M22 21v-2a4 4 0 0 0-3-3.87", "M16 3.13a4 4 0 0 1 0 7.75"],
  x: ["m6 6 12 12M18 6 6 18"]
};

export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg aria-hidden="true" fill="none" height={size} viewBox="0 0 24 24" width={size}>
      {paths[name].map((path) => <path key={path} d={path} stroke="currentColor" strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" />)}
    </svg>
  );
}
