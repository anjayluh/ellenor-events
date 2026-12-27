export function PlanningIllustration({ kind }: { kind: "event" | "people" | "details" }) {
  return (
    <svg className="planningIllustration" viewBox="0 0 240 130" fill="none" aria-hidden="true">
      <path d="M23 110H217" stroke="#b6a3bb" strokeWidth="2" strokeLinecap="round" />
      <g stroke="#695174" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        {kind === "event" ? <>
          <path d="M48 105V63a34 34 0 0 1 68 0v42" fill="#e4d7e9" />
          <path d="M58 105V63a24 24 0 0 1 48 0v42" fill="#fff8ec" />
          <path d="M70 105V71a12 12 0 0 1 24 0v34" fill="#d2b7d6" />
          <path d="M131 103V58l35-23 35 23v45M128 58h76M139 59l27-17 27 17M145 63v40m42-40v40" fill="#f2e5d0" />
          <path d="M157 103V77h18v26M166 35v-9m-7 4h14" />
          <path d="M35 100q-6-18-13-25m13 20q-1-18 7-27" stroke="#aa8758" />
        </> : kind === "people" ? <>
          <path d="M48 104q2-26 24-29 22 2 26 29" fill="#d9c3df" />
          <circle cx="73" cy="59" r="16" fill="#ae7054" />
          <path d="M57 57q0-19 17-19 17 1 16 18-14-2-21-10-5 9-12 11Z" fill="#49354e" />
          <path d="M140 104q3-27 25-29 22 2 27 29" fill="#f0dfc0" />
          <circle cx="166" cy="59" r="16" fill="#995b41" />
          <path d="M150 54q3-17 19-16 15 1 14 17-14-3-19-9-7 7-14 8Z" fill="#49354e" />
          <path d="M99 49h36v27h-22l-9 8v-8h-5Z" fill="#fff8ec" />
          <path d="M107 59h20m-20 8h13" stroke="#aa8758" />
        </> : <>
          <path d="M57 29h87v76H57z" fill="#e4d7e9" />
          <path d="M65 37h71v60H65z" fill="#fff8ec" />
          <path d="M75 51l4 4 7-9m-11 23 4 4 7-9m-11 23 4 4 7-9M94 52h31m-31 18h31m-31 18h22" />
          <path d="M156 103V71h38v32z" fill="#f0dfc0" />
          <path d="M162 71V57h26v14m-13-14V43m-8 8 8-8 8 8" />
          <path d="M149 103h52" />
        </>}
      </g>
    </svg>
  );
}
