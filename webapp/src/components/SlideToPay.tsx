import React, { useRef, useState } from 'react';
import { ChevronRight } from 'lucide-react';
import { haptic } from '../api';

interface SlideToPayProps {
  label: string;
  disabled?: boolean;
  onConfirm: () => void;
}

export const SlideToPay: React.FC<SlideToPayProps> = ({ label, disabled, onConfirm }) => {
  const trackRef = useRef<HTMLDivElement>(null);
  const [offsetX, setOffsetX] = useState(0);
  const [dragging, setDragging] = useState(false);
  const startXRef = useRef(0);
  const maxXRef = useRef(0);

  const handlePointerDown = (e: React.PointerEvent) => {
    if (disabled) return;
    const track = trackRef.current;
    if (!track) return;
    maxXRef.current = Math.max(1, track.clientWidth - 56);
    startXRef.current = e.clientX - offsetX;
    setDragging(true);
    (e.target as HTMLElement).setPointerCapture(e.pointerId);
    haptic('light');
  };

  const handlePointerMove = (e: React.PointerEvent) => {
    if (!dragging || disabled) return;
    const next = Math.min(maxXRef.current, Math.max(0, e.clientX - startXRef.current));
    setOffsetX(next);
  };

  const handlePointerUp = () => {
    if (!dragging) return;
    setDragging(false);
    if (offsetX >= maxXRef.current * 0.78) {
      haptic('heavy');
      setOffsetX(maxXRef.current);
      onConfirm();
      setTimeout(() => setOffsetX(0), 400);
    } else {
      setOffsetX(0);
    }
  };

  const pct = maxXRef.current > 0 ? Math.min(100, (offsetX / maxXRef.current) * 100) : 0;

  return (
    <div
      ref={trackRef}
      className="slider-track"
      style={{ opacity: disabled ? 0.45 : 1 }}
      onClick={() => {
        if (!disabled && offsetX === 0) {
          // Also allow double-intent tap fallback on desktop if needed
        }
      }}
    >
      <div className="slider-fill" style={{ width: `${Math.max(12, pct)}%` }} />
      <div
        className="slider-thumb"
        style={{
          transform: `translateX(${offsetX}px)`,
          transition: dragging ? 'none' : 'transform 0.22s ease',
        }}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
      >
        <ChevronRight size={24} strokeWidth={3} />
      </div>
      <span className="slider-label">{label}</span>
    </div>
  );
};
