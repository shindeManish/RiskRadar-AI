"use client";
import { useEffect, useRef } from "react";

interface RiskOrbProps {
  riskScore?: number;
  analysisComplete?: boolean;
  className?: string;
}

export default function RiskOrb({ riskScore = 0, className = "" }: RiskOrbProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const frameRef  = useRef(0);
  const riskRef   = useRef(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d")!;
    let animId: number;

    const resize = () => {
      canvas.width  = canvas.offsetWidth  * devicePixelRatio;
      canvas.height = canvas.offsetHeight * devicePixelRatio;
    };
    resize();
    window.addEventListener("resize", resize);

    const riskColor = (r: number) => {
      if (r < 0.5) {
        const t = r * 2;
        return [Math.round(255 * t), Math.round(255 - 71 * t), Math.round(136 - 136 * t)] as const;
      }
      const t = (r - 0.5) * 2;
      return [255, Math.round(184 - 184 * t), 0] as const;
    };

    const draw = () => {
      riskRef.current += (riskScore / 100 - riskRef.current) * 0.04;
      frameRef.current++;
      const risk = riskRef.current;
      const f    = frameRef.current;
      const W = canvas.width, H = canvas.height;
      ctx.clearRect(0, 0, W, H);
      const cx = W / 2, cy = H / 2;
      const baseR = Math.min(W, H) * 0.3;
      const [r, g, b] = riskColor(risk);
      const ca = (a: number) => `rgba(${r},${g},${b},${a})`;

      // Glow
      for (let i = 3; i >= 1; i--) {
        const gr = ctx.createRadialGradient(cx, cy, baseR * 0.5, cx, cy, baseR * (1 + i * 0.25));
        gr.addColorStop(0, ca(0.07 / i));
        gr.addColorStop(1, ca(0));
        ctx.beginPath(); ctx.arc(cx, cy, baseR * (1 + i * 0.25), 0, Math.PI * 2);
        ctx.fillStyle = gr; ctx.fill();
      }

      // Spiky orb
      const spikes   = Math.round(6 + risk * 20);
      const spikeAmp = risk * baseR * 0.5;
      const pulse    = 1 + Math.sin(f * 0.05) * (0.02 + risk * 0.04);
      ctx.beginPath();
      for (let i = 0; i <= spikes * 2; i++) {
        const angle = (i / (spikes * 2)) * Math.PI * 2 - Math.PI / 2;
        const noise = i % 2 === 0 ? spikeAmp * (0.6 + 0.4 * Math.sin(i * 1.7 + f * 0.08)) : 0;
        const rad   = (baseR + noise) * pulse;
        const px = cx + Math.cos(angle) * rad;
        const py = cy + Math.sin(angle) * rad;
        i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
      }
      ctx.closePath();
      const fg = ctx.createRadialGradient(cx, cy, 0, cx, cy, baseR * 1.1);
      fg.addColorStop(0, ca(0.75)); fg.addColorStop(1, ca(0.15));
      ctx.fillStyle = fg; ctx.fill();
      ctx.strokeStyle = ca(0.8); ctx.lineWidth = 1.5 / devicePixelRatio; ctx.stroke();

      // Core
      const cg = ctx.createRadialGradient(cx, cy, 0, cx, cy, baseR * 0.55);
      cg.addColorStop(0, ca(0.9)); cg.addColorStop(1, ca(0.05));
      ctx.beginPath(); ctx.arc(cx, cy, baseR * 0.55, 0, Math.PI * 2);
      ctx.fillStyle = cg; ctx.fill();

      animId = requestAnimationFrame(draw);
    };
    draw();
    return () => { cancelAnimationFrame(animId); window.removeEventListener("resize", resize); };
  }, [riskScore]);

  const level  = riskScore < 25 ? "LOW" : riskScore < 50 ? "MEDIUM" : riskScore < 75 ? "HIGH" : "CRITICAL";
  const colors: Record<string,string> = { LOW:"#00FF88", MEDIUM:"#FFB800", HIGH:"#FF003C", CRITICAL:"#FF003C" };
  const color  = colors[level];

  return (
    <div className={`relative w-full flex flex-col items-center ${className}`}>
      <canvas ref={canvasRef} className="w-full" style={{ height: 260 }} />
      {riskScore > 0 && (
        <div className="flex flex-col items-center gap-1 mt-2">
          <span className="font-mono text-5xl font-bold" style={{ color }}>{riskScore}</span>
          <span className="font-mono text-[10px] tracking-widest px-3 py-1 rounded border"
            style={{ color, borderColor: color, background: `${color}18` }}>
            {level} RISK
          </span>
        </div>
      )}
    </div>
  );
}
