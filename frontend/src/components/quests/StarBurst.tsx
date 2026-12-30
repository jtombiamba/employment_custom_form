interface StarBurstProps {
  count?: number;
}

const COLORS = ["#FFD166", "#FF8C7A", "#8ECAE6", "#8bc34a", "#ba68c8"];

export function StarBurst({ count = 8 }: StarBurstProps) {
  const stars = Array.from({ length: count }, (_, i) => {
    const angle = (i / count) * 360;
    const distance = 70 + (i % 3) * 20;
    const x = Math.cos((angle * Math.PI) / 180) * distance;
    const y = Math.sin((angle * Math.PI) / 180) * distance;
    return {
      id: i,
      dx: `${x}px`,
      dy: `${y}px`,
      color: COLORS[i % COLORS.length],
      delay: `${(i % 3) * 0.08}s`,
    };
  });

  return (
    <div
      data-testid="star-burst"
      className="pointer-events-none absolute inset-0 flex items-center justify-center"
    >
      {stars.map((star) => (
        <span
          key={star.id}
          className="starburst-star"
          style={
            {
              backgroundColor: star.color,
              "--dx": star.dx,
              "--dy": star.dy,
              animationDelay: star.delay,
            } as React.CSSProperties
          }
        />
      ))}
    </div>
  );
}
