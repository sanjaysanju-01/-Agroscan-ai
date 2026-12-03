import { useEffect, useRef, useState } from 'react';
import Navbar from './components/Navbar';
import Hero from './components/Hero';
import PlantScanner from './components/PlantScanner';
import ResultsSection from './components/ResultsSection';
import VoiceAssistant from './components/VoiceAssistant';
import HowItWorks from './components/HowItWorks';
import LearnSection from './components/LearnSection';
import Footer from './components/Footer';
import { getDemoAnalysisForInput } from './data/demoResults';
import { useLanguage } from './i18n/LanguageContext';
import { TRANSLATIONS } from './i18n/translations';
import { analyzePlantWithBackend, fetchServiceHealth } from './utils/apiClient';
import { validatePlantImageFile } from './utils/fileValidation';

export default function App() {
  const { language } = useLanguage();
  const tCommon = TRANSLATIONS[language].common;

  const [selectedImage, setSelectedImage] = useState(null);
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
  const resultsRef = useRef(null);
  const assistantRef = useRef(null);
  const objectUrlRef = useRef(null);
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

  const revokeCurrentObjectUrl = () => {
    if (objectUrlRef.current) {
      URL.revokeObjectURL(objectUrlRef.current);
      objectUrlRef.current = null;
    }
  };

  useEffect(() => {
    let active = true;
    fetchServiceHealth().then((health) => {
      if (active) {
        setServiceHealth({ checked: true, ...health });
      }
    });

    return () => {
      active = false;
      clearLoadingTimer();
      revokeCurrentObjectUrl();
    };
  }, []);

  const handleSelectFile = (file) => {
    const validation = validatePlantImageFile(file, language);
    if (!validation.valid) {
      setErrorMessage(validation.error);
      setErrorCode('INVALID_IMAGE');
      return;
    }

    clearLoadingTimer();
    revokeCurrentObjectUrl();

    const previewUrl = URL.createObjectURL(file);
    objectUrlRef.current = previewUrl;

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
    });
  };

  const handleSelectCapture = ({ previewUrl, fileName, fileSize, blob = null }) => {
    clearLoadingTimer();
    revokeCurrentObjectUrl();

    if (previewUrl.startsWith('blob:')) {
      objectUrlRef.current = previewUrl;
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
    });
  };

  const handleSelectSample = (sample) => {
    clearLoadingTimer();
    revokeCurrentObjectUrl();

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
    });
  };

  const handleClearImage = () => {
    clearLoadingTimer();
    revokeCurrentObjectUrl();
    setSelectedImage(null);
    setAnalysisResult(null);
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
      const analysis = await analyzePlantWithBackend({ selectedImage, language });
      setAnalysisResult(analysis);
      scrollToResults();
    } catch (error) {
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

  const handleRunDemoFallback = () => {
    if (!selectedImage || isAnalyzing || !canUseDemoFallback) return;

    clearLoadingTimer();
    setErrorMessage('');
    setErrorCode('');
    const demoResult = getDemoAnalysisForInput({
      fileName: selectedImage.fileName,
      fileSize: selectedImage.fileSize,
      sampleId: selectedImage.sampleId,
      language,
    });
    setAnalysisResult(demoResult);
    scrollToResults();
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

  const handleHeroScanClick = () => {
    setTimeout(() => {
      scannerRef.current?.focus({ preventScroll: true });
    }, 400);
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

      <Navbar />

      <main id="main-content">
        <Hero onCheckPlantClick={handleHeroScanClick} />

        <PlantScanner
          selectedImage={selectedImage}
          isAnalyzing={isAnalyzing}
          loadingStep={loadingStep}
          errorMessage={errorMessage}
          errorCode={errorCode}
          serviceHealth={serviceHealth}
          canUseDemoFallback={canUseDemoFallback}
          onSelectFile={handleSelectFile}
          onSelectCapture={handleSelectCapture}
          onSelectSample={handleSelectSample}
          onClearImage={handleClearImage}
          onAnalyze={handleAnalyze}
          onRunDemoFallback={handleRunDemoFallback}
          scannerRef={scannerRef}
        />

        <ResultsSection
          key={
            analysisResult
              ? `${analysisResult.analyzedFileName}-${analysisResult.possibleDisease}-${language}`
              : 'empty'
          }
          result={analysisResult}
          previewUrl={selectedImage?.previewUrl}
          onReset={handleResetAndFocusScanner}
          onAskAssistant={handleJumpToAssistant}
          resultsRef={resultsRef}
        />

        <VoiceAssistant scanResult={analysisResult} assistantRef={assistantRef} />

        <HowItWorks />

        <LearnSection />
      </main>

      <Footer />
    </div>
  );
}
