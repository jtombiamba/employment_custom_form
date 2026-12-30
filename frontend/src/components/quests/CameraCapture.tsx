import { useCallback, useEffect, useRef, useState } from "react";
import { fitWithin, IMAGE_QUALITY, MAX_IMAGE_DIMENSION } from "../../utils/imageCapture";

interface CameraCaptureProps {
  disabled?: boolean;
  onCapture: (imageBlob: Blob) => void;
  onFallback: () => void;
}

const VIEWFINDER = { left: 0.1, top: 0.25, width: 0.8, height: 0.5 };

export function CameraCapture({ disabled, onCapture, onFallback }: CameraCaptureProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function start() {
      if (!navigator.mediaDevices?.getUserMedia) {
        setError("Caméra indisponible");
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "environment" },
        });
        if (cancelled) {
          stream.getTracks().forEach((track) => track.stop());
          return;
        }
        streamRef.current = stream;
        const video = videoRef.current;
        if (video) {
          video.srcObject = stream;
          await video.play();
        }
        setReady(true);
      } catch {
        setError("Impossible d'accéder à la caméra");
      }
    }

    start();

    return () => {
      cancelled = true;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (error) onFallback();
  }, [error, onFallback]);

  const capture = useCallback(() => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight) return;

    const sx = video.videoWidth * VIEWFINDER.left;
    const sy = video.videoHeight * VIEWFINDER.top;
    const sw = video.videoWidth * VIEWFINDER.width;
    const sh = video.videoHeight * VIEWFINDER.height;
    const { width, height } = fitWithin(sw, sh, MAX_IMAGE_DIMENSION);

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, sx, sy, sw, sh, 0, 0, width, height);
    canvas.toBlob(
      (blob) => {
        if (blob) onCapture(blob);
      },
      "image/jpeg",
      IMAGE_QUALITY,
    );
  }, [onCapture]);

  return (
    <div className="space-y-3">
      <div className="relative overflow-hidden rounded-2xl bg-black">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          data-testid="camera-video"
          className="w-full"
        />
        <div
          data-testid="camera-viewfinder"
          className="pointer-events-none absolute rounded-lg border-4 border-white"
          style={{
            left: `${VIEWFINDER.left * 100}%`,
            top: `${VIEWFINDER.top * 100}%`,
            width: `${VIEWFINDER.width * 100}%`,
            height: `${VIEWFINDER.height * 100}%`,
            boxShadow: "0 0 0 9999px rgba(0, 0, 0, 0.45)",
          }}
        />
      </div>
      <p className="text-center text-sm font-semibold text-gray-600">
        Cadre la feuille dans le rectangle puis prends la photo.
      </p>
      <div className="flex gap-2">
        <button
          onClick={capture}
          disabled={disabled || !ready}
          data-testid="camera-capture"
          className="flex-1 rounded-full bg-[#4CAF50] py-2 text-sm font-bold text-white shadow hover:bg-[#43a047] disabled:opacity-50"
        >
          📷 Prendre la photo
        </button>
        <button
          onClick={onFallback}
          disabled={disabled}
          className="flex-1 rounded-full bg-[#FFD166] py-2 text-sm font-bold text-gray-800 shadow hover:bg-amber-200 disabled:opacity-50"
        >
          ✏️ Écrire à la main
        </button>
      </div>
    </div>
  );
}
