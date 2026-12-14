import { useCallback, useEffect, useRef, useState } from "react";

interface HandwritingPadProps {
  disabled?: boolean;
  onRecognize: (imageBlob: Blob) => void;
  letterBoxText?: string;
}

export function HandwritingPad({ disabled, onRecognize, letterBoxText }: HandwritingPadProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawingRef = useRef(false);
  const undoStackRef = useRef<string[]>([]);
  const [hasInk, setHasInk] = useState(false);

  const resizeCanvas = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      ctx.scale(dpr, dpr);
      ctx.lineWidth = 10;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = "#2b2b2b";
    }
  }, []);

  useEffect(() => {
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);
    return () => window.removeEventListener("resize", resizeCanvas);
  }, [resizeCanvas]);

  const getPos = (e: React.PointerEvent) => {
    const rect = canvasRef.current!.getBoundingClientRect();
    return { x: e.clientX - rect.left, y: e.clientY - rect.top };
  };

  const handlePointerDown = (e: React.PointerEvent) => {
    if (disabled) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    // Snapshot for undo
    undoStackRef.current.push(canvas.toDataURL());
    drawingRef.current = true;
    canvas.setPointerCapture(e.pointerId);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const { x, y } = getPos(e);
    ctx.beginPath();
    ctx.moveTo(x, y);
    setHasInk(true);
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    if (!drawingRef.current) return;
    const ctx = canvasRef.current?.getContext("2d");
    if (!ctx) return;
    const { x, y } = getPos(e);
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const handlePointerUp = () => {
    if (!drawingRef.current) return;
    drawingRef.current = false;
  };

  const send = () => {
    const canvas = canvasRef.current;
    if (!canvas || !hasInk || disabled) return;
    canvas.toBlob((blob) => {
      if (blob) onRecognize(blob);
    }, "image/png");
  };

  const clear = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    undoStackRef.current = [];
    setHasInk(false);
  };

  const undo = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const snapshot = undoStackRef.current.pop();
    if (snapshot) {
      const img = new Image();
      img.onload = () => {
        const ctx = canvas.getContext("2d");
        if (!ctx) return;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0);
      };
      img.src = snapshot;
    }
    if (undoStackRef.current.length === 0) setHasInk(false);
  };

  const words = letterBoxText?.split(" ").filter(Boolean) ?? [];

  return (
    <div className="space-y-3">
      {words.length > 0 && (
        <div
          data-testid="letter-boxes"
          className="flex flex-wrap items-end justify-center gap-x-3 gap-y-1"
          aria-label="Cases d'écriture"
        >
          {words.map((word, wordIndex) => (
            <div key={`${word}-${wordIndex}`} className="flex items-end gap-1">
              {Array.from(word).map((char, charIndex) => (
                <span
                  key={`${char}-${charIndex}`}
                  data-testid="letter-box"
                  className="inline-block h-10 w-8 rounded-md border-2 border-[#8ECAE6] bg-white shadow-sm"
                />
              ))}
            </div>
          ))}
        </div>
      )}
      <canvas
        ref={canvasRef}
        data-testid="handwriting-pad"
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        className="h-48 w-full rounded-2xl border-4 border-dashed border-[#8ECAE6] bg-white"
        style={{ touchAction: "none" }}
      />
      <div className="flex gap-2">
        <button
          onClick={clear}
          disabled={disabled || !hasInk}
          className="flex-1 rounded-full bg-[#FFD166] py-2 text-sm font-bold text-gray-800 shadow hover:bg-amber-200 disabled:opacity-50"
        >
          Effacer
        </button>
        <button
          onClick={undo}
          disabled={disabled || !hasInk}
          className="flex-1 rounded-full bg-[#8ECAE6] py-2 text-sm font-bold text-gray-900 shadow hover:bg-[#7bb8d4] disabled:opacity-50"
        >
          Annuler
        </button>
        <button
          onClick={send}
          disabled={disabled || !hasInk}
          className="flex-1 rounded-full bg-[#4CAF50] py-2 text-sm font-bold text-white shadow hover:bg-[#43a047] disabled:opacity-50"
        >
          Envoyer
        </button>
      </div>
    </div>
  );
}
