import { useEffect, useRef, useState } from 'react';
import Navbar from './components/Navbar';
import Hero from './components/Hero';
import FeatureShowcase from './components/FeatureShowcase';
import PlantScanner from './components/PlantScanner';
import ResultsSection from './components/ResultsSection';
import VoiceAssistant from './components/VoiceAssistant';
import HowItWorks from './components/HowItWorks';
import LearnSection from './components/LearnSection';
import ScanHistoryPage from './components/ScanHistoryPage';
import FieldTrackerPage from './components/FieldTrackerPage';
import Footer from './components/Footer';
import { getDemoAnalysisForInput } from './data/demoResults';
import { useLanguage } from './i18n/LanguageContext';
import { TRANSLATIONS } from './i18n/translations';
import { analyzePlantWithBackend, fetchServiceHealth } from './utils/apiClient';
import { validatePlantImageFile } from './utils/fileValidation';
import {
  assessPlantImageQuality,
  buildQualityFailureResult,
} from './utils/imageQualityCheck';
import { extractStressFingerprintInBrowser } from './utils/plantStressFingerprint';
import {
  clearScanHistory,
  createScanHistoryEntry,
  deleteScanHistoryItem,
  loadScanHistory,
  prepareScanPhotoForStorage,
  saveScanHistoryItem,
} from './utils/scanHistoryStorage';
import {
  appendObservationToField,
  attachCheckRecordToField,
  createFieldRecord,
  loadTrackedFields,
  persistTrackedFields,
} from './utils/fieldTrackerStorage';

