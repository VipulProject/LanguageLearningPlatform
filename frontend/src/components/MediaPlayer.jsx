import { forwardRef, useImperativeHandle, useRef } from "react";
import { mediaSrc } from "../api/client";

export const MediaPlayer = forwardRef(function MediaPlayer({ media, onTime }, ref) {
  const nodeRef = useRef(null);
  const endRef = useRef(null);
  const url = media?.mediaUrl ? mediaSrc(media.mediaUrl) : "";

  useImperativeHandle(ref, () => ({
    async playRange(start, end) {
      const node = nodeRef.current;
      if (!node) return;
      endRef.current = end == null ? null : Number(end);
      if (node.readyState < 1) {
        await new Promise((resolve, reject) => {
          const ok = () => {
            cleanup();
            resolve();
          };
          const bad = () => {
            cleanup();
            reject(new Error("The lesson media could not load."));
          };
          const cleanup = () => {
            node.removeEventListener("loadedmetadata", ok);
            node.removeEventListener("error", bad);
          };
          node.addEventListener("loadedmetadata", ok);
          node.addEventListener("error", bad);
        });
      }
      const seek = () => {
        node.currentTime = Number(start) || 0;
      };
      if (Math.abs((node.currentTime || 0) - (Number(start) || 0)) > 0.05) {
        await new Promise((resolve) => {
          const done = () => {
            node.removeEventListener("seeked", done);
            resolve();
          };
          node.addEventListener("seeked", done);
          seek();
        });
      }
      await node.play();
      const tick = () => {
        const current = nodeRef.current;
        if (!current || endRef.current == null) return;
        if (current.currentTime >= endRef.current) {
          current.pause();
          endRef.current = null;
          return;
        }
        if (!current.paused) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    },
  }));

  if (!url) return <p className="status">This lesson has no media yet.</p>;
  const Tag = media.mediaType === "video" ? "video" : "audio";
  return (
    <Tag
      ref={nodeRef}
      className={media.mediaType === "video" ? "player player-video" : "player"}
      src={url}
      controls
      preload="metadata"
      playsInline
      onTimeUpdate={(event) => {
        const time = event.currentTarget.currentTime;
        if (endRef.current != null && time >= endRef.current - 0.05) {
          event.currentTarget.pause();
          endRef.current = null;
        }
        onTime?.(time);
      }}
    />
  );
});
