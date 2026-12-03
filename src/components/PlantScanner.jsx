import { useCallback, useEffect, useId, useImperativeHandle, useRef, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  CheckCircle2,
  Crop,
  FlaskConical,
  ImagePlus,
  Loader2,
  RefreshCw,
  RotateCcw,
  ScanLine,
  ServerOff,
  Sun,
  SwitchCamera,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-react';
import { SAMPLE_LEAVES } from '../data/demoResults';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import {
  getFriendlyCameraError,
  getNextFacingMode,
  isCameraApiSupported,
} from '../utils/cameraSupport';
import { formatFileSize } from '../utils/fileValidation';
import ImageCropper from './ImageCropper';
import './PlantScanner.css';

export default function PlantScanner({
  selectedImage,
  previewQuality,
  isAnalyzing,
  loadingStep,
  errorMessage,
  errorCode,
  serviceHealth,
  canUseDemoFallback,
  onSelectFile,
  onSelectCapture,
  onSelectSample,
  onApplyCrop,
  onResetToOriginal,
  onClearImage,
  onAnalyze,
  onRunDemoFallback,
  scannerRef,
  scannerActionsRef,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].scanner;

  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const [isDragging, setIsDragging] = useState(false);
  const [cameraState, setCameraState] = useState('idle');
  const [facingMode, setFacingMode] = useState('environment');
  const [cameraError, setCameraError] = useState('');
  const [streamReadyTick, setStreamReadyTick] = useState(0);
  const [isCropping, setIsCropping] = useState(false);

  const headingId = useId();
  const helperTextId = useId();

  const stopCameraStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  useEffect(() => {
    if (!selectedImage) {
      setIsCropping(false);
    }
  }, [selectedImage]);

  useEffect(() => {
    return () => {
      stopCameraStream();
    };
  }, [stopCameraStream]);

  useEffect(() => {
    const videoEl = videoRef.current;
    const stream = streamRef.current;
    if (!videoEl || !stream) return;

    videoEl.srcObject = stream;
    const playPromise = videoEl.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch(() => {});
    }
  }, [cameraState, streamReadyTick]);

  const startCamera = async (requestedFacingMode = facingMode) => {
    if (isAnalyzing) return;

    setCameraError('');

    if (!isCameraApiSupported()) {
      setCameraState('idle');
      setCameraError(t.cameraUnsupported);
      return;
    }

    if (selectedImage) {
      onClearImage();
    }

    stopCameraStream();
    setCameraState('starting');

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: requestedFacingMode },
          width: { ideal: 1280 },
          height: { ideal: 960 },
        },
        audio: false,
      });

      streamRef.current = stream;
      setFacingMode(requestedFacingMode);
      setCameraState('active');
      setStreamReadyTick((n) => n + 1);
    } catch (err) {
      stopCameraStream();
      setCameraState('idle');
      setCameraError(getFriendlyCameraError(err, language));
    }
  };

  const handleCloseCamera = () => {
    stopCameraStream();
    setCameraState('idle');
  };

  const handleSwitchCamera = () => {
    const nextMode = getNextFacingMode(facingMode);
    startCamera(nextMode);
  };

  const handleCapturePhoto = () => {
    const videoEl = videoRef.current;
    if (!videoEl || videoEl.videoWidth === 0 || videoEl.videoHeight === 0) {
      setCameraError(t.cameraWarmupError);
      return;
    }

    const canvas = document.createElement('canvas');
    canvas.width = videoEl.videoWidth;
    canvas.height = videoEl.videoHeight;
    const ctx = canvas.getContext('2d');
    if (!ctx) {
      setCameraError(t.cameraCaptureError);
      handleCloseCamera();
      return;
    }

    ctx.drawImage(videoEl, 0, 0, canvas.width, canvas.height);

    const finalizeCapture = (previewUrl, blob, fileSize = null) => {
      stopCameraStream();
      setCameraState('idle');
      setCameraError('');
      onSelectCapture({
        previewUrl,
        blob,
        fileName: `leaf-scan-${new Date().toISOString().slice(11, 19).replace(/:/g, '')}.jpg`,
        fileSize,
      });
    };

    if (typeof canvas.toBlob === 'function') {
      canvas.toBlob(
        (blob) => {
          if (blob) {
            const url = URL.createObjectURL(blob);
            finalizeCapture(url, blob, blob.size);
          } else {
            const dataUrl = canvas.toDataURL('image/jpeg', 0.92);
            fetch(dataUrl)
              .then((res) => res.blob())
              .then((fallbackBlob) => finalizeCapture(dataUrl, fallbackBlob, fallbackBlob.size))
              .catch(() => finalizeCapture(dataUrl, null, null));
          }
        },
        'image/jpeg',
        0.92
      );
    } else {
      const dataUrl = canvas.toDataURL('image/jpeg', 0.92);
      finalizeCapture(dataUrl, null, null);
    }
  };

  const triggerFilePicker = () => {
    if (isAnalyzing) return;
    if (cameraState !== 'idle') {
      handleCloseCamera();
    }
    setIsCropping(false);
    setCameraError('');
    fileInputRef.current?.click();
  };

  useImperativeHandle(scannerActionsRef, () => ({
    openFilePicker: () => {
      triggerFilePicker();
    },
    openCropper: () => {
      if (selectedImage && !isAnalyzing) {
        if (cameraState !== 'idle') handleCloseCamera();
        setIsCropping(true);
      }
    },
    openCamera: () => {
      if (!isAnalyzing) {
        setIsCropping(false);
        startCamera(facingMode);
      }
    },
  }));

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];
    if (file) {
      setCameraError('');
      onSelectFile(file);
    }
    event.target.value = '';
  };

  const handleDragEnter = (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (!isAnalyzing) setIsDragging(true);
  };

  const handleDragOver = (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (!isAnalyzing && !isDragging) setIsDragging(true);
  };

  const handleDragLeave = (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (!event.currentTarget.contains(event.relatedTarget)) {
      setIsDragging(false);
    }
  };

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDragging(false);
    if (isAnalyzing) return;

    const file = event.dataTransfer?.files?.[0];
    setCameraError('');
    onSelectFile(file ?? null);
  };

  const handleDropzoneKeyDown = (event) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      triggerFilePicker();
    }
  };

  const handleRetake = () => {
    startCamera(facingMode);
  };

  const handleSampleClick = (sample) => {
    if (cameraState !== 'idle') {
      handleCloseCamera();
    }
    setIsCropping(false);
    setCameraError('');
    onSelectSample(sample);
  };

  const isCameraVisible = cameraState === 'starting' || cameraState === 'active';
  const sourceBadgeLabel =
    selectedImage?.source === 'camera'
      ? t.badgeCamera
      : selectedImage?.sampleId
        ? t.badgeSample
        : t.badgeUpload;

  const renderServiceStatusBanner = () => {
    if (!serviceHealth?.checked) return null;

    const kaggleStats = serviceHealth.kaggle?.stats;
    const kaggleReadyText =
      serviceHealth.kaggle?.loaded && kaggleStats ? t.kaggleGrounded(kaggleStats) : null;

    if (serviceHealth.reachable && serviceHealth.configured) {
      const isLocalModel = serviceHealth.provider === 'local-kaggle-ml';
      return (
        <div className="service-status-stack">
          <div className="service-status-banner is-ready" role="status">
            <CheckCircle2 size={18} aria-hidden="true" />
            <p>
              <strong>{isLocalModel ? t.readyLocalPrefix : t.readyCloudPrefix}</strong>{' '}
              {t.connectedTo}{' '}
              <span className="provider-tag">
                {serviceHealth.provider} · {serviceHealth.model}
              </span>{' '}
              {t.viaServerApi}
            </p>
          </div>
          {kaggleReadyText && (
            <div className="service-status-banner is-kaggle" role="status">
              <CheckCircle2 size={16} aria-hidden="true" />
              <p>{kaggleReadyText}</p>
            </div>
          )}
        </div>
      );
    }

    return (
      <div className="service-status-stack">
        {kaggleReadyText && (
          <div className="service-status-banner is-kaggle" role="status">
            <CheckCircle2 size={16} aria-hidden="true" />
            <p>{kaggleReadyText}</p>
          </div>
        )}
        <div className="service-status-banner is-unconfigured" role="status">
          <ServerOff size={18} aria-hidden="true" />
          <p>
            {!serviceHealth.reachable ? (
              <>
                <strong>{t.serverUnreachableTitle}</strong> {t.serverUnreachableBody}
              </>
            ) : (
              <>
                <strong>{t.visionKeyNeededTitle}</strong> {t.visionKeyNeededBody}
              </>
            )}
          </p>
        </div>
      </div>
    );
  };

  return (
    <section
      id="scanner"
      ref={scannerRef}
      tabIndex={-1}
      className="section scanner-section"
      aria-labelledby={headingId}
    >
      <div className="container">
        <div className="scanner-header">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>
          <h2 id={headingId} className="section-title">
            {t.title}
          </h2>
          <p className="section-subtitle">{t.subtitle}</p>
        </div>

        <div className="scanner-shell">
          {renderServiceStatusBanner()}

          <input
            ref={fileInputRef}
            type="file"
            accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
            onChange={handleFileChange}
            className="sr-only"
            aria-label={t.chooseImage}
          />

          {isCameraVisible && (
            <div className="camera-stage" aria-label={t.cameraBadge}>
              <div className="camera-viewport">
                <video
                  ref={videoRef}
                  autoPlay
                  playsInline
                  muted
                  className="camera-video"
                  aria-label={t.cameraBadge}
                />

                {cameraState === 'starting' && (
                  <div className="camera-starting-overlay" role="status" aria-live="polite">
                    <Loader2 size={28} className="spin-icon-light" aria-hidden="true" />
                    <span>{t.startingCamera}</span>
                  </div>
                )}

                <div className="leaf-guide-overlay" aria-hidden="true">
                  <div className="guide-pill-top">{t.guideTop}</div>

                  <div className="guide-box">
                    <span className="guide-corner tl" />
                    <span className="guide-corner tr" />
                    <span className="guide-corner bl" />
                    <span className="guide-corner br" />

                    <svg
                      className="guide-leaf-silhouette"
                      viewBox="0 0 140 160"
                      fill="none"
                      xmlns="http://www.w3.org/2000/svg"
                    >
                      <path
                        d="M112 24C64 26 30 58 26 116c28 2 56-10 74-34 15-20 18-40 12-58Z"
                        stroke="rgba(255,255,255,0.72)"
                        strokeWidth="2.2"
                        strokeDasharray="6 6"
                      />
                      <path
                        d="M24 134c16-24 40-50 70-74"
                        stroke="rgba(226,169,59,0.85)"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeDasharray="4 5"
                      />
                    </svg>
                  </div>

                  <div className="guide-pill-bottom">{t.guideBottom}</div>
                </div>
              </div>

              <div className="camera-controls">
                <button
                  type="button"
                  className="btn btn-primary capture-btn"
                  onClick={handleCapturePhoto}
                  disabled={cameraState !== 'active'}
                >
                  <Camera size={20} aria-hidden="true" />
                  {t.capturePhoto}
                </button>

                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleSwitchCamera}
                  disabled={cameraState !== 'active'}
                >
                  <SwitchCamera size={18} aria-hidden="true" />
                  {t.switchCamera}
                </button>

                <button type="button" className="btn btn-secondary" onClick={triggerFilePicker}>
                  <ImagePlus size={18} aria-hidden="true" />
                  {t.uploadInstead}
                </button>

                <button type="button" className="btn btn-ghost" onClick={handleCloseCamera}>
                  <X size={18} aria-hidden="true" />
                  {t.close}
                </button>
              </div>
            </div>
          )}

          {!isCameraVisible && !selectedImage && (
            <div className="scanner-entry-grid">
              <div className="camera-launch-card">
                <div className="camera-launch-badge">
                  <span className="eyebrow-dot" aria-hidden="true" />
                  {t.cameraBadge}
                </div>

                <div className="camera-launch-frame" aria-hidden="true">
                  <div className="mini-guide-corners">
                    <span className="guide-corner tl" />
                    <span className="guide-corner tr" />
                    <span className="guide-corner bl" />
                    <span className="guide-corner br" />
                    <Camera size={36} strokeWidth={1.75} />
                  </div>
                </div>

                <h3 className="entry-card-title">{t.cameraTitle}</h3>
                <p className="entry-card-copy">{t.cameraCopy}</p>

                <button
                  type="button"
                  className="btn btn-primary open-camera-btn"
                  onClick={() => startCamera('environment')}
                >
                  <Camera size={19} aria-hidden="true" />
                  {t.openCamera}
                </button>
              </div>

              <div
                role="button"
                tabIndex={0}
                aria-describedby={helperTextId}
                className={`upload-dropzone ${isDragging ? 'is-dragging' : ''}`}
                onClick={triggerFilePicker}
                onKeyDown={handleDropzoneKeyDown}
                onDragEnter={handleDragEnter}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
              >
                <div className="dropzone-icon-wrap" aria-hidden="true">
                  <UploadCloud size={30} strokeWidth={1.9} />
                </div>

                <h3 className="entry-card-title">
                  {isDragging ? t.uploadDragging : t.uploadTitle}
                </h3>
                <p id={helperTextId} className="entry-card-copy">
                  {t.uploadCopy}
                </p>

                <button
                  type="button"
                  className="btn btn-secondary dropzone-btn"
                  onClick={(event) => {
                    event.stopPropagation();
                    triggerFilePicker();
                  }}
                >
                  <ImagePlus size={18} aria-hidden="true" />
                  {t.chooseImage}
                </button>
              </div>
            </div>
          )}

          {!isCameraVisible && selectedImage && isCropping && (
            <ImageCropper
              imageUrl={selectedImage.originalPreviewUrl || selectedImage.previewUrl}
              fileName={selectedImage.fileName}
              onApplyCrop={(croppedData) => {
                setIsCropping(false);
                onApplyCrop?.(croppedData);
              }}
              onCancel={() => setIsCropping(false)}
            />
          )}

          {!isCameraVisible && selectedImage && !isCropping && (
            <div className="preview-stage">
              <div className="preview-media">
                <img
                  src={selectedImage.previewUrl}
                  alt={selectedImage.fileName}
                  className="preview-image"
                />

                {!isAnalyzing && (
                  <div className="preview-frame-hint" aria-hidden="true">
                    {t.readyHint}
                  </div>
                )}

                {isAnalyzing && (
                  <div className="scanning-overlay" aria-hidden="true">
                    <div className="scanning-corners">
                      <span className="guide-corner tl" />
                      <span className="guide-corner tr" />
                      <span className="guide-corner bl" />
                      <span className="guide-corner br" />
                    </div>
                    <div className="scanning-line" />
                    <div className="scanning-pill">
                      <ScanLine size={16} />
                      <span>{t.analyzingPill}</span>
                    </div>
                  </div>
                )}
              </div>

              <div className="preview-details">
                <div className="preview-meta">
                  <div className="preview-badge-row">
                    <span className="preview-badge">{sourceBadgeLabel}</span>
                    {selectedImage.isCropped && (
                      <span className="cropped-pill">{t.croppedBadge}</span>
                    )}
                  </div>
                  <h3 className="preview-filename">{selectedImage.fileName}</h3>
                  <p className="preview-submeta">
                    {selectedImage.fileSize
                      ? `${formatFileSize(selectedImage.fileSize)} · ${t.submetaReady}`
                      : t.submetaReady}
                  </p>
                </div>

                <div className="framing-tips-box" role="note" aria-label={t.framingTipsTitle}>
                  <div className="framing-tips-head">
                    <Sun size={16} aria-hidden="true" />
                    <span>{t.framingTipsTitle}</span>
                  </div>
                  <ul className="framing-tips-list">
                    {t.framingTips.map((tip) => (
                      <li key={tip}>
                        <CheckCircle2 size={15} aria-hidden="true" />
                        <span>{tip}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {previewQuality && !previewQuality.passed && (
                  <div className="preview-quality-alert" role="status" aria-live="polite">
                    <AlertTriangle size={18} aria-hidden="true" />
                    <div>
                      <p className="preview-quality-title">{t.precheckWarningTitle}</p>
                      <p className="preview-quality-copy">{previewQuality.reasons?.[0]}</p>
                    </div>
                  </div>
                )}

                {isAnalyzing && (
                  <div className="analysis-status" role="status" aria-live="polite">
                    <Loader2 size={20} className="spin-icon" aria-hidden="true" />
                    <div>
                      <p className="analysis-status-title">{t.analyzingTitle}</p>
                      <p className="analysis-status-step">
                        {t.loadingMessages[loadingStep % t.loadingMessages.length]}
                      </p>
                    </div>
                  </div>
                )}

                <div className="preview-actions">
                  <button
                    type="button"
                    className="btn btn-primary analyze-btn"
                    onClick={onAnalyze}
                    disabled={isAnalyzing}
                  >
                    {isAnalyzing ? (
                      <>
                        <Loader2 size={18} className="spin-icon" aria-hidden="true" />
                        {t.analyzingBtn}
                      </>
                    ) : (
                      <>
                        <ScanLine size={18} aria-hidden="true" />
                        {t.analyzeBtn}
                      </>
                    )}
                  </button>

                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => setIsCropping(true)}
                    disabled={isAnalyzing}
                  >
                    <Crop size={16} aria-hidden="true" />
                    {t.cropBtn}
                  </button>

                  {selectedImage.isCropped && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={onResetToOriginal}
                      disabled={isAnalyzing}
                    >
                      <RotateCcw size={16} aria-hidden="true" />
                      {t.resetOriginalBtn}
                    </button>
                  )}

                  {selectedImage.source === 'camera' ? (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={handleRetake}
                      disabled={isAnalyzing}
                    >
                      <RotateCcw size={16} aria-hidden="true" />
                      {t.retakeBtn}
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => startCamera('environment')}
                      disabled={isAnalyzing}
                    >
                      <Camera size={16} aria-hidden="true" />
                      {t.useCameraBtn}
                    </button>
                  )}

                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={triggerFilePicker}
                    disabled={isAnalyzing}
                  >
                    <RefreshCw size={16} aria-hidden="true" />
                    {selectedImage.source === 'camera' ? t.uploadInsteadSmall : t.chooseAnotherBtn}
                  </button>

                  <button
                    type="button"
                    className="btn btn-ghost clear-btn"
                    onClick={onClearImage}
                    disabled={isAnalyzing}
                  >
                    <Trash2 size={16} aria-hidden="true" />
                    {t.removeBtn}
                  </button>
                </div>

                {canUseDemoFallback && !isAnalyzing && (
                  <div className="dev-demo-row">
                    <button
                      type="button"
                      className="btn btn-ghost dev-demo-btn"
                      onClick={onRunDemoFallback}
                    >
                      <FlaskConical size={15} aria-hidden="true" />
                      {t.devDemoBtn}
                    </button>
                  </div>
                )}
              </div>
            </div>
          )}

          {cameraError && (
            <div className="scanner-camera-alert" role="alert">
              <div className="scanner-alert-content">
                <AlertCircle size={20} aria-hidden="true" />
                <div>
                  <p className="scanner-alert-title">{t.cameraAlertTitle}</p>
                  <p className="scanner-alert-text">{cameraError}</p>
                </div>
              </div>
              <div className="scanner-alert-actions">
                <button type="button" className="btn btn-primary" onClick={triggerFilePicker}>
                  <ImagePlus size={17} aria-hidden="true" />
                  {t.uploadPhotoInstead}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => startCamera(facingMode)}
                >
                  {t.tryCameraAgain}
                </button>
              </div>
            </div>
          )}

          {errorMessage && (
            <div className="checker-error-card" role="alert">
              <div className="checker-error-main">
                <AlertCircle size={20} aria-hidden="true" />
                <div>
                  <p className="checker-error-title">
                    {errorCode === 'AI_NOT_CONFIGURED' || errorCode === 'SERVER_UNREACHABLE'
                      ? t.errorTitleConfig
                      : t.errorTitleGeneral}
                  </p>
                  <p className="checker-error-text">{errorMessage}</p>
                </div>
              </div>

              <div className="checker-error-actions">
                {selectedImage && errorCode !== 'INVALID_IMAGE' && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={onAnalyze}
                    disabled={isAnalyzing}
                  >
                    <RefreshCw size={16} aria-hidden="true" />
                    {t.retryAnalysis}
                  </button>
                )}

                {selectedImage && canUseDemoFallback && (
                  <button
                    type="button"
                    className="btn btn-accent"
                    onClick={onRunDemoFallback}
                    disabled={isAnalyzing}
                  >
                    <FlaskConical size={16} aria-hidden="true" />
                    {t.devDemoBtn}
                  </button>
                )}
              </div>
            </div>
          )}

          <div className="sample-strip">
            <span className="sample-strip-label">{t.sampleStripLabel}</span>
            <div className="sample-buttons" role="group" aria-label={t.sampleStripLabel}>
              {SAMPLE_LEAVES.map((sample) => {
                const isSelected = selectedImage?.sampleId === sample.id;
                const localizedSample = t.samples[sample.id] || sample;
                return (
                  <button
                    key={sample.id}
                    type="button"
                    className={`sample-chip ${isSelected ? 'is-selected' : ''}`}
                    onClick={() => handleSampleClick(sample)}
                    disabled={isAnalyzing}
                    aria-pressed={isSelected}
                  >
                    <img src={sample.imageUrl} alt="" className="sample-thumb" aria-hidden="true" />
                    <span className="sample-text">
                      <span className="sample-name">{localizedSample.label}</span>
                      <span className="sample-hint">{localizedSample.hint}</span>
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
