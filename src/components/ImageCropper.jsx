import { useRef, useState } from 'react';
import { Check, Crop, Maximize2, RotateCcw, X } from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import './ImageCropper.css';

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

export default function ImageCropper({
  imageUrl,
  fileName = 'leaf-photo.jpg',
  onApplyCrop,
  onCancel,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].scanner.cropper;

  const imgRef = useRef(null);
  const stageRef = useRef(null);
  const dragStateRef = useRef(null);

  // Normalized crop rectangle in 0..1 image space
  const [cropRect, setCropRect] = useState({
    x: 0.14,
    y: 0.14,
    size: 0.72,
  });
  const [isSaving, setIsSaving] = useState(false);

  const handleSizeChange = (nextSize) => {
    const clampedSize = clamp(Number(nextSize), 0.25, 1);
    setCropRect((prev) => {
      const centerX = prev.x + prev.size / 2;
      const centerY = prev.y + prev.size / 2;
      const x = clamp(centerX - clampedSize / 2, 0, 1 - clampedSize);
      const y = clamp(centerY - clampedSize / 2, 0, 1 - clampedSize);
      return { x, y, size: clampedSize };
    });
  };

  const handlePreset = (sizeFraction) => {
    const size = clamp(sizeFraction, 0.25, 1);
    const offset = (1 - size) / 2;
    setCropRect({ x: offset, y: offset, size });
  };

  const handlePointerDown = (event) => {
    const stageEl = stageRef.current;
    if (!stageEl) return;

    event.preventDefault();
    event.currentTarget.setPointerCapture?.(event.pointerId);

    const rect = stageEl.getBoundingClientRect();
    dragStateRef.current = {
      startClientX: event.clientX,
      startClientY: event.clientY,
      startX: cropRect.x,
      startY: cropRect.y,
      stageWidth: Math.max(1, rect.width),
      stageHeight: Math.max(1, rect.height),
    };
  };

  const handlePointerMove = (event) => {
    const drag = dragStateRef.current;
    if (!drag) return;

    const dx = (event.clientX - drag.startClientX) / drag.stageWidth;
    const dy = (event.clientY - drag.startClientY) / drag.stageHeight;

    setCropRect((prev) => ({
      ...prev,
      x: clamp(drag.startX + dx, 0, 1 - prev.size),
      y: clamp(drag.startY + dy, 0, 1 - prev.size),
    }));
  };

  const handlePointerUp = () => {
    dragStateRef.current = null;
  };

  const handleApply = () => {
    const imgEl = imgRef.current;
    if (!imgEl || !imgEl.naturalWidth || !imgEl.naturalHeight || isSaving) return;

    setIsSaving(true);
    try {
      const natW = imgEl.naturalWidth;
      const natH = imgEl.naturalHeight;
      const sx = Math.round(cropRect.x * natW);
      const sy = Math.round(cropRect.y * natH);
      const sw = Math.max(1, Math.round(cropRect.size * natW));
      const sh = Math.max(1, Math.round(cropRect.size * natH));

      const maxOut = 1280;
      const outScale = Math.min(1, maxOut / Math.max(sw, sh));
      const outW = Math.max(1, Math.round(sw * outScale));
      const outH = Math.max(1, Math.round(sh * outScale));

      const canvas = document.createElement('canvas');
      canvas.width = outW;
      canvas.height = outH;
      const ctx = canvas.getContext('2d');
      if (!ctx) {
        setIsSaving(false);
        return;
      }

      ctx.drawImage(imgEl, sx, sy, sw, sh, 0, 0, outW, outH);

      if (typeof canvas.toBlob === 'function') {
        canvas.toBlob(
          (blob) => {
            setIsSaving(false);
            if (!blob) return;
            const previewUrl = URL.createObjectURL(blob);
            onApplyCrop({
              previewUrl,
              blob,
              fileSize: blob.size,
            });
          },
          'image/jpeg',
          0.92
        );
      } else {
        const dataUrl = canvas.toDataURL('image/jpeg', 0.92);
        setIsSaving(false);
        onApplyCrop({
          previewUrl: dataUrl,
          blob: null,
          fileSize: null,
        });
      }
    } catch {
      setIsSaving(false);
    }
  };

  return (
    <div className="cropper-panel" role="region" aria-label={t.title}>
      <div className="cropper-header">
        <div>
          <span className="cropper-eyebrow">
            <Crop size={14} aria-hidden="true" />
            {t.title}
          </span>
          <p className="cropper-subtitle">{t.subtitle}</p>
        </div>
      </div>

      <div ref={stageRef} className="cropper-stage">
        <img
          ref={imgRef}
          src={imageUrl}
          alt={fileName}
          className="cropper-image"
          crossOrigin="anonymous"
          draggable={false}
        />

        <div className="cropper-shade" aria-hidden="true" />

        <div
          role="slider"
          tabIndex={0}
          aria-label={t.dragAria}
          aria-valuemin={25}
          aria-valuemax={100}
          aria-valuenow={Math.round(cropRect.size * 100)}
          className="cropper-box"
          style={{
            left: `${cropRect.x * 100}%`,
            top: `${cropRect.y * 100}%`,
            width: `${cropRect.size * 100}%`,
            height: `${cropRect.size * 100}%`,
          }}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          onKeyDown={(e) => {
            const step = 0.04;
            if (e.key === 'ArrowLeft') {
              e.preventDefault();
              setCropRect((p) => ({ ...p, x: clamp(p.x - step, 0, 1 - p.size) }));
            } else if (e.key === 'ArrowRight') {
              e.preventDefault();
              setCropRect((p) => ({ ...p, x: clamp(p.x + step, 0, 1 - p.size) }));
            } else if (e.key === 'ArrowUp') {
              e.preventDefault();
              setCropRect((p) => ({ ...p, y: clamp(p.y - step, 0, 1 - p.size) }));
            } else if (e.key === 'ArrowDown') {
              e.preventDefault();
              setCropRect((p) => ({ ...p, y: clamp(p.y + step, 0, 1 - p.size) }));
            }
          }}
        >
          <span className="crop-corner tl" aria-hidden="true" />
          <span className="crop-corner tr" aria-hidden="true" />
          <span className="crop-corner bl" aria-hidden="true" />
          <span className="crop-corner br" aria-hidden="true" />
        </div>
      </div>

      <div className="cropper-controls">
        <div className="cropper-slider-row">
          <label htmlFor="crop-size-range" className="cropper-slider-label">
            {t.sizeLabel}: <strong>{Math.round(cropRect.size * 100)}%</strong>
          </label>
          <input
            id="crop-size-range"
            type="range"
            min="0.25"
            max="1"
            step="0.02"
            value={cropRect.size}
            onChange={(e) => handleSizeChange(e.target.value)}
            className="cropper-range"
          />
        </div>

        <div className="cropper-presets">
          <button
            type="button"
            className="btn btn-secondary cropper-mini-btn"
            onClick={() => handlePreset(0.48)}
          >
            <Maximize2 size={14} aria-hidden="true" />
            {t.tightPreset}
          </button>
          <button
            type="button"
            className="btn btn-secondary cropper-mini-btn"
            onClick={() => handlePreset(0.92)}
          >
            <RotateCcw size={14} aria-hidden="true" />
            {t.resetFrame}
          </button>
        </div>

        <div className="cropper-action-row">
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleApply}
            disabled={isSaving}
          >
            <Check size={17} aria-hidden="true" />
            {t.applyCropBtn}
          </button>
          <button
            type="button"
            className="btn btn-ghost"
            onClick={onCancel}
            disabled={isSaving}
          >
            <X size={17} aria-hidden="true" />
            {t.cancelCropBtn}
          </button>
        </div>
      </div>
    </div>
  );
}
