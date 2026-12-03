export const TRANSLATIONS = {
  en: {
    common: {
      skipLink: 'Skip to main content',
    },
    nav: {
      scanner: 'Plant Scanner',
      voiceAssistant: 'Voice Assistant',
      howItWorks: 'How it works',
      learn: 'Learn',
      cta: 'Scan a Plant',
      openMenu: 'Open navigation menu',
      closeMenu: 'Close navigation menu',
      languageLabel: 'Language selector',
    },
    hero: {
      eyebrow: 'AI-Assisted Leaf Checkup',
      title: 'Spot plant diseases early. Grow with confidence.',
      description:
        'PlantCare AI examines close-up photos of your leaves for visible signs of stress, spots, or fungal growth—giving gardeners and small farmers clear clues and gentle next steps before issues spread.',
      primaryBtn: 'Scan a Plant',
      secondaryBtn: 'How it works',
      highlights: [
        'Live camera scan or photo upload',
        'Plain-language care guidance',
        'Honest estimates, never guesswork',
      ],
      imageAlt: 'Fresh green tomato and basil leaves in soft morning sunlight',
      floatingTitle: 'Visual Leaf Screening',
      floatingSubtitle: 'Checks color, spots & surface texture',
    },
    scanner: {
      eyebrow: 'Plant Scanner',
      title: 'Scan a Plant',
      subtitle:
        'Open your camera to scan a leaf live inside the guide frame, or upload a photo from your device. Review your snapshot before sending it for AI screening.',
      readyLocalPrefix: 'Local Kaggle ML Ready:',
      readyCloudPrefix: 'AI Vision Ready:',
      connectedTo: 'Connected to',
      viaServerApi: 'via secure server API.',
      kaggleGrounded: (stats) =>
        `Kaggle Reference Grounded: ${stats.diseaseRecordCount} crop-disease records across ${stats.cropCount} crops (${stats.plantVillageClassCount} PlantVillage classes).`,
      serverUnreachableTitle: 'Backend Server Not Reachable:',
      serverUnreachableBody:
        'Start the full-stack server with npm run dev so leaf photos can be sent for analysis.',
      visionKeyNeededTitle: 'Vision AI Key Needed:',
      visionKeyNeededBody:
        'Kaggle datasets are synced for reference grounding, and live photo analysis requires OPENAI_API_KEY (or GEMINI_API_KEY) in .env.',
      cameraBadge: 'Live Leaf Scanner',
      cameraTitle: 'Scan live with your camera',
      cameraCopy:
        'We will only ask for camera access when you tap below. Use the on-screen frame to center a leaf clearly.',
      openCamera: 'Open camera',
      uploadTitle: 'Or upload a leaf photo',
      uploadDragging: 'Drop your leaf photo here',
      uploadCopy:
        'Drag and drop an image here, or choose one from your gallery. Accepts JPG, PNG, and WEBP up to 10 MB.',
      chooseImage: 'Choose image',
      startingCamera: 'Starting camera...',
      guideTop: 'Position 1–2 leaves inside the frame',
      guideBottom: 'Natural daylight works best · Hold steady',
      capturePhoto: 'Capture photo',
      switchCamera: 'Switch camera',
      uploadInstead: 'Upload image instead',
      close: 'Close',
      badgeCamera: 'Captured Photo',
      badgeSample: 'Sample Leaf',
      badgeUpload: 'Uploaded Photo',
      readyHint: 'Ready to analyze',
      analyzingPill: 'Analyzing with PlantCare AI...',
      analyzingTitle: 'Analyzing leaf photo...',
      loadingMessages: [
        'Sending leaf photo securely to the PlantCare AI server...',
        'Inspecting visible leaf color, spots, and texture...',
        'Checking possible conditions and care recommendations...',
      ],
      submetaReady: 'Review your leaf preview, then tap Analyze',
      analyzeBtn: 'Analyze',
      analyzingBtn: 'Analyzing...',
      retakeBtn: 'Retake photo',
      useCameraBtn: 'Use camera',
      chooseAnotherBtn: 'Choose another image',
      uploadInsteadSmall: 'Upload instead',
      removeBtn: 'Remove',
      devDemoBtn: 'Preview demo result (dev fallback)',
      cameraAlertTitle: 'Camera unavailable',
      cameraUnsupported:
        'Live camera access is not available in this browser or context. You can upload a leaf photo from your device instead.',
      cameraWarmupError:
        'Camera image is still warming up. Wait a moment and tap Capture photo again, or upload an image instead.',
      cameraCaptureError: 'Could not capture photo from camera. Please upload an image instead.',
      uploadPhotoInstead: 'Upload a photo instead',
      tryCameraAgain: 'Try camera again',
      errorTitleConfig: 'Real AI analysis is unavailable',
      errorTitleGeneral: 'Could not complete plant analysis',
      retryAnalysis: 'Retry analysis',
      sampleStripLabel: 'No leaf nearby? Test with a sample leaf photo:',
      samples: {
        'early-blight': { label: 'Tomato Leaf', hint: 'Brown rings' },
        'powdery-mildew': { label: 'Squash Leaf', hint: 'White patches' },
        healthy: { label: 'Garden Leaf', hint: 'Healthy look' },
      },
    },
    results: {
      demoBadge: 'Demo Fallback — Not a real AI diagnosis',
      aiBadgePrefix: 'AI Screening',
      dbBadge: 'General guidance — No verified treatment database',
      askByVoice: 'Ask by voice',
      scanAnother: 'Scan another plant',
      unclearLead: 'Photo appears unclear for reliable screening:',
      unclearFallback:
        'Try taking a brighter, closer photo of 1–2 leaves in natural daylight.',
      checkedPrefix: 'Scanned:',
      suspectedPlant: 'Suspected plant type:',
      possibleDiagnosis: 'Possible diagnosis',
      confidenceLabel: 'Confidence estimate (not certain)',
      confidenceFallback:
        'Photo-based screening is an estimate only. Similar spots or yellowing can be caused by weather, insects, or watering stress rather than disease.',
      alternativesLabel: 'Other possibilities to keep in mind:',
      symptomsTitle: 'Visible signs to double-check in person',
      treatmentEyebrow: 'General Guidance',
      treatmentTitle: 'Practical treatment recommendations for this possible diagnosis',
      treatmentSubtitle:
        'Start with low-risk physical care before considering any garden sprays. No product can guarantee a cure, and safe choices depend on your exact plant and local rules.',
      tailorHeading: 'What plant is this, and where are you growing it?',
      plantTypeLabel: 'Plant type or variety',
      plantTypePlaceholder: 'e.g., Roma tomato, rose bush, indoor basil',
      locationLabel: 'Location / climate or region',
      locationPlaceholder: 'e.g., Bengaluru, Karnataka, humid coastal',
      growingOptions: [
        { id: 'edible', label: 'Edible crop (vegetable / herb / fruit)' },
        { id: 'ornamental', label: 'Ornamental flower / shrub' },
        { id: 'indoor', label: 'Indoor houseplant' },
      ],
      immediateTitle: '1. Immediate steps',
      immediateIntro: 'First actions to limit spread while you monitor the plant:',
      lowRiskTitle: '2. Low-risk treatment options first',
      lowRiskIntro: 'Watering, airflow, and sanitation steps that help plants recover naturally:',
      productsTitle: '3. If a fungicide or garden treatment may be appropriate',
      productsIntro:
        'If symptoms continue spreading after improving airflow and watering, gardeners often look into the active ingredient categories below (general guidance only—no dosages are provided here):',
      productsCompliance:
        'Always read and follow the exact product label for mixing rates, approved plant types, timing, and local regulations—never guess dosages.',
      noSprayNote:
        'No fungicide or pesticide is recommended for this healthy-looking sample. Routine watering, airflow, and regular leaf checks are the safest approach.',
      safetyTitle: '4. Safety guidance for people, pets, pollinators & edible crops',
      safetyLabels: {
        people: 'People',
        pets: 'Pets',
        pollinators: 'Pollinators',
        edibleCrops: 'Edible crops',
      },
      preventionTitle: '5. Prevention steps to reduce future outbreaks',
      kaggleTitle: (crop, disease) => `Synced Kaggle dataset reference (${crop} · ${disease})`,
      kaggleIntroPrefix: 'Cross-checked against',
      kaggleAffectedPart: 'Affected part:',
      kaggleLabels: {
        symptoms: 'Dataset symptoms',
        bio: 'Biological / low-risk control',
        chemical: 'Control category (verify label)',
        prevention: 'Prevention reference',
      },
      expertTitle: 'When to consult a local plant specialist',
    },
    assistant: {
      eyebrow: 'Voice & Text Assistant',
      title: 'Ask PlantCare AI aloud or by text',
      subtitle:
        'Tap “Talk to PlantCare” to ask a question with your voice, review or edit the recognized words, and hear cautious, practical guidance read aloud.',
      contextScan: (plant, disease) => `Using scan: ${plant} · ${disease}`,
      contextNone: 'General plant-care mode (no leaf scan yet)',
      autoSpeakOn: 'Spoken replies: On',
      autoSpeakOff: 'Spoken replies: Off',
      speechUnsupported:
        'Speech-to-text microphone input is not supported in this browser. You can still type your questions below and listen to spoken replies where supported.',
      ttsLangUnavailable:
        'Your browser does not have a Kannada spoken voice installed, so answers will be shown clearly on screen (typed and voice input still work).',
      talkBtn: 'Talk to PlantCare',
      stopListeningBtn: 'Stop listening',
      listeningStatus:
        'Listening now... speak naturally, then review or edit your words below.',
      idleSupported: 'Tap "Talk to PlantCare" to speak, or type a question below.',
      idleTypedOnly: 'Type your plant-care question below.',
      micStartFailed:
        'Could not start microphone listening right now. You can still type your question below.',
      reviewLabel: 'Review or edit your question',
      placeholderScan: 'e.g., "What is wrong with this leaf?" or "How should I treat it safely?"',
      placeholderGeneral:
        'e.g., "How do I prevent powdery mildew?" or "Why are lower leaves yellowing?"',
      editHint: 'You can always edit voice transcripts before submitting.',
      clearBtn: 'Clear',
      askBtn: 'Ask PlantCare',
      thinkingBtn: 'Thinking...',
      tryAsking: 'Try asking:',
      scanPrompts: [
        'What is wrong with this leaf?',
        'How should I treat it?',
        'Is this safe for pets and bees?',
        'How do I prevent this from returning?',
      ],
      generalPrompts: [
        'How do I prevent powdery mildew?',
        'Why do lower tomato leaves turn yellow?',
        'How should I water plants to avoid leaf disease?',
      ],
      loadingText: 'Preparing cautious plant-care guidance...',
      retryBtn: 'Retry',
      ttsSpeaking: 'Speaking latest response...',
      ttsPaused: 'Speech paused',
      ttsReady: 'Voice playback ready',
      replayBtn: 'Replay',
      pauseBtn: 'Pause',
      resumeBtn: 'Resume',
      stopTtsBtn: 'Stop',
      youLabel: 'You',
      botLabel: 'PlantCare AI',
      listenBtn: 'Listen',
      speakingBtn: 'Speaking',
    },
    howItWorks: {
      eyebrow: 'How it works',
      title: 'From leaf photo to clear next steps in three simple steps',
      subtitle: 'Designed for busy home gardeners and growers—no plant-science jargon required.',
      stepPrefix: 'Step',
      steps: [
        {
          number: '01',
          title: 'Take or upload a photo of a plant leaf',
          description:
            'Snap a sharp close-up in natural daylight showing the affected leaf surface, then drag it in or select it from your device.',
          tip: 'Best results: focus on 1–2 leaves without harsh shadows.',
        },
        {
          number: '02',
          title: 'AI checks for visible signs of disease',
          description:
            'The screening tool scans leaf color, spot shapes, yellowing halos, and powdery surface patches to flag patterns worth noting.',
          tip: 'Checks common fungal, bacterial, and care-stress cues.',
        },
        {
          number: '03',
          title: 'Review possible results and recommended next steps',
          description:
            'Get an easy-to-read summary with estimated confidence, visible symptoms to verify in person, and practical care actions.',
          tip: 'Always paired with a reminder when expert help is wise.',
        },
      ],
    },
    learn: {
      eyebrow: 'Learn & prevent',
      title: 'Everyday habits for healthier plants',
      subtitle:
        'Most common garden leaf diseases start with excess moisture or crowded foliage. A few small routines prevent most outbreaks before they begin.',
      tryThis: 'Try this:',
      tips: [
        {
          id: 'watering',
          title: 'Water the soil, not the leaves',
          summary:
            'Splashy overhead watering keeps foliage damp for hours, which helps fungal spores sprout and spread between nearby plants.',
          action: 'Water early in the morning at the base of the stem so excess moisture dries quickly.',
          icon: 'droplets',
        },
        {
          id: 'airflow',
          title: 'Give plants room to breathe',
          summary:
            'Crowded stems trap humidity around lower leaves. Good spacing and light pruning keep air moving naturally.',
          action: 'Trim crowded inner shoots and leave recommended spacing between beds or pots.',
          icon: 'wind',
        },
        {
          id: 'inspect',
          title: 'Check leaves twice a week',
          summary:
            'Early spots and tiny pests often start on the undersides of older lower leaves days before the whole plant looks stressed.',
          action: 'Flip a few lower leaves when you water and remove damaged leaves promptly.',
          icon: 'search',
        },
      ],
      diseasesTitle: 'Common leaf issues to recognize',
      diseasesSubtitle:
        'Quick visual reference cards for beginners—compare spots, coatings, and growth habits side by side.',
      seenOn: 'Often seen on:',
      lookFor: 'What to look for',
      firstStep: 'First gentle step',
      diseases: [
        {
          id: 'powdery-mildew',
          name: 'Powdery Mildew',
          category: 'Fungal',
          plants: 'Squash, cucumbers, roses, zinnias',
          signs: 'White or pale gray flour-like patches dusting the upper leaf surface and stems.',
          nextStep: 'Improve airflow, avoid overhead watering, and prune heavily coated leaves.',
          riskNote: 'Common in warm days with cool, humid nights.',
        },
        {
          id: 'early-blight',
          name: 'Early Blight',
          category: 'Fungal',
          plants: 'Tomatoes, potatoes, peppers',
          signs:
            'Dark brown spots with faint target-like rings and yellow halos, starting on older lower leaves.',
          nextStep:
            'Snip off affected lower leaves, mulch bare soil to stop splashback, and rotate crops next season.',
          riskNote: 'Spreads quickly after rain splash or wet foliage.',
        },
        {
          id: 'leaf-spot',
          name: 'Leaf Spot',
          category: 'Fungal / Bacterial',
          plants: 'Leafy greens, strawberries, fruit trees',
          signs:
            'Small round or irregular tan, brown, or black spots that may merge as the leaf ages.',
          nextStep:
            'Clear fallen debris around the plant base and disinfect pruners between plants.',
          riskNote: 'Look-alikes include sunscald and fertilizer burn.',
        },
        {
          id: 'root-stress',
          name: 'Overwatering & Root Stress',
          category: 'Care / Environment',
          plants: 'Potted herbs, houseplants, seedlings',
          signs:
            'Soft yellowing lower leaves, drooping even when soil feels soggy, and mushy dark roots.',
          nextStep:
            'Check pot drainage holes and let the top inch of soil dry before watering again.',
          riskNote: 'Not infectious, though stressed roots invite secondary rot.',
        },
      ],
      kaggleBadge: (records, crops) =>
        `Synced Kaggle Crop-Disease Reference (${records} profiles · ${crops} crops)`,
      kbTitle: 'Search the Kaggle plant disease library',
      kbSubtitle:
        'Look up crops, symptoms, and low-risk controls directly from the downloaded Kaggle datasets.',
      kbSearchPlaceholder: 'Search e.g. Tomato, Rice, Blight, Rust...',
      kbSymptoms: 'Symptoms:',
      kbBio: 'Low-risk / Bio:',
      kbPrevention: 'Prevention:',
      kbEmpty: (q) => `No matching records found for “${q}”. Try another crop or symptom keyword.`,
    },
    footer: {
      tagline:
        'Calm, beginner-friendly leaf screening and garden care guidance for home growers and small farms.',
      disclaimer:
        'Educational & informational screening only. Always confirm serious crop or garden diseases with a local agricultural extension office or certified plant specialist.',
    },
  },

  kn: {
    common: {
      skipLink: 'ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ತೆರಳಿ',
    },
    nav: {
      scanner: 'ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್',
      voiceAssistant: 'ಧ್ವನಿ ಸಹಾಯಕ',
      howItWorks: 'ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ',
      learn: 'ಕಲಿಯಿರಿ',
      cta: 'ಸಸ್ಯವನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      openMenu: 'ನ್ಯಾವಿಗೇಷನ್ ಮೆನು ತೆರೆಯಿರಿ',
      closeMenu: 'ನ್ಯಾವಿಗೇಷನ್ ಮೆನು ಮುಚ್ಚಿರಿ',
      languageLabel: 'ಭಾಷೆಯ ಆಯ್ಕೆ',
    },
    hero: {
      eyebrow: 'AI ಆಧಾರಿತ ಎಲೆ ತಪಾಸಣೆ',
      title: 'ಸಸ್ಯ ರೋಗಗಳನ್ನು ಬೇಗನೇ ಗುರುತಿಸಿ. ವಿಶ್ವಾಸದಿಂದ ಬೆಳೆಸಿ.',
      description:
        'PlantCare AI ನಿಮ್ಮ ಸಸ್ಯದ ಎಲೆಗಳ ಹತ್ತಿರದ ಫೋಟೋಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಚುಕ್ಕೆಗಳು, ಒತ್ತಡ ಅಥವಾ ಬೂಷ್ಟು ಲಕ್ಷಣಗಳನ್ನು ಗುರುತಿಸುತ್ತದೆ—ತೋಟಗಾರರು ಮತ್ತು ರೈತರಿಗೆ ರೋಗ ಹರಡುವ ಮುನ್ನವೇ ಸರಳ ಮತ್ತು ಸುರಕ್ಷಿತ ಮುಂದಿನ ಕ್ರಮಗಳನ್ನು ತಿಳಿಸುತ್ತದೆ.',
      primaryBtn: 'ಸಸ್ಯವನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      secondaryBtn: 'ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ',
      highlights: [
        'ಲೈವ್ ಕ್ಯಾಮೆರಾ ಸ್ಕ್ಯಾನ್ ಅಥವಾ ಫೋಟೋ ಅಪ್‌ಲೋಡ್',
        'ಸರಳ ಭಾಷೆಯಲ್ಲಿ ಆರೈಕೆ ಮಾರ್ಗದರ್ಶನ',
        'ಅಂದಾಜು ಮಾಹಿತಿ ಮಾತ್ರ, ಅತಿಯಾದ ಖಚಿತತೆ ಇಲ್ಲ',
      ],
      imageAlt: 'ಮುಂಜಾನೆಯ ಬೆಳಕಿನಲ್ಲಿ ತಾಜಾ ಹಸಿರು ಟೊಮೇಟೊ ಮತ್ತು ತುಳಸಿ ಎಲೆಗಳು',
      floatingTitle: 'ದೃಶ್ಯ ಎಲೆ ತಪಾಸಣೆ',
      floatingSubtitle: 'ಬಣ್ಣ, ಚುಕ್ಕೆಗಳು ಮತ್ತು ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ಪರಿಶೀಲನೆ',
    },
    scanner: {
      eyebrow: 'ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್',
      title: 'ಸಸ್ಯವನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      subtitle:
        'ಮಾರ್ಗದರ್ಶಿ ಚೌಕಟ್ಟಿನೊಳಗೆ ಎಲೆಯನ್ನು ಲೈವ್ ಆಗಿ ಸ್ಕ್ಯಾನ್ ಮಾಡಲು ಕ್ಯಾಮೆರಾ ತೆರೆಯಿರಿ ಅಥವಾ ನಿಮ್ಮ ಸಾಧನದಿಂದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. ವಿಶ್ಲೇಷಿಸುವ ಮೊದಲು ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಿ.',
      readyLocalPrefix: 'ಸ್ಥಳೀಯ Kaggle ML ಸಿದ್ಧವಾಗಿದೆ:',
      readyCloudPrefix: 'AI ವಿಶ್ಲೇಷಣೆ ಸಿದ್ಧವಾಗಿದೆ:',
      connectedTo: 'ಸಂಪರ್ಕಿತ ಮಾದರಿ:',
      viaServerApi: 'ಸುರಕ್ಷಿತ ಸರ್ವರ್ API ಮೂಲಕ.',
      kaggleGrounded: (stats) =>
        `Kaggle ಉಲ್ಲೇಖ ಜೋಡಿಸಲಾಗಿದೆ: ${stats.cropCount} ಬೆಳೆಗಳ ${stats.diseaseRecordCount} ರೋಗ ವಿವರಗಳು (${stats.plantVillageClassCount} PlantVillage ವರ್ಗಗಳು).`,
      serverUnreachableTitle: 'ಬ್ಯಾಕ್‌ಎಂಡ್ ಸರ್ವರ್ ಸಂಪರ್ಕದಲ್ಲಿಲ್ಲ:',
      serverUnreachableBody:
        'ಎಲೆ ಫೋಟೋಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಲು ದಯವಿಟ್ಟು npm run dev ಮೂಲಕ ಸರ್ವರ್ ಪ್ರಾರಂಭಿಸಿ.',
      visionKeyNeededTitle: 'Vision AI ಕೀ ಅಗತ್ಯವಿದೆ:',
      visionKeyNeededBody:
        'Kaggle ಡೇಟಾಸೆಟ್ ಸಿದ್ಧವಾಗಿದೆ, ಆದರೆ ಲೈವ್ ಫೋಟೋ ವಿಶ್ಲೇಷಣೆಗೆ .env ನಲ್ಲಿ OPENAI_API_KEY (ಅಥವಾ GEMINI_API_KEY) ಬೇಕಾಗುತ್ತದೆ.',
      cameraBadge: 'ಲೈವ್ ಎಲೆ ಸ್ಕ್ಯಾನರ್',
      cameraTitle: 'ಕ್ಯಾಮೆರಾ ಮೂಲಕ ಲೈವ್ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      cameraCopy:
        'ನೀವು ಕೆಳಗಿನ ಬಟನ್ ಒತ್ತಿದಾಗ ಮಾತ್ರ ಕ್ಯಾಮೆರಾ ಅನುಮತಿ ಕೇಳಲಾಗುತ್ತದೆ. ಎಲೆಯನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಚೌಕಟ್ಟಿನ ಮಧ್ಯದಲ್ಲಿ ಇರಿಸಿ.',
      openCamera: 'ಕ್ಯಾಮೆರಾ ತೆರೆಯಿರಿ',
      uploadTitle: 'ಅಥವಾ ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
      uploadDragging: 'ನಿಮ್ಮ ಎಲೆಯ ಫೋಟೋವನ್ನು ಇಲ್ಲಿ ಬಿಡಿ',
      uploadCopy:
        'ಫೋಟೋವನ್ನು ಇಲ್ಲಿ ಎಳೆದು ಬಿಡಿ ಅಥವಾ ಗ್ಯಾಲರಿಯಿಂದ ಆಯ್ಕೆಮಾಡಿ. 10 MB ವರೆಗೆ JPG, PNG ಮತ್ತು WEBP ಫೈಲ್‌ಗಳು ಸ್ವೀಕಾರಾರ್ಹ.',
      chooseImage: 'ಚಿತ್ರ ಆಯ್ಕೆಮಾಡಿ',
      startingCamera: 'ಕ್ಯಾಮೆರಾ ಪ್ರಾರಂಭವಾಗುತ್ತಿದೆ...',
      guideTop: 'ಚೌಕಟ್ಟಿನೊಳಗೆ 1–2 ಎಲೆಗಳನ್ನು ಸರಿಯಾಗಿ ಇರಿಸಿ',
      guideBottom: 'ಸಹಜ ಹಗಲು ಬೆಳಕು ಉತ್ತಮ · ಕದಲದಂತೆ ಹಿಡಿಯಿರಿ',
      capturePhoto: 'ಫೋಟೋ ತೆಗೆಯಿರಿ',
      switchCamera: 'ಕ್ಯಾಮೆರಾ ಬದಲಿಸಿ',
      uploadInstead: 'ಬದಲಿಗೆ ಚಿತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
      close: 'ಮುಚ್ಚಿರಿ',
      badgeCamera: 'ತೆಗೆದ ಫೋಟೋ',
      badgeSample: 'ಮಾದರಿ ಎಲೆ',
      badgeUpload: 'ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಫೋಟೋ',
      readyHint: 'ವಿಶ್ಲೇಷಣೆಗೆ ಸಿದ್ಧವಾಗಿದೆ',
      analyzingPill: 'PlantCare AI ವಿಶ್ಲೇಷಿಸುತ್ತಿದೆ...',
      analyzingTitle: 'ಎಲೆಯ ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...',
      loadingMessages: [
        'ಎಲೆಯ ಫೋಟೋವನ್ನು ಸುರಕ್ಷಿತವಾಗಿ PlantCare AI ಸರ್ವರ್‌ಗೆ ಕಳುಹಿಸಲಾಗುತ್ತಿದೆ...',
        'ಎಲೆಯ ಬಣ್ಣ, ಚುಕ್ಕೆಗಳು ಮತ್ತು ಮೇಲ್ಮೈ ಲಕ್ಷಣಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...',
        'ಸಂಭಾವ್ಯ ರೋಗ ಲಕ್ಷಣಗಳು ಮತ್ತು ಆರೈಕೆ ಸಲಹೆಗಳನ್ನು ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ...',
      ],
      submetaReady: 'ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಿ, ನಂತರ “ವಿಶ್ಲೇಷಿಸಿ” ಒತ್ತಿರಿ',
      analyzeBtn: 'ವಿಶ್ಲೇಷಿಸಿ',
      analyzingBtn: 'ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...',
      retakeBtn: 'ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ',
      useCameraBtn: 'ಕ್ಯಾಮೆರಾ ಬಳಸಿ',
      chooseAnotherBtn: 'ಬೇರೆ ಚಿತ್ರ ಆಯ್ಕೆಮಾಡಿ',
      uploadInsteadSmall: 'ಬದಲಿಗೆ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
      removeBtn: 'ತೆಗೆದುಹಾಕಿ',
      devDemoBtn: 'ಡೆಮೋ ಫಲಿತಾಂಶ ನೋಡಿ (ಡೆವ್ ಪರ್ಯಾಯ)',
      cameraAlertTitle: 'ಕ್ಯಾಮೆರಾ ಲಭ್ಯವಿಲ್ಲ',
      cameraUnsupported:
        'ಈ ಬ್ರೌಸರ್ ಅಥವಾ ಸಾಧನದಲ್ಲಿ ಲೈವ್ ಕ್ಯಾಮೆರಾ ಲಭ್ಯವಿಲ್ಲ. ಬದಲಿಗೆ ನಿಮ್ಮ ಸಾಧನದಿಂದ ಎಲೆಯ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು.',
      cameraWarmupError:
        'ಕ್ಯಾಮೆರಾ ಚಿತ್ರ ಇನ್ನೂ ಸಿದ್ಧವಾಗುತ್ತಿದೆ. ಸ್ವಲ್ಪ ಕ್ಷಣ ಕಾದು ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ ಅಥವಾ ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.',
      cameraCaptureError: 'ಕ್ಯಾಮೆರಾದಿಂದ ಫೋಟೋ ಸೆರೆಹಿಡಿಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.',
      uploadPhotoInstead: 'ಬದಲಿಗೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
      tryCameraAgain: 'ಮತ್ತೆ ಕ್ಯಾಮೆರಾ ಪ್ರಯತ್ನಿಸಿ',
      errorTitleConfig: 'ನೈಜ AI ವಿಶ್ಲೇಷಣೆ ಲಭ್ಯವಿಲ್ಲ',
      errorTitleGeneral: 'ಸಸ್ಯ ವಿಶ್ಲೇಷಣೆ ಪೂರ್ಣಗೊಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ',
      retryAnalysis: 'ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ',
      sampleStripLabel: 'ಹತ್ತಿರ ಎಲೆ ಇಲ್ಲವೇ? ಮಾದರಿ ಎಲೆಯ ಫೋಟೋ ಪರೀಕ್ಷಿಸಿ:',
      samples: {
        'early-blight': { label: 'ಟೊಮೇಟೊ ಎಲೆ', hint: 'ಕಂದು ಉಂಗುರ ಚುಕ್ಕೆ' },
        'powdery-mildew': { label: 'ಕುಂಬಳ ಎಲೆ', hint: 'ಬಿಳಿ ಪುಡಿ ಮಚ್ಚೆ' },
        healthy: { label: 'ತೋಟದ ಎಲೆ', hint: 'ಆರೋಗ್ಯಕರ ನೋಟ' },
      },
    },
    results: {
      demoBadge: 'ಡೆಮೋ ಫಲಿತಾಂಶ — ಇದು ನೈಜ AI ರೋಗನಿರ್ಣಯವಲ್ಲ',
      aiBadgePrefix: 'AI ತಪಾಸಣೆ',
      dbBadge: 'ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ — ಪ್ರಮಾಣೀಕೃತ ಚಿಕಿತ್ಸಾ ಡೇಟಾಬೇಸ್ ಅಲ್ಲ',
      askByVoice: 'ಧ್ವನಿಯ ಮೂಲಕ ಕೇಳಿ',
      scanAnother: 'ಮತ್ತೊಂದು ಸಸ್ಯ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ',
      unclearLead: 'ನಂಬಲರ್ಹ ಪರಿಶೀಲನೆಗೆ ಈ ಫೋಟೋ ಸ್ಪಷ್ಟವಾಗಿಲ್ಲ:',
      unclearFallback:
        'ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳ ಹೆಚ್ಚು ಸ್ಪಷ್ಟವಾದ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ತೆಗೆಯಿರಿ.',
      checkedPrefix: 'ಪರಿಶೀಲಿಸಿದ ಫೈಲ್:',
      suspectedPlant: 'ಅಂದಾಜು ಸಸ್ಯದ ವಿಧ:',
      possibleDiagnosis: 'ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯ (Possible diagnosis)',
      confidenceLabel: 'ವಿಶ್ವಾಸ ಅಂದಾಜು (ಖಚಿತವಲ್ಲ)',
      confidenceFallback:
        'ಫೋಟೋ ಆಧಾರಿತ ಪರಿಶೀಲನೆ ಕೇವಲ ಅಂದಾಜು ಮಾತ್ರ. ಹವಾಮಾನ, ಕೀಟಗಳು ಅಥವಾ ನೀರಿನ ಒತ್ತಡವೂ ಇದೇ ರೀತಿಯ ಚುಕ್ಕೆಗಳನ್ನು ಉಂಟುಮಾಡಬಹುದು.',
      alternativesLabel: 'ಗಮನದಲ್ಲಿಡಬೇಕಾದ ಇತರ ಸಾಧ್ಯತೆಗಳು:',
      symptomsTitle: 'ನೇರವಾಗಿ ಎಲೆಯಲ್ಲಿ ಗಮನಿಸಬೇಕಾದ ಲಕ್ಷಣಗಳು',
      treatmentEyebrow: 'ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ',
      treatmentTitle: 'ಈ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯಕ್ಕೆ ಪ್ರಾಯೋಗಿಕ ಆರೈಕೆ ಸಲಹೆಗಳು',
      treatmentSubtitle:
        'ಯಾವುದೇ ಔಷಧಿ ಸಿಂಪಡಿಸುವ ಮೊದಲು ಕಡಿಮೆ-ಅಪಾಯದ ನೈಸರ್ಗಿಕ ಕ್ರಮಗಳಿಂದ ಪ್ರಾರಂಭಿಸಿ. ಯಾವುದೇ ಉತ್ಪನ್ನ ಸಂಪೂರ್ಣ ಗುಣಪಡಿಸುವ ಖಾತರಿ ನೀಡುವುದಿಲ್ಲ; ಸುರಕ್ಷಿತ ಆಯ್ಕೆಗಳು ನಿಮ್ಮ ಬೆಳೆ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತವೆ.',
      tailorHeading: 'ಇದು ಯಾವ ಸಸ್ಯ, ಮತ್ತು ನೀವು ಎಲ್ಲಿ ಬೆಳೆಸುತ್ತಿದ್ದೀರಿ?',
      plantTypeLabel: 'ಸಸ್ಯದ ವಿಧ ಅಥವಾ ತಳಿ',
      plantTypePlaceholder: 'ಉದಾ: ನಾಟಿ ಟೊಮೇಟೊ, ಗುಲಾಬಿ, ಮನೆಯ ತುಳಸಿ',
      locationLabel: 'ಸ್ಥಳ / ಹವಾಮಾನ ಅಥವಾ ಪ್ರದೇಶ',
      locationPlaceholder: 'ಉದಾ: ಬೆಂಗಳೂರು, ಮಲೆನಾಡು, ಕರಾವಳಿ ಕರ್ನಾಟಕ',
      growingOptions: [
        { id: 'edible', label: 'ಆಹಾರ ಬೆಳೆ (ತರಕಾರಿ / ಸೊಪ್ಪು / ಹಣ್ಣು)' },
        { id: 'ornamental', label: 'ಅಲಂಕಾರಿಕ ಹೂವು / ಪೊದೆ' },
        { id: 'indoor', label: 'ಒಳಾಂಗಣ ಕುಂಡದ ಸಸ್ಯ' },
      ],
      immediateTitle: '1. ತಕ್ಷಣದ ಕ್ರಮಗಳು',
      immediateIntro: 'ರೋಗ ಹರಡುವುದನ್ನು ತಡೆಯಲು ಇಂದೇ ತೆಗೆದುಕೊಳ್ಳಬಹುದಾದ ಮೊದಲ ಹೆಜ್ಜೆಗಳು:',
      lowRiskTitle: '2. ಮೊದಲು ಕಡಿಮೆ-ಅಪಾಯದ ಕ್ರಮಗಳು',
      lowRiskIntro: 'ಸಸ್ಯ ನೈಸರ್ಗಿಕವಾಗಿ ಚೇತರಿಸಿಕೊಳ್ಳಲು ನೀರು, ಗಾಳಿ ಸಂಚಾರ ಮತ್ತು ಸ್ವಚ್ಛತಾ ಕ್ರಮಗಳು:',
      productsTitle: '3. ಶಿಲೀಂಧ್ರನಾಶಕ ಅಥವಾ ತೋಟದ ಚಿಕಿತ್ಸೆ ಅಗತ್ಯವಾದರೆ',
      productsIntro:
        'ಗಾಳಿ ಸಂಚಾರ ಮತ್ತು ನೀರಿನ ಕ್ರಮಗಳನ್ನು ಸುಧಾರಿಸಿದ ನಂತರವೂ ಲಕ್ಷಣಗಳು ಹೆಚ್ಚುತ್ತಿದ್ದರೆ, ಕೆಳಗಿನ ಸಕ್ರಿಯ ಘಟಕ ವರ್ಗಗಳನ್ನು ಪರಿಶೀಲಿಸಬಹುದು (ಸಾಮಾನ್ಯ ಮಾಹಿತಿ ಮಾತ್ರ—ಇಲ್ಲಿ ಪ್ರಮಾಣ/ಡೋಸೇಜ್ ನೀಡಲಾಗುವುದಿಲ್ಲ):',
      productsCompliance:
        'ಮಿಶ್ರಣ ಪ್ರಮಾಣ, ಅನುಮೋದಿತ ಸಸ್ಯಗಳು, ಸಮಯ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳಿಗಾಗಿ ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಅನ್ನು ತಪ್ಪದೇ ಓದಿ ಮತ್ತು ಅನುಸರಿಸಿ—ಅಂದಾಜಿನಿಂದ ಪ್ರಮಾಣ ಹಾಕಬೇಡಿ.',
      noSprayNote:
        'ಈ ಆರೋಗ್ಯಕರವಾಗಿ ಕಾಣುವ ಮಾದರಿಗೆ ಯಾವುದೇ ಶಿಲೀಂಧ್ರನಾಶಕ ಅಥವಾ ಕೀಟನಾಶಕ ಅಗತ್ಯವಿಲ್ಲ. ನಿಯಮಿತ ನೀರು, ಗಾಳಿ ಮತ್ತು ಎಲೆ ಪರಿಶೀಲನೆ ಸಾಕು.',
      safetyTitle: '4. ಜನರು, ಸಾಕುಪ್ರಾಣಿಗಳು, ಪರಾಗಸ್ಪರ್ಶಕಗಳು ಮತ್ತು ಆಹಾರ ಬೆಳೆಗಳ ಸುರಕ್ಷತಾ ಸಲಹೆ',
      safetyLabels: {
        people: 'ಜನರು',
        pets: 'ಸಾಕುಪ್ರಾಣಿಗಳು',
        pollinators: 'ಜೇನುನೊಣಗಳು / ಪರಾಗಸ್ಪರ್ಶಕಗಳು',
        edibleCrops: 'ಆಹಾರ ಬೆಳೆಗಳು',
      },
      preventionTitle: '5. ಮುಂದೆ ರೋಗ ಮರುಕಳಿಸದಂತೆ ತಡೆಗಟ್ಟುವ ಕ್ರಮಗಳು',
      kaggleTitle: (crop, disease) => `Kaggle ಡೇಟಾಸೆಟ್ ಉಲ್ಲೇಖ (${crop} · ${disease})`,
      kaggleIntroPrefix: 'ಪರಿಶೀಲಿಸಿದ ಮೂಲ:',
      kaggleAffectedPart: 'ಬಾಧಿತ ಭಾಗ:',
      kaggleLabels: {
        symptoms: 'ಡೇಟಾಸೆಟ್ ಲಕ್ಷಣಗಳು',
        bio: 'ಜೈವಿಕ / ಕಡಿಮೆ-ಅಪಾಯದ ನಿಯಂತ್ರಣ',
        chemical: 'ನಿಯಂತ್ರಣ ವರ್ಗ (ಲೇಬಲ್ ಪರಿಶೀಲಿಸಿ)',
        prevention: 'ತಡೆಗಟ್ಟುವಿಕೆ ಉಲ್ಲೇಖ',
      },
      expertTitle: 'ಸ್ಥಳೀಯ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಯಾವಾಗ ಸಂಪರ್ಕಿಸಬೇಕು',
    },
    assistant: {
      eyebrow: 'ಧ್ವನಿ ಮತ್ತು ಪಠ್ಯ ಸಹಾಯಕ',
      title: 'PlantCare AI ಗೆ ಧ್ವನಿ ಅಥವಾ ಟೈಪ್ ಮೂಲಕ ಕೇಳಿ',
      subtitle:
        'ನಿಮ್ಮ ಧ್ವನಿಯಲ್ಲಿ ಪ್ರಶ್ನೆ ಕೇಳಲು “ಪ್ಲಾಂಟ್‌ಕೇರ್‌ನೊಂದಿಗೆ ಮಾತನಾಡಿ” ಒತ್ತಿರಿ, ಗುರುತಿಸಲಾದ ಪದಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಅಥವಾ ತಿದ್ದಿರಿ, ಮತ್ತು ಸರಳ ಸುರಕ್ಷಿತ ಉತ್ತರವನ್ನು ಕೇಳಿರಿ.',
      contextScan: (plant, disease) => `ಪ್ರಸ್ತುತ ಸ್ಕ್ಯಾನ್ ಬಳಸಲಾಗುತ್ತಿದೆ: ${plant} · ${disease}`,
      contextNone: 'ಸಾಮಾನ್ಯ ಸಸ್ಯ ಆರೈಕೆ ಮೋಡ್ (ಇನ್ನೂ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿಲ್ಲ)',
      autoSpeakOn: 'ಧ್ವನಿ ಉತ್ತರ: ಆನ್',
      autoSpeakOff: 'ಧ್ವನಿ ಉತ್ತರ: ಆಫ್',
      speechUnsupported:
        'ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಧ್ವನಿಯಿಂದ ಪಠ್ಯ (Speech-to-text) ಬೆಂಬಲ ಲಭ್ಯವಿಲ್ಲ. ನೀವು ಕೆಳಗೆ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಬಹುದು ಮತ್ತು ಬೆಂಬಲಿತ ಸಾಧನಗಳಲ್ಲಿ ಧ್ವನಿ ಉತ್ತರವನ್ನು ಕೇಳಬಹುದು.',
      ttsLangUnavailable:
        'ನಿಮ್ಮ ಸಾಧನದಲ್ಲಿ ಕನ್ನಡ ಧ್ವನಿ (Text-to-Speech) ಲಭ್ಯವಿಲ್ಲದ ಕಾರಣ ಉತ್ತರವನ್ನು ಪರದೆಯ ಮೇಲೆ ಸ್ಪಷ್ಟವಾಗಿ ತೋರಿಸಲಾಗುತ್ತದೆ (ಟೈಪ್ ಮತ್ತು ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಕಾರ್ಯನಿರ್ವಹಿಸುತ್ತವೆ).',
      talkBtn: 'ಪ್ಲಾಂಟ್‌ಕೇರ್‌ನೊಂದಿಗೆ ಮಾತನಾಡಿ',
      stopListeningBtn: 'ಕೇಳುವುದನ್ನು ನಿಲ್ಲಿಸಿ',
      listeningStatus:
        'ಈಗ ಕೇಳುತ್ತಿದೆ... ಸಹಜವಾಗಿ ಮಾತನಾಡಿ, ನಂತರ ಕೆಳಗಿರುವ ಪದಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಅಥವಾ ತಿದ್ದಿರಿ.',
      idleSupported: 'ಮಾತನಾಡಲು “ಪ್ಲಾಂಟ್‌ಕೇರ್‌ನೊಂದಿಗೆ ಮಾತನಾಡಿ” ಒತ್ತಿರಿ ಅಥವಾ ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.',
      idleTypedOnly: 'ನಿಮ್ಮ ಸಸ್ಯ ಆರೈಕೆ ಪ್ರಶ್ನೆಯನ್ನು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.',
      micStartFailed:
        'ಈಗ ಮೈಕ್ರೊಫೋನ್ ಪ್ರಾರಂಭಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ನೀವು ಕೆಳಗೆ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಬಹುದು.',
      reviewLabel: 'ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಪರಿಶೀಲಿಸಿ ಅಥವಾ ತಿದ್ದಿರಿ',
      placeholderScan: 'ಉದಾ: "ಈ ಎಲೆಗೆ ಏನಾಗಿದೆ?" ಅಥವಾ "ಇದಕ್ಕೆ ಹೇಗೆ ಚಿಕಿತ್ಸೆ ನೀಡಬೇಕು?"',
      placeholderGeneral:
        'ಉದಾ: "ಬೂದಿ ರೋಗವನ್ನು ಹೇಗೆ ತಡೆಯುವುದು?" ಅಥವಾ "ಕೆಳಗಿನ ಎಲೆಗಳು ಏಕೆ ಹಳದಿಯಾಗುತ್ತಿವೆ?"',
      editHint: 'ಕಳುಹಿಸುವ ಮೊದಲು ಧ್ವನಿಯಿಂದ ಬಂದ ಪಠ್ಯವನ್ನು ನೀವು ಯಾವಾಗ ಬೇಕಾದರೂ ತಿದ್ದಬಹುದು.',
      clearBtn: 'ತೆರವುಗೊಳಿಸಿ',
      askBtn: 'PlantCare ಕೇಳಿ',
      thinkingBtn: 'ಆಲೋಚಿಸುತ್ತಿದೆ...',
      tryAsking: 'ಇವುಗಳನ್ನು ಕೇಳಿ ನೋಡಿ:',
      scanPrompts: [
        'ಈ ಎಲೆಗೆ ಏನಾಗಿದೆ?',
        'ಇದಕ್ಕೆ ಹೇಗೆ ಚಿಕಿತ್ಸೆ ನೀಡಬೇಕು?',
        'ಇದು ಸಾಕುಪ್ರಾಣಿಗಳು ಮತ್ತು ಜೇನುನೊಣಗಳಿಗೆ ಸುರಕ್ಷಿತವೇ?',
        'ಇದು ಮತ್ತೆ ಬರದಂತೆ ತಡೆಯುವುದು ಹೇಗೆ?',
      ],
      generalPrompts: [
        'ಬೂದಿ ರೋಗವನ್ನು (Powdery mildew) ತಡೆಯುವುದು ಹೇಗೆ?',
        'ಟೊಮೇಟೊ ಕೆಳಗಿನ ಎಲೆಗಳು ಏಕೆ ಹಳದಿಯಾಗುತ್ತವೆ?',
        'ಎಲೆ ರೋಗ ತಪ್ಪಿಸಲು ಸಸ್ಯಗಳಿಗೆ ನೀರು ಹೇಗೆ ಹಾಕಬೇಕು?',
      ],
      loadingText: 'ಸುರಕ್ಷಿತ ಸಸ್ಯ ಆರೈಕೆ ಮಾರ್ಗದರ್ಶನವನ್ನು ಸಿದ್ಧಪಡಿಸಲಾಗುತ್ತಿದೆ...',
      retryBtn: 'ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ',
      ttsSpeaking: 'ಇತ್ತೀಚಿನ ಉತ್ತರವನ್ನು ಓದಲಾಗುತ್ತಿದೆ...',
      ttsPaused: 'ಧ್ವನಿ ವಿರಾಮದಲ್ಲಿದೆ',
      ttsReady: 'ಧ್ವನಿ ಪ್ಲೇಬ್ಯಾಕ್ ಸಿದ್ಧವಾಗಿದೆ',
      replayBtn: 'ಮತ್ತೆ ಕೇಳಿ',
      pauseBtn: 'ವಿರಾಮ',
      resumeBtn: 'ಮುಂದುವರಿಸಿ',
      stopTtsBtn: 'ನಿಲ್ಲಿಸಿ',
      youLabel: 'ನೀವು',
      botLabel: 'PlantCare AI',
      listenBtn: 'ಕೇಳಿ',
      speakingBtn: 'ಓದುತ್ತಿದೆ',
    },
    howItWorks: {
      eyebrow: 'ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ',
      title: 'ಎಲೆಯ ಫೋಟೋದಿಂದ ಸ್ಪಷ್ಟ ಮುಂದಿನ ಕ್ರಮಗಳವರೆಗೆ ಮೂರು ಸರಳ ಹಂತಗಳು',
      subtitle: 'ಮನೆ ತೋಟಗಾರರು ಮತ್ತು ರೈತರಿಗಾಗಿ—ಕ್ಲಿಷ್ಟ ತಾಂತ್ರಿಕ ಪದಗಳಿಲ್ಲದೆ ಸರಳವಾಗಿ ರೂಪಿಸಲಾಗಿದೆ.',
      stepPrefix: 'ಹಂತ',
      steps: [
        {
          number: '01',
          title: 'ಸಸ್ಯದ ಎಲೆಯ ಫೋಟೋ ತೆಗೆಯಿರಿ ಅಥವಾ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ',
          description:
            'ಬಾಧಿತ ಎಲೆಯ ಮೇಲ್ಮೈ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣುವಂತೆ ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆದು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.',
          tip: 'ಉತ್ತಮ ಫಲಿತಾಂಶಕ್ಕಾಗಿ: ಗಾಢ ನೆರಳಿಲ್ಲದೆ 1–2 ಎಲೆಗಳ ಮೇಲೆ ಗಮನಹರಿಸಿ.',
        },
        {
          number: '02',
          title: 'ರೋಗದ ದೃಶ್ಯ ಲಕ್ಷಣಗಳನ್ನು AI ಪರಿಶೀಲಿಸುತ್ತದೆ',
          description:
            'ಎಲೆಯ ಬಣ್ಣ ಬದಲಾವಣೆ, ಚುಕ್ಕೆಗಳ ಆಕಾರ, ಹಳದಿ ವಲಯ ಮತ್ತು ಬೂಷ್ಟು ಪದರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ ಗಮನಿಸಬೇಕಾದ ಲಕ್ಷಣಗಳನ್ನು ಗುರುತಿಸುತ್ತದೆ.',
          tip: 'ಸಾಮಾನ್ಯ ಶಿಲೀಂಧ್ರ, ಬ್ಯಾಕ್ಟೀರಿಯಾ ಮತ್ತು ಆರೈಕೆ ಒತ್ತಡದ ಸೂಚನೆಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        },
        {
          number: '03',
          title: 'ಸಂಭಾವ್ಯ ಫಲಿತಾಂಶ ಮತ್ತು ಮುಂದಿನ ಕ್ರಮಗಳನ್ನು ನೋಡಿ',
          description:
            'ಅಂದಾಜು ವಿಶ್ವಾಸ ಮಟ್ಟ, ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಬೇಕಾದ ಲಕ್ಷಣಗಳು ಮತ್ತು ಸುರಕ್ಷಿತ ಆರೈಕೆ ಸಲಹೆಗಳ ಸರಳ ಸಾರಾಂಶ ಪಡೆಯಿರಿ.',
          tip: 'ಗಂಭೀರ ಪ್ರಕರಣಗಳಲ್ಲಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯುವ ಸೂಚನೆಯೂ ಇರುತ್ತದೆ.',
        },
      ],
    },
    learn: {
      eyebrow: 'ಕಲಿಯಿರಿ ಮತ್ತು ತಡೆಯಿರಿ',
      title: 'ಆರೋಗ್ಯಕರ ಸಸ್ಯಗಳಿಗಾಗಿ ದಿನನಿತ್ಯದ ಉತ್ತಮ ಅಭ್ಯಾಸಗಳು',
      subtitle:
        'ಹೆಚ್ಚಿನ ಎಲೆ ರೋಗಗಳು ಅತಿಯಾದ ತೇವಾಂಶ ಅಥವಾ ಗಿಡಗಳ ನಡುವಿನ ಗಾಳಿಯ ಕೊರತೆಯಿಂದ ಪ್ರಾರಂಭವಾಗುತ್ತವೆ. ಕೆಲವು ಸರಳ ಅಭ್ಯಾಸಗಳು ಬಹುತೇಕ ಸಮಸ್ಯೆಗಳನ್ನು ತಡೆಯುತ್ತವೆ.',
      tryThis: 'ಇದನ್ನು ಪ್ರಯತ್ನಿಸಿ:',
      tips: [
        {
          id: 'watering',
          title: 'ಎಲೆಗಳ ಮೇಲಲ್ಲ, ಮಣ್ಣಿಗೆ ನೀರು ಹಾಕಿ',
          summary:
            'ಮೇಲಿನಿಂದ ನೀರು ಸಿಂಪಡಿಸುವುದರಿಂದ ಎಲೆಗಳು ಗಂಟೆಗಟ್ಟಲೆ ಒದ್ದೆಯಾಗಿರುತ್ತವೆ; ಇದು ಶಿಲೀಂಧ್ರ ಬೀಜಕಗಳು ಹರಡಲು ಕಾರಣವಾಗುತ್ತದೆ.',
          action: 'ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಗಿಡದ ಬುಡದ ಮಣ್ಣಿಗೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ.',
          icon: 'droplets',
        },
        {
          id: 'airflow',
          title: 'ಗಿಡಗಳಿಗೆ ಗಾಳಿಯಾಡುವಷ್ಟು ಅಂತರ ನೀಡಿ',
          summary:
            'ಒತ್ತೊತ್ತಾಗಿರುವ ಕೊಂಬೆಗಳು ಕೆಳಗಿನ ಎಲೆಗಳ ಸುತ್ತ ತೇವಾಂಶವನ್ನು ಹಿಡಿದಿಡುತ್ತವೆ. ಸರಿಯಾದ ಅಂತರ ಮತ್ತು ಲಘು ಕತ್ತರಿಸುವಿಕೆ ಗಾಳಿಯ ಹರಿವನ್ನು ಕಾಪಾಡುತ್ತದೆ.',
          action: 'ಒಳಗಿನ ದಟ್ಟ ಕೊಂಬೆಗಳನ್ನು ಸ್ವಲ್ಪ ಕತ್ತರಿಸಿ, ಕುಂಡಗಳ ನಡುವೆ ಅಂತರ ಬಿಡಿ.',
          icon: 'wind',
        },
        {
          id: 'inspect',
          title: 'ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ',
          summary:
            'ಆರಂಭಿಕ ಚುಕ್ಕೆಗಳು ಮತ್ತು ಸಣ್ಣ ಕೀಟಗಳು ಪೂರ್ತಿ ಗಿಡ ಬಾಡುವ ಮುನ್ನವೇ ಕೆಳಗಿನ ಹಳೆಯ ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಕಾಣಿಸಿಕೊಳ್ಳುತ್ತವೆ.',
          action: 'ನೀರು ಹಾಕುವಾಗ ಕೆಲವು ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ತಿರುಗಿಸಿ ನೋಡಿ ಮತ್ತು ಹಾನಿಗೊಳಗಾದ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ.',
          icon: 'search',
        },
      ],
      diseasesTitle: 'ಗುರುತಿಸಬಹುದಾದ ಸಾಮಾನ್ಯ ಎಲೆ ಸಮಸ್ಯೆಗಳು',
      diseasesSubtitle:
        'ಹೊಸಬರಿಗಾಗಿ ತ್ವರಿತ ದೃಶ್ಯ ಮಾರ್ಗದರ್ಶಿ—ಚುಕ್ಕೆಗಳು, ಬೂಷ್ಟು ಮತ್ತು ಬೆಳವಣಿಗೆಯ ಲಕ್ಷಣಗಳನ್ನು ಹೋಲಿಸಿ ನೋಡಿ.',
      seenOn: 'ಸಾಮಾನ್ಯವಾಗಿ ಕಾಣಿಸುವ ಬೆಳೆಗಳು:',
      lookFor: 'ಗಮನಿಸಬೇಕಾದ ಲಕ್ಷಣಗಳು',
      firstStep: 'ಮೊದಲ ಸುರಕ್ಷಿತ ಕ್ರಮ',
      diseases: [
        {
          id: 'powdery-mildew',
          name: 'ಬೂದಿ ರೋಗ (Powdery Mildew)',
          category: 'ಶಿಲೀಂಧ್ರ (Fungal)',
          plants: 'ಕುಂಬಳ, ಸೌತೆಕಾಯಿ, ಗುಲಾಬಿ, ಜಿನ್ನಿಯಾ',
          signs: 'ಎಲೆಯ ಮೇಲ್ಮೈ ಮತ್ತು ಕಾಂಡಗಳ ಮೇಲೆ ಬಿಳಿ ಅಥವಾ ಬೂದು ಬಣ್ಣದ ಹಿಟ್ಟಿನಂತಹ ಪುಡಿ ಪದರ.',
          nextStep: 'ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ, ಮೇಲಿನಿಂದ ನೀರು ಹಾಕಬೇಡಿ ಮತ್ತು ಹೆಚ್ಚು ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸಿ.',
          riskNote: 'ಬಿಸಿ ಹಗಲು ಮತ್ತು ತಂಪು ತೇವಾಂಶದ ರಾತ್ರಿಗಳಲ್ಲಿ ಸಾಮಾನ್ಯ.',
        },
        {
          id: 'early-blight',
          name: 'ಅರ್ಲಿ ಬ್ಲೈಟ್ / ಆರಂಭಿಕ ಅಂಗಮಾರಿ (Early Blight)',
          category: 'ಶಿಲೀಂಧ್ರ (Fungal)',
          plants: 'ಟೊಮೇಟೊ, ಆಲೂಗಡ್ಡೆ, ಮೆಣಸಿನಕಾಯಿ',
          signs:
            'ಕೆಳಗಿನ ಹಳೆಯ ಎಲೆಗಳ ಮೇಲೆ ವೃತ್ತಾಕಾರದ ಉಂಗುರ ಗುರುತುಗಳಿರುವ ಗಾಢ ಕಂದು ಚುಕ್ಕೆಗಳು ಮತ್ತು ಹಳದಿ ಅಂಚು.',
          nextStep:
            'ಬಾಧಿತ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸಿ ತೆಗೆಯಿರಿ, ಮಣ್ಣು ಸಿಡಿಯದಂತೆ ಮಲ್ಚ್ ಹಾಕಿ ಮತ್ತು ಮುಂದಿನ ಹಂಗಾಮಿನಲ್ಲಿ ಬೆಳೆ ಬದಲಿಸಿ.',
          riskNote: 'ಮಳೆ ಹನಿ ಸಿಡಿತ ಅಥವಾ ಒದ್ದೆ ಎಲೆಗಳಿಂದ ಬೇಗ ಹರಡುತ್ತದೆ.',
        },
        {
          id: 'leaf-spot',
          name: 'ಎಲೆ ಚುಕ್ಕೆ ರೋಗ (Leaf Spot)',
          category: 'ಶಿಲೀಂಧ್ರ / ಬ್ಯಾಕ್ಟೀರಿಯಾ',
          plants: 'ಸೊಪ್ಪುಗಳು, ಸ್ಟ್ರಾಬೆರಿ, ಹಣ್ಣಿನ ಮರಗಳು',
          signs: 'ಎಲೆಯ ಮೇಲೆ ಸಣ್ಣ ದುಂಡಾದ ಅಥವಾ ಅನಿಯಮಿತ ಕಂದು ಅಥವಾ ಕಪ್ಪು ಚುಕ್ಕೆಗಳು.',
          nextStep:
            'ಗಿಡದ ಬುಡದಲ್ಲಿ ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ ಮತ್ತು ಕತ್ತರಿಗಳನ್ನು ಪ್ರತಿ ಗಿಡದ ನಂತರ ಶುದ್ಧಗೊಳಿಸಿ.',
          riskNote: 'ಬಿಸಿಲಿನ ಸುಡುವಿಕೆ ಅಥವಾ ಗೊಬ್ಬರದ ಸುಡುವಿಕೆಯೂ ಇದೇ ರೀತಿ ಕಾಣಬಹುದು.',
        },
        {
          id: 'root-stress',
          name: 'ಅತಿಯಾದ ನೀರು ಮತ್ತು ಬೇರಿನ ಒತ್ತಡ',
          category: 'ಆರೈಕೆ / ಪರಿಸರ',
          plants: 'ಕುಂಡದ ಸೊಪ್ಪುಗಳು, ಮನೆ ಸಸಿಗಳು',
          signs: 'ಮಣ್ಣು ಒದ್ದೆಯಾಗಿದ್ದರೂ ಬಾಡಿದಂತೆ ಕಾಣುವುದು, ಕೆಳಗಿನ ಎಲೆಗಳು ಮೃದುವಾಗಿ ಹಳದಿಯಾಗುವುದು.',
          nextStep: 'ಕುಂಡದ ನೀರು ಬಸಿದುಹೋಗುವ ರಂಧ್ರಗಳನ್ನು ಪರಿಶೀಲಿಸಿ, ಮೇಲ್ಮೈ ಮಣ್ಣು ಒಣಗಿದ ನಂತರವೇ ನೀರು ಹಾಕಿ.',
          riskNote: 'ಇದು ಸಾಂಕ್ರಾಮಿಕವಲ್ಲ, ಆದರೆ ದುರ್ಬಲ ಬೇರುಗಳಲ್ಲಿ ಕೊಳೆಯುವಿಕೆ ಬರಬಹುದು.',
        },
      ],
      kaggleBadge: (records, crops) =>
        `Kaggle ಬೆಳೆ-ರೋಗ ಉಲ್ಲೇಖ ಗ್ರಂಥಾಲಯ (${records} ವಿವರಗಳು · ${crops} ಬೆಳೆಗಳು)`,
      kbTitle: 'Kaggle ಸಸ್ಯ ರೋಗ ಗ್ರಂಥಾಲಯದಲ್ಲಿ ಹುಡುಕಿ',
      kbSubtitle:
        'ಡೌನ್‌ಲೋಡ್ ಮಾಡಿದ Kaggle ಡೇಟಾಸೆಟ್‌ಗಳಿಂದ ಬೆಳೆಗಳು, ಲಕ್ಷಣಗಳು ಮತ್ತು ಕಡಿಮೆ-ಅಪಾಯದ ನಿಯಂತ್ರಣ ಕ್ರಮಗಳನ್ನು ಹುಡುಕಿ.',
      kbSearchPlaceholder: 'ಹುಡುಕಿ ಉದಾ: Tomato, Rice, Blight, Rust...',
      kbSymptoms: 'ಲಕ್ಷಣಗಳು:',
      kbBio: 'ಕಡಿಮೆ-ಅಪಾಯ / ಜೈವಿಕ:',
      kbPrevention: 'ತಡೆಗಟ್ಟುವಿಕೆ:',
      kbEmpty: (q) => `“${q}” ಗೆ ಯಾವುದೇ ಹೊಂದಾಣಿಕೆ ಸಿಗಲಿಲ್ಲ. ಬೇರೆ ಬೆಳೆ ಅಥವಾ ಲಕ್ಷಣದ ಪದ ಪ್ರಯತ್ನಿಸಿ.`,
    },
    footer: {
      tagline:
        'ಮನೆ ತೋಟಗಾರರು ಮತ್ತು ಸಣ್ಣ ರೈತರಿಗಾಗಿ ಸರಳ, ವಿಶ್ವಾಸಾರ್ಹ ಎಲೆ ತಪಾಸಣೆ ಮತ್ತು ಸಸ್ಯ ಆರೈಕೆ ಮಾರ್ಗದರ್ಶನ.',
      disclaimer:
        'ಶೈಕ್ಷಣಿಕ ಮತ್ತು ಮಾಹಿತಿ ಉದ್ದೇಶಕ್ಕೆ ಮಾತ್ರ. ಗಂಭೀರ ಬೆಳೆ ಅಥವಾ ತೋಟದ ರೋಗಗಳಿಗೆ ದಯವಿಟ್ಟು ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ ಅಥವಾ ಪ್ರಮಾಣೀಕೃತ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.',
    },
  },
};
