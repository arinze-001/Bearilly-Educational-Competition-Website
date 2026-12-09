
export default function BearMascot() {
  return (
    <svg
      viewBox="0 0 420 500"
      role="img"
      aria-label="BEARILLY graduation bear mascot"
      style={{
        display: "block",
        width: "100%",
        maxWidth: "420px",
        height: "auto",
        margin: "0 auto"
      }}
    >
      <defs>
        <linearGradient id="fur" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#B9783F" />
          <stop offset="100%" stopColor="#70401F" />
        </linearGradient>
        <linearGradient id="robe" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#173B68" />
          <stop offset="100%" stopColor="#071A35" />
        </linearGradient>
        <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FFE49A" />
          <stop offset="100%" stopColor="#C4932E" />
        </linearGradient>
      </defs>

      {/* Legs */}
      <ellipse cx="163" cy="445" rx="43" ry="28" fill="#70401F" />
      <ellipse cx="257" cy="445" rx="43" ry="28" fill="#70401F" />
      <ellipse cx="163" cy="444" rx="29" ry="15" fill="#B9783F" />
      <ellipse cx="257" cy="444" rx="29" ry="15" fill="#B9783F" />

      {/* Graduation gown */}
      <path
        d="M135 285 Q210 245 285 285 L320 435 Q210 465 100 435 Z"
        fill="url(#robe)"
        stroke="#C9A84C"
        strokeWidth="5"
      />
      <path
        d="M195 280 L210 420 L225 280"
        fill="none"
        stroke="#E6BE62"
        strokeWidth="6"
      />

      {/* Arms */}
      <ellipse cx="112" cy="350" rx="35" ry="68"
        transform="rotate(25 112 350)" fill="url(#fur)" />
      <ellipse cx="308" cy="350" rx="35" ry="68"
        transform="rotate(-25 308 350)" fill="url(#fur)" />

      {/* Ears */}
      <circle cx="135" cy="112" r="48" fill="#70401F" />
      <circle cx="285" cy="112" r="48" fill="#70401F" />
      <circle cx="135" cy="112" r="25" fill="#D99A76" />
      <circle cx="285" cy="112" r="25" fill="#D99A76" />

      {/* Head */}
      <ellipse cx="210" cy="180" rx="112" ry="108"
        fill="url(#fur)" stroke="#61391E" strokeWidth="4" />

      {/* Muzzle */}
      <ellipse cx="210" cy="211" rx="65" ry="48" fill="#E6B88E" />
      <ellipse cx="210" cy="194" rx="19" ry="14" fill="#302019" />
      <path d="M210 208 Q210 232 190 231 M210 208 Q210 232 230 231"
        fill="none" stroke="#59331F" strokeWidth="4" strokeLinecap="round" />

      {/* Eyes */}
      <ellipse cx="171" cy="166" rx="10" ry="14" fill="#24170F" />
      <ellipse cx="249" cy="166" rx="10" ry="14" fill="#24170F" />
      <circle cx="174" cy="161" r="3" fill="white" />
      <circle cx="252" cy="161" r="3" fill="white" />

      {/* Graduation cap */}
      <path d="M105 91 L210 38 L315 91 L210 126 Z"
        fill="#071A35" stroke="#C9A84C" strokeWidth="4" />
      <path d="M135 95 L135 120 Q210 158 285 120 L285 95"
        fill="#102F54" stroke="#C9A84C" strokeWidth="3" />
      <path d="M315 91 L324 143" stroke="#E4B94F" strokeWidth="5" />
      <circle cx="324" cy="147" r="8" fill="#E4B94F" />

      {/* Bow tie */}
      <path d="M190 276 L210 290 L190 305 Z" fill="url(#gold)" />
      <path d="M230 276 L210 290 L230 305 Z" fill="url(#gold)" />
      <circle cx="210" cy="290" r="7" fill="#FFF0BD" />

      {/* BEARILLY book */}
      <g transform="rotate(-5 210 365)">
        <rect x="145" y="316" width="130" height="105" rx="9"
          fill="#06172F" stroke="#E0B64F" strokeWidth="5" />
        <path d="M210 319 V417" stroke="#C9A84C" strokeWidth="3" />
        <text x="210" y="361" textAnchor="middle"
          fontSize="15" fontWeight="bold" fill="#F5D47B">
          BEARILLY
        </text>
        <path d="M210 374 L220 384 L210 394 L200 384 Z"
          fill="#C9A84C" />
        <text x="210" y="407" textAnchor="middle"
          fontSize="8" fill="#FFFFFF">
          LEARN · COMPETE · EXCEL
        </text>
      </g>
    </svg>
  );
}
