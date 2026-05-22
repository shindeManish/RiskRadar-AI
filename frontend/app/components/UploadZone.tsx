"use client";
import { useRef, useState } from "react";

export default function UploadZone({ onFile }: { onFile: (f: File) => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [fileName, setFileName] = useState<string | null>(null);

  const handle = (f: File | null | undefined) => {
    if (!f || f.type !== "application/pdf") return;
    setFileName(f.name);
    onFile(f);
  };

  return (
    <div>
      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={e => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={e => { e.preventDefault(); setDragging(false); handle(e.dataTransfer.files?.[0]); }}
        style={{
          border: `1px dashed ${dragging ? "#00F0FF" : "rgba(0,240,255,0.25)"}`,
          borderRadius: 12, padding: "24px 16px", textAlign: "center" as const,
          background: dragging ? "rgba(0,240,255,0.05)" : "#111118",
          cursor: "pointer", transition: "all 0.2s"
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,application/pdf"
          style={{ display: "none" }}
          onChange={e => handle(e.target.files?.[0])}
        />
        <div style={{ fontSize: 28, marginBottom: 8, opacity: 0.5 }}>⬡</div>
        <div style={{ fontSize: 12, color: "#6B6B8A" }}>
          <span style={{ color: "#00F0FF", fontWeight: 500 }}>Click to browse</span>
          {" "}or drag & drop PDF
        </div>
      </div>
      {fileName && (
        <div style={{ marginTop: 8, display: "flex", alignItems: "center", gap: 6, padding: "4px 10px", background: "#111118", border: "1px solid rgba(0,240,255,0.2)", borderRadius: 6, fontFamily: "monospace", fontSize: 10, color: "#00F0FF" }}>
          ⬡ {fileName.length > 30 ? fileName.slice(0, 27) + "…" : fileName}
        </div>
      )}
    </div>
  );
}
