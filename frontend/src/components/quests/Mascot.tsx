export type MascotMood = "idle" | "thinking" | "cheer";

interface MascotProps {
  mood: MascotMood;
}

export function Mascot({ mood }: MascotProps) {
  const mouth = mood === "cheer" ? cheerMouth : mood === "thinking" ? thinkMouth : idleMouth;
  const eyes = mood === "thinking" ? thinkEyes : mood === "cheer" ? cheerEyes : idleEyes;

  return (
    <svg
      viewBox="0 0 200 200"
      className={`h-full w-full ${mood === "cheer" ? "animate-bounce" : ""}`}
      role="img"
      aria-label={mood === "cheer" ? "Mascotte qui applaudit" : "Mascotte"}
    >
      {/* Head */}
      <circle cx="100" cy="105" r="62" fill="#FFD166" stroke="#2b2b2b" strokeWidth="6" />
      {/* Ears */}
      <circle cx="44" cy="80" r="14" fill="#FFD166" stroke="#2b2b2b" strokeWidth="6" />
      <circle cx="156" cy="80" r="14" fill="#FFD166" stroke="#2b2b2b" strokeWidth="6" />
      {eyes}
      {/* Cheeks */}
      <circle cx="66" cy="122" r="9" fill="#FF8C7A" opacity="0.7" />
      <circle cx="134" cy="122" r="9" fill="#FF8C7A" opacity="0.7" />
      {mouth}
    </svg>
  );
}

const idleEyes = (
  <g>
    <circle cx="78" cy="98" r="7" fill="#2b2b2b" />
    <circle cx="122" cy="98" r="7" fill="#2b2b2b" />
  </g>
);

const thinkEyes = (
  <g>
    <circle cx="78" cy="98" r="6" fill="#2b2b2b" />
    <circle cx="122" cy="98" r="6" fill="#2b2b2b" />
    <circle cx="90" cy="112" r="3" fill="#2b2b2b" />
    <circle cx="110" cy="112" r="3" fill="#2b2b2b" />
  </g>
);

const cheerEyes = (
  <g>
    <path
      d="M68 98 q10 -12 20 0"
      fill="none"
      stroke="#2b2b2b"
      strokeWidth="5"
      strokeLinecap="round"
    />
    <path
      d="M112 98 q10 -12 20 0"
      fill="none"
      stroke="#2b2b2b"
      strokeWidth="5"
      strokeLinecap="round"
    />
  </g>
);

const idleMouth = (
  <path
    d="M86 132 q14 12 28 0"
    fill="none"
    stroke="#2b2b2b"
    strokeWidth="5"
    strokeLinecap="round"
  />
);

const thinkMouth = <circle cx="100" cy="136" r="4" fill="#2b2b2b" />;

const cheerMouth = (
  <path
    d="M80 130 q20 24 40 0 q-20 6 -40 0 z"
    fill="#2b2b2b"
    stroke="#2b2b2b"
    strokeWidth="4"
    strokeLinejoin="round"
  />
);