export default function App() {
  const { language } = useLanguage();
  const tCommon = TRANSLATIONS[language].common;

  const [activeView, setActiveView] = useState(() => {
    if (typeof window === 'undefined') return 'home';
    if (window.location.hash === '#history') return 'history';
    if (window.location.hash === '#field-tracker') return 'field-tracker';
    return 'home';
  });
  const [linkedCropContext, setLinkedCropContext] = useState('');
  const [trackedFields, setTrackedFields] = useState([]);
  const [selectedFieldId, setSelectedFieldId] = useState('');
  const [scanHistory, setScanHistory] = useState([]);
  const [activeScanId, setActiveScanId] = useState('');
  const [isHistoryLoading, setIsHistoryLoading] = useState(true);
  const [selectedHistoryId, setSelectedHistoryId] = useState(null);

  const [selectedImage, setSelectedImage] = useState(null);
  const [previewQuality, setPreviewQuality] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [loadingStep, setLoadingStep] = useState(0);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [errorMessage, setErrorMessage] = useState('');
  const [errorCode, setErrorCode] = useState('');
  const [serviceHealth, setServiceHealth] = useState({
    checked: false,
    reachable: false,
    configured: false,
    provider: '',
    model: '',
    allowDemoFallback: false,
    kaggle: { configured: false, loaded: false, stats: null },
  });

  const scannerRef = useRef(null);
  const scannerActionsRef = useRef(null);
  const resultsRef = useRef(null);
  const assistantRef = useRef(null);
  const historyRef = useRef(null);
  const trackerRef = useRef(null);
  const originalObjectUrlRef = useRef(null);
  const croppedObjectUrlRef = useRef(null);
  const intervalRef = useRef(null);

  const canUseDemoFallback = Boolean(
    serviceHealth.allowDemoFallback ||
      import.meta.env.VITE_ENABLE_DEMO_FALLBACK === 'true' ||
      import.meta.env.DEV
  );

  const clearLoadingTimer = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  };

  const revokeCroppedObjectUrl = () => {
    if (croppedObjectUrlRef.current) {
      URL.revokeObjectURL(croppedObjectUrlRef.current);
      croppedObjectUrlRef.current = null;
    }
  };

  const revokeAllObjectUrls = () => {
    if (originalObjectUrlRef.current) {
      URL.revokeObjectURL(originalObjectUrlRef.current);
      originalObjectUrlRef.current = null;
    }
    revokeCroppedObjectUrl();
  };

  useEffect(() => {
    let active = true;
    fetchServiceHealth().then((health) => {
      if (active) {
        setServiceHealth({ checked: true, ...health });
      }
    });

    loadScanHistory()
      .then((items) => {
        if (active) {
          setScanHistory(items);
        }
      })
      .finally(() => {
        if (active) {
          setIsHistoryLoading(false);
        }
      });

    loadTrackedFields().then((items) => {
      if (active) {
        setTrackedFields(items);
        if (items.length > 0) {
          setSelectedFieldId((prev) => prev || items[0].id);
        }
      }
    });

    const handleHashChange = () => {
      if (window.location.hash === '#history') {
        setActiveView('history');
      } else if (window.location.hash === '#field-tracker') {
        setActiveView('field-tracker');
      } else {
        setActiveView('home');
        setSelectedHistoryId(null);
      }
    };

    window.addEventListener('hashchange', handleHashChange);

    return () => {
      active = false;
      window.removeEventListener('hashchange', handleHashChange);
      clearLoadingTimer();
      revokeAllObjectUrls();
    };
  }, []);

  useEffect(() => {
    let active = true;
    if (!selectedImage?.previewUrl) {
      setPreviewQuality(null);
      return;
    }

    assessPlantImageQuality(selectedImage, language).then((quality) => {
      if (active) {
        setPreviewQuality(quality);
      }
    });

    return () => {
      active = false;
    };
  }, [selectedImage, language]);

  const persistScanToHistory = async (analysis, imageSnapshot, scanLanguage) => {
    try {
      const { photoDataUrl, thumbnailDataUrl } = await prepareScanPhotoForStorage(imageSnapshot);
      const activeField = trackedFields.find((f) => f.id === selectedFieldId) || null;
      const entry = createScanHistoryEntry({
        analysisResult: analysis,
        selectedImage: imageSnapshot,
        photoDataUrl,
        thumbnailDataUrl,
        plantIdentifier: activeField?.name || linkedCropContext || analysis?.plantName || '',
        fieldId: activeField?.id || '',
        fieldName: activeField?.name || '',
        language: scanLanguage,
      });
      setActiveScanId(entry.id);
      const updated = await saveScanHistoryItem(entry);
      setScanHistory(updated);
    } catch {
      // Never disrupt active scan results if device storage is restricted
    }
  };

  const handleUpdateScanPlantIdentifier = async (scanId, plantIdentifier) => {
    const target = scanHistory.find((item) => item.id === scanId);
    if (!target) return;
    const updatedEntry = {
      ...target,
      plantIdentifier: String(plantIdentifier || '').trim(),
    };
    try {
      const updated = await saveScanHistoryItem(updatedEntry);
      setScanHistory(updated);
    } catch {
      // Ignore storage write errors
    }
  };

  const handleSelectFile = (file) => {
    const validation = validatePlantImageFile(file, language);
    if (!validation.valid) {
      setErrorMessage(validation.error);
      setErrorCode('INVALID_IMAGE');
      return;
    }

    clearLoadingTimer();
    revokeAllObjectUrls();

    const previewUrl = URL.createObjectURL(file);
    originalObjectUrlRef.current = previewUrl;

    setErrorMessage('');
    setErrorCode('');
    setAnalysisResult(null);
    setSelectedImage({
      previewUrl,
      file,
      blob: null,
      fileName: file.name,
      fileSize: file.size,
      sampleId: null,
      source: 'upload',
      isCropped: false,
      originalPreviewUrl: previewUrl,
      originalFile: file,
      originalBlob: null,
      originalFileSize: file.size,
    });
  };

  const handleSelectCapture = ({ previewUrl, fileName, fileSize, blob = null }) => {
    clearLoadingTimer();
    revokeAllObjectUrls();

    if (previewUrl.startsWith('blob:')) {
      originalObjectUrlRef.current = previewUrl;
    }

    setErrorMessage('');
    setErrorCode('');
    setAnalysisResult(null);
    setSelectedImage({
      previewUrl,
      file: null,
      blob,
      fileName,
      fileSize,
      sampleId: null,
      source: 'camera',
      isCropped: false,
      originalPreviewUrl: previewUrl,
      originalFile: null,
      originalBlob: blob,
      originalFileSize: fileSize,
    });
  };

  const handleSelectSample = (sample) => {
    clearLoadingTimer();
    revokeAllObjectUrls();

    setErrorMessage('');
    setErrorCode('');
    setAnalysisResult(null);
    setSelectedImage({
      previewUrl: sample.imageUrl,
      file: null,
      blob: null,
      fileName: sample.fileName,
      fileSize: null,
      sampleId: sample.id,
      source: 'sample',
      isCropped: false,
      originalPreviewUrl: sample.imageUrl,
      originalFile: null,
      originalBlob: null,
      originalFileSize: null,
    });
  };

  const handleApplyCrop = ({ previewUrl, blob, fileSize }) => {
    if (!selectedImage) return;
    clearLoadingTimer();
    revokeCroppedObjectUrl();

    if (previewUrl.startsWith('blob:')) {
      croppedObjectUrlRef.current = previewUrl;
    }

    setErrorMessage('');
    setErrorCode('');
    setAnalysisResult(null);
    setSelectedImage((prev) =>
      prev
        ? {
            ...prev,
            previewUrl,
            file: null,
            blob,
            fileSize,
            isCropped: true,
          }
        : null
    );
  };

  const handleResetToOriginal = () => {
    if (!selectedImage) return;
    clearLoadingTimer();
    revokeCroppedObjectUrl();

    setErrorMessage('');
    setErrorCode('');
    setAnalysisResult(null);
    setSelectedImage((prev) =>
      prev
        ? {
            ...prev,
            previewUrl: prev.originalPreviewUrl || prev.previewUrl,
            file: prev.originalFile || null,
            blob: prev.originalBlob || null,
            fileSize: prev.originalFileSize ?? prev.fileSize,
            isCropped: false,
          }
        : null
    );
  };

  const handleClearImage = () => {
    clearLoadingTimer();
    revokeAllObjectUrls();
    setSelectedImage(null);
    setPreviewQuality(null);
    setAnalysisResult(null);
    setActiveScanId('');
    setIsAnalyzing(false);
    setErrorMessage('');
    setErrorCode('');
  };

  const scrollToResults = () => {
    requestAnimationFrame(() => {
      if (resultsRef.current) {
        resultsRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
        resultsRef.current.focus({ preventScroll: true });
      }
    });
  };

  const handleAnalyze = async () => {
    if (!selectedImage || isAnalyzing) return;

    const imageSnapshot = { ...selectedImage };

    clearLoadingTimer();
    setErrorMessage('');
    setErrorCode('');
    setAnalysisResult(null);
    setIsAnalyzing(true);
    setLoadingStep(0);

    intervalRef.current = setInterval(() => {
      setLoadingStep((prev) => (prev + 1) % 3);
    }, 1200);

    try {
      const [precheckQuality, browserFingerprint] = await Promise.all([
        assessPlantImageQuality(imageSnapshot, language),
        extractStressFingerprintInBrowser(imageSnapshot),
      ]);
      if (!precheckQuality.passed) {
        const failureResult = buildQualityFailureResult({
          quality: precheckQuality,
          fileName: imageSnapshot.fileName,
          language,
        });
        failureResult.stressFingerprint = browserFingerprint;
        setActiveScanId('');
        setAnalysisResult(failureResult);
        scrollToResults();
        return;
      }

      const analysis = await analyzePlantWithBackend({ selectedImage: imageSnapshot, language });
      if (!analysis.stressFingerprint) {
        analysis.stressFingerprint = browserFingerprint;
      }
      setActiveScanId('');
      setAnalysisResult(analysis);
      scrollToResults();
      if (analysis.isClearImage !== false && analysis.imageQuality?.passed !== false) {
        persistScanToHistory(analysis, imageSnapshot, language);
      }
    } catch (error) {
      if (
        error?.code === 'SERVER_UNREACHABLE' ||
        error?.code === 'AI_NOT_CONFIGURED'
      ) {
        const browserFingerprint = await extractStressFingerprintInBrowser(imageSnapshot);
        const demoResult = getDemoAnalysisForInput({
          fileName: imageSnapshot.fileName,
          fileSize: imageSnapshot.fileSize,
          sampleId: imageSnapshot.sampleId,
          language,
        });
        demoResult.stressFingerprint = browserFingerprint;
        setActiveScanId('');
        setAnalysisResult(demoResult);
        scrollToResults();
        persistScanToHistory(demoResult, imageSnapshot, language);
        return;
      }
      setErrorMessage(
        error?.message ||
          (language === 'kn'
            ? 'ಸಸ್ಯದ ಫೋಟೋವನ್ನು ಈಗ ವಿಶ್ಲೇಷಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.'
            : 'Could not analyze the plant photo right now. Please try again.')
      );
      setErrorCode(error?.code || 'API_ERROR');
    } finally {
      clearLoadingTimer();
      setIsAnalyzing(false);
    }
  };

  const handleRunDemoFallback = async () => {
    if (!selectedImage || isAnalyzing || !canUseDemoFallback) return;

    const imageSnapshot = { ...selectedImage };

    clearLoadingTimer();
    setErrorMessage('');
    setErrorCode('');
    const browserFingerprint = await extractStressFingerprintInBrowser(imageSnapshot);
    const demoResult = getDemoAnalysisForInput({
      fileName: selectedImage.fileName,
      fileSize: selectedImage.fileSize,
      sampleId: selectedImage.sampleId,
      language,
    });
    demoResult.stressFingerprint = browserFingerprint;
    setActiveScanId('');
    setAnalysisResult(demoResult);
    scrollToResults();
    persistScanToHistory(demoResult, imageSnapshot, language);
  };

  const handleNavigate = (view, hashTarget = '') => {
    if (view === 'history') {
      setActiveView('history');
      setSelectedHistoryId(null);
      if (typeof window !== 'undefined' && window.location.hash !== '#history') {
        window.history.pushState(null, '', '#history');
      }
      requestAnimationFrame(() => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
        historyRef.current?.focus({ preventScroll: true });
      });
      return;
    }

    if (view === 'field-tracker') {
      setActiveView('field-tracker');
      setSelectedHistoryId(null);
      if (typeof window !== 'undefined' && window.location.hash !== '#field-tracker') {
        window.history.pushState(null, '', '#field-tracker');
      }
      requestAnimationFrame(() => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
        trackerRef.current?.focus({ preventScroll: true });
      });
      return;
    }

    setActiveView('home');
    setSelectedHistoryId(null);
    const normalizedHash = hashTarget ? `#${hashTarget}` : '#top';
    if (typeof window !== 'undefined' && window.location.hash !== normalizedHash) {
      window.history.pushState(null, '', normalizedHash);
    }

    setTimeout(() => {
      if (!hashTarget || hashTarget === 'top') {
        window.scrollTo({ top: 0, behavior: 'smooth' });
        return;
      }
      const targetEl = document.getElementById(hashTarget);
      if (targetEl) {
        targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }, 40);
  };

  const handleDeleteHistoryItem = async (id) => {
    try {
      const updated = await deleteScanHistoryItem(id);
      setScanHistory(updated);
      if (selectedHistoryId === id) {
        setSelectedHistoryId(null);
      }
    } catch {
      // Ignore storage delete errors
    }
  };

  const handleClearAllHistory = async () => {
    try {
      const updated = await clearScanHistory();
      setScanHistory(updated);
      setSelectedHistoryId(null);
    } catch {
      // Ignore storage clear errors
    }
  };

  const handleCreateField = async (formValues) => {
    const newField = createFieldRecord(formValues);
    const updated = await persistTrackedFields([newField, ...trackedFields]);
    setTrackedFields(updated);
    setSelectedFieldId(newField.id);
  };

  const handleDeleteField = async (fieldId) => {
    const updated = await persistTrackedFields(trackedFields.filter((f) => f.id !== fieldId));
    setTrackedFields(updated);
    if (selectedFieldId === fieldId) {
      setSelectedFieldId(updated[0]?.id || '');
    }
  };

  const handleDeleteFieldRecord = async (fieldId, recordId) => {
    const nextFields = trackedFields.map((f) =>
      f.id === fieldId
        ? { ...f, records: (f.records || []).filter((r) => r.id !== recordId) }
        : f
    );
    const updated = await persistTrackedFields(nextFields);
    setTrackedFields(updated);
  };

  const handleAddObservation = async (obsPayload) => {
    const nextFields = appendObservationToField(trackedFields, obsPayload);
    const updated = await persistTrackedFields(nextFields);
    setTrackedFields(updated);
  };

  const handleSaveScanToField = async (fieldId, scanResult) => {
    let thumbUrl = '';
    if (selectedImage) {
      try {
        const prepared = await prepareScanPhotoForStorage(selectedImage);
        thumbUrl = prepared.thumbnailDataUrl || prepared.photoDataUrl || '';
      } catch {
        thumbUrl = '';
      }
    }
    const nextFields = attachCheckRecordToField(trackedFields, {
      fieldId,
      entryType: 'plant_scan',
      payload: scanResult,
      thumbnailDataUrl: thumbUrl,
    });
    const updated = await persistTrackedFields(nextFields);
    setTrackedFields(updated);
    setSelectedFieldId(fieldId);
  };

  const handleAskAssistantFromHistory = (scan) => {
    if (!scan?.analysis) return;
    clearLoadingTimer();
    revokeAllObjectUrls();
    setErrorMessage('');
    setErrorCode('');
    const restoredUrl = scan.photoDataUrl || scan.thumbnailDataUrl || '';
    setSelectedImage({
      previewUrl: restoredUrl,
      file: null,
      blob: null,
      fileName: scan.fileName || scan.analysis.analyzedFileName || 'plant-leaf.jpg',
      fileSize: null,
      sampleId: null,
      source: scan.source || 'upload',
      isCropped: false,
      originalPreviewUrl: restoredUrl,
      originalFile: null,
      originalBlob: null,
      originalFileSize: null,
    });
    setAnalysisResult(scan.analysis);
    handleNavigate('home', 'voice-assistant');
  };

  const handleChooseAnotherFromResults = () => {
    scannerActionsRef.current?.openFilePicker();
  };

  const handleCropFromResults = () => {
    scannerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    scannerActionsRef.current?.openCropper();
  };

  const handleRetakeFromResults = () => {
    scannerRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    scannerActionsRef.current?.openCamera();
  };

  const handleResetAndFocusScanner = () => {
    handleClearImage();
    if (scannerRef.current) {
      scannerRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
      setTimeout(() => {
        scannerRef.current?.focus({ preventScroll: true });
      }, 250);
    }
  };

  const handleHeroScanClick = (event) => {
    event?.preventDefault();
    if (scannerRef.current) {
      scannerRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
      setTimeout(() => {
        scannerRef.current?.focus({ preventScroll: true });
      }, 350);
    }
  };

  const handleJumpToAssistant = () => {
    if (assistantRef.current) {
      assistantRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
      setTimeout(() => {
        assistantRef.current?.focus({ preventScroll: true });
      }, 300);
    }
  };

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        {tCommon.skipLink}
      </a>

      <Navbar
        activeView={activeView}
        historyCount={scanHistory.length}
        onNavigate={handleNavigate}
      />

      <main id="main-content">
        {activeView === 'history' ? (
          <ScanHistoryPage
            scans={scanHistory}
            isLoading={isHistoryLoading}
            selectedScanId={selectedHistoryId}
            fields={trackedFields}
            onSavePlantIdentifier={handleUpdateScanPlantIdentifier}
            onSelectScan={(id) => {
              setSelectedHistoryId(id);
              requestAnimationFrame(() => {
                window.scrollTo({ top: 0, behavior: 'smooth' });
              });
            }}
            onCloseScan={() => setSelectedHistoryId(null)}
            onDeleteScan={handleDeleteHistoryItem}
            onClearAll={handleClearAllHistory}
            onGoToScanner={() => handleNavigate('home', 'scanner')}
            onAskAssistant={handleAskAssistantFromHistory}
            historyRef={historyRef}
          />
        ) : activeView === 'field-tracker' ? (
          <FieldTrackerPage
            fields={trackedFields}
            selectedFieldId={selectedFieldId}
            onSelectField={setSelectedFieldId}
            onCreateField={handleCreateField}
            onDeleteField={handleDeleteField}
            onDeleteRecord={handleDeleteFieldRecord}
            onAddObservation={handleAddObservation}
            onRunPlantScanForField={(field) => {
              if (field?.crop) setLinkedCropContext(field.crop);
              if (field?.id) setSelectedFieldId(field.id);
              handleNavigate('home', 'scanner');
            }}
            trackerRef={trackerRef}
          />
        ) : (
          <>
            <Hero onCheckPlantClick={handleHeroScanClick} onNavigate={handleNavigate} />

            <FeatureShowcase onNavigate={handleNavigate} />

            <PlantScanner
              selectedImage={selectedImage}
              previewQuality={previewQuality}
              isAnalyzing={isAnalyzing}
              loadingStep={loadingStep}
              errorMessage={errorMessage}
              errorCode={errorCode}
              serviceHealth={serviceHealth}
              canUseDemoFallback={canUseDemoFallback}
              onSelectFile={handleSelectFile}
              onSelectCapture={handleSelectCapture}
              onSelectSample={handleSelectSample}
              onApplyCrop={handleApplyCrop}
              onResetToOriginal={handleResetToOriginal}
              onClearImage={handleClearImage}
              onAnalyze={handleAnalyze}
              onRunDemoFallback={handleRunDemoFallback}
              scannerRef={scannerRef}
              scannerActionsRef={scannerActionsRef}
            />

            <ResultsSection
              key={
                analysisResult
                  ? `${analysisResult.analyzedFileName}-${analysisResult.possibleDisease || 'quality'}-${language}`
                  : 'empty'
              }
              result={analysisResult}
              previewUrl={selectedImage?.previewUrl}
              isCropped={Boolean(selectedImage?.isCropped)}
              initialPlantType={linkedCropContext}
              fields={trackedFields}
              selectedFieldId={selectedFieldId}
              scanHistory={scanHistory}
              currentScanId={activeScanId}
              currentPlantIdentifier={
                scanHistory.find((s) => s.id === activeScanId)?.plantIdentifier ||
                trackedFields.find((f) => f.id === selectedFieldId)?.name ||
                linkedCropContext
              }
              onSavePlantIdentifier={handleUpdateScanPlantIdentifier}
              onSaveToField={handleSaveScanToField}
              onOpenFieldTracker={() => handleNavigate('field-tracker', 'field-tracker')}
              onReset={handleResetAndFocusScanner}
              onChooseAnother={handleChooseAnotherFromResults}
              onCropImage={handleCropFromResults}
              onRetakePhoto={handleRetakeFromResults}
              onResetToOriginal={handleResetToOriginal}
              onAskAssistant={handleJumpToAssistant}
              resultsRef={resultsRef}
            />

            <VoiceAssistant scanResult={analysisResult} assistantRef={assistantRef} />

            <HowItWorks />

            <LearnSection />
          </>
        )}
      </main>

      <Footer onNavigate={handleNavigate} />
    </div>
  );
}
