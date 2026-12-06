// Degen Dig split into layers (same art as public/brand/dig.svg): the hole stays put while the mole is clipped at the
// hole's mouth, so when the parent gets data-up it rises out of the ground. Motion lives in globals.css (.dig-*).
const S = { stroke: "#111014", strokeLinejoin: "round", strokeLinecap: "round" } as const;

export function DigPop() {
  return (
    <svg viewBox="0 0 256 256" className="dig-pop" aria-hidden focusable="false">
      <defs>
        <clipPath id="dig-mouth">
          <rect x="0" y="-40" width="256" height="252" />
        </clipPath>
      </defs>
      <g className="dig-hole">
        <ellipse cx="128" cy="214" rx="104" ry="24" fill="#6B4B2E" strokeWidth="8" {...S} />
        <ellipse cx="128" cy="212" rx="82" ry="14" fill="#111014" />
        <circle className="dig-pebble" cx="38" cy="194" r="6" fill="#6B4B2E" strokeWidth="4" {...S} />
        <circle className="dig-pebble" cx="218" cy="188" r="7" fill="#6B4B2E" strokeWidth="4" {...S} />
        <circle cx="26" cy="214" r="4" fill="#6B4B2E" strokeWidth="4" {...S} />
        <circle cx="230" cy="210" r="5" fill="#6B4B2E" strokeWidth="4" {...S} />
      </g>
      <g clipPath="url(#dig-mouth)">
        <g className="dig-mole">
          <g className="dig-spark">
            <path d="M128 68 v-18 M104 76 l-12.6 -12.6 M152 76 l12.6 -12.6" fill="none" stroke="#111014" strokeWidth="16" strokeLinecap="round" />
            <path d="M128 68 v-18 M104 76 l-12.6 -12.6 M152 76 l12.6 -12.6" fill="none" stroke="#C8FF2E" strokeWidth="8" strokeLinecap="round" />
          </g>
          <path d="M66 214 C60 88 196 88 190 214 Z" fill="#2F5BFF" strokeWidth="8" {...S} />
          <ellipse cx="128" cy="194" rx="36" ry="22" fill="#6F8BFF" />
          <path d="M80 136 C84 84 172 84 176 136 Z" fill="#C8FF2E" strokeWidth="8" {...S} />
          <path d="M128 99 V134" stroke="#111014" strokeWidth="5" />
          <rect x="68" y="128" width="120" height="14" rx="7" fill="#C8FF2E" strokeWidth="8" {...S} />
          <circle cx="128" cy="110" r="12" fill="#FFF7E8" strokeWidth="8" {...S} />
          <circle cx="128" cy="110" r="6.72" fill="#C8FF2E" />
          <path d="M78 152 H178" strokeWidth="7" {...S} />
          <g fill="#111014" strokeWidth="5" {...S}>
            <path d="M84 152 H124 L120 172 Q104 184 89.36 172 Z" />
            <path d="M132 152 H172 L168 172 Q152 184 137.36 172 Z" />
          </g>
          <g stroke="#FFFFFF" strokeWidth="4" strokeLinecap="round">
            <path d="M96 159 l8 -4" />
            <path d="M144 159 l8 -4" />
          </g>
          <path d="M110 202 Q132 210 152 194" fill="none" strokeWidth="6" {...S} />
          <rect x="132" y="203" width="8" height="9" rx="2" fill="#C8FF2E" strokeWidth="3" {...S} />
          <ellipse cx="128" cy="186" rx="15" ry="10" fill="#FF4FA3" strokeWidth="8" {...S} />
        </g>
      </g>
      {/* Paws grip the rim, outside the clip, so they land on the dirt after the body is up. */}
      <g className="dig-paws">
        <path d="M72 198 v-7 M80 198 v-7 M88 198 v-7 M168 198 v-7 M176 198 v-7 M184 198 v-7" strokeWidth="4" {...S} />
        <ellipse cx="80" cy="206" rx="18" ry="11" fill="#FF4FA3" strokeWidth="8" {...S} />
        <ellipse cx="176" cy="206" rx="18" ry="11" fill="#FF4FA3" strokeWidth="8" {...S} />
      </g>
    </svg>
  );
}
