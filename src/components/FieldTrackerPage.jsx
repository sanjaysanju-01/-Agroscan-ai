import { useEffect, useState } from 'react';
import {
  AlertCircle,
  Bell,
  Calendar,
  Camera,
  ClipboardCheck,
  Lock,
  MapPin,
  Plus,
  Sprout,
  Trash2,
} from 'lucide-react';
import { useLanguage } from '../i18n/LanguageContext';
import { TRANSLATIONS } from '../i18n/translations';
import { buildFieldMonitoringReminders } from '../utils/fieldTrackerStorage';
import './FieldTrackerPage.css';

function formatRecordDate(iso, lang = 'en') {
  if (!iso) return '';
  try {
    return new Intl.DateTimeFormat(lang === 'kn' ? 'kn-IN' : 'en-US', {
      dateStyle: 'medium',
      timeStyle: 'short',
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export default function FieldTrackerPage({
  fields = [],
  selectedFieldId = null,
  onSelectField,
  onCreateField,
  onDeleteField,
  onDeleteRecord,
  onAddObservation,
  onRunPlantScanForField,
  trackerRef,
}) {
  const { language } = useLanguage();
  const t = TRANSLATIONS[language].fieldTracker;

  const [nameInput, setNameInput] = useState('');
  const [cropInput, setCropInput] = useState('');
  const [plantingDateInput, setPlantingDateInput] = useState(() => {
    try {
      return new Date().toISOString().slice(0, 10);
    } catch {
      return '';
    }
  });
  const [locationInput, setLocationInput] = useState('');
  const [formError, setFormError] = useState('');

  const [firstAppearedInput, setFirstAppearedInput] = useState('');
  const [spreadStatusInput, setSpreadStatusInput] = useState('localized');
  const [noteInput, setNoteInput] = useState('');

  const activeField =
    fields.find((f) => f.id === selectedFieldId) || (fields.length > 0 ? fields[0] : null);

  useEffect(() => {
    if (!selectedFieldId && activeField && onSelectField) {
      onSelectField(activeField.id);
    }
  }, [activeField, onSelectField, selectedFieldId]);

  const handleCreateSubmit = async (e) => {
    e.preventDefault();
    if (!nameInput.trim() || !cropInput.trim() || !plantingDateInput.trim()) {
      setFormError(t.formErrorRequired);
      return;
    }
    setFormError('');
    await onCreateField?.({
      name: nameInput,
      crop: cropInput,
      plantingDate: plantingDateInput,
      location: locationInput,
    });
    setNameInput('');
    setCropInput('');
    setLocationInput('');
  };

  const handleObservationSubmit = async (e) => {
    e.preventDefault();
    if (!activeField) return;
    if (!noteInput.trim() && !firstAppearedInput.trim()) return;

    await onAddObservation?.({
      fieldId: activeField.id,
      firstAppeared: firstAppearedInput,
      spreadStatus: spreadStatusInput,
      note: noteInput,
    });
    setFirstAppearedInput('');
    setNoteInput('');
  };

  const monitoring = activeField
    ? buildFieldMonitoringReminders(activeField, { language })
    : { cropAgeDays: null, reminders: [], disclaimer: '' };

  return (
    <section
      id="field-tracker"
      ref={trackerRef}
      tabIndex={-1}
      className="section field-tracker-section"
      aria-labelledby="field-tracker-heading"
    >
      <div className="container">
        <div className="tracker-header">
          <span className="section-eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {t.eyebrow}
          </span>
          <h1 id="field-tracker-heading" className="section-heading">
            {t.title}
          </h1>
          <p className="section-subtitle">{t.subtitle}</p>
        </div>

        <div className="tracker-privacy-banner" role="note">
          <Lock size={18} aria-hidden="true" />
          <div>
            <strong>{t.privacyTitle}</strong>
            <p>{t.privacyBody}</p>
          </div>
        </div>

        <div className="tracker-top-grid">
          <form className="tracker-create-card" onSubmit={handleCreateSubmit} noValidate>
            <h2 className="tracker-card-heading">
              <Plus size={18} aria-hidden="true" />
              <span>{t.createTitle}</span>
            </h2>

            <div className="tracker-form-grid">
              <div className="tracker-field">
                <label htmlFor="field-name-input" className="tracker-label">
                  {t.nameLabel}
                </label>
                <input
                  id="field-name-input"
                  type="text"
                  className="tracker-input"
                  placeholder={t.namePlaceholder}
                  value={nameInput}
                  onChange={(e) => setNameInput(e.target.value)}
                />
              </div>

              <div className="tracker-field">
                <label htmlFor="field-crop-input" className="tracker-label">
                  {t.cropLabel}
                </label>
                <input
                  id="field-crop-input"
                  type="text"
                  className="tracker-input"
                  placeholder={t.cropPlaceholder}
                  value={cropInput}
                  onChange={(e) => setCropInput(e.target.value)}
                />
              </div>

              <div className="tracker-field">
                <label htmlFor="field-date-input" className="tracker-label">
                  {t.plantingDateLabel}
                </label>
                <input
                  id="field-date-input"
                  type="date"
                  className="tracker-input"
                  value={plantingDateInput}
                  onChange={(e) => setPlantingDateInput(e.target.value)}
                />
              </div>

              <div className="tracker-field">
                <label htmlFor="field-loc-input" className="tracker-label">
                  {t.locationLabel}
                </label>
                <input
                  id="field-loc-input"
                  type="text"
                  className="tracker-input"
                  placeholder={t.locationPlaceholder}
                  value={locationInput}
                  onChange={(e) => setLocationInput(e.target.value)}
                />
              </div>
            </div>

            {formError && (
              <p className="tracker-error-msg" role="alert">
                <AlertCircle size={15} aria-hidden="true" />
                <span>{formError}</span>
              </p>
            )}

            <button type="submit" className="btn btn-primary tracker-create-btn">
              <Plus size={16} aria-hidden="true" />
              {t.createBtn}
            </button>
          </form>

          <div className="tracker-fields-list-card">
            <h2 className="tracker-card-heading">
              <MapPin size={18} aria-hidden="true" />
              <span>{t.fieldsListTitle}</span>
            </h2>

            {fields.length === 0 ? (
              <div className="tracker-empty-box">
                <Sprout size={26} aria-hidden="true" />
                <h3>{t.emptyFieldsTitle}</h3>
                <p>{t.emptyFieldsBody}</p>
              </div>
            ) : (
              <div className="tracker-field-pills" role="list">
                {fields.map((field) => {
                  const isActive = activeField?.id === field.id;
                  const recCount = Array.isArray(field.records) ? field.records.length : 0;
                  const obsCount = Array.isArray(field.observations) ? field.observations.length : 0;

                  return (
                    <button
                      key={field.id}
                      type="button"
                      className={`tracker-field-item ${isActive ? 'is-active' : ''}`}
                      onClick={() => onSelectField?.(field.id)}
                    >
                      <div className="tracker-field-item-top">
                        <strong>{field.name}</strong>
                        <span className="tracker-crop-chip">{field.crop}</span>
                      </div>
                      <p className="tracker-field-meta">
                        {t.plantedLabel} {field.plantingDate}
                        {field.location ? ` · ${field.location}` : ''}
                      </p>
                      <p className="tracker-field-counts">
                        {t.recordsCount(recCount)} · {t.observationsCount(obsCount)}
                      </p>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {activeField && (
          <div className="tracker-detail-shell animate-in">
            <div className="tracker-detail-header">
              <div>
                <div className="tracker-detail-title-row">
                  <h2 className="tracker-detail-title">{activeField.name}</h2>
                  <span className="tracker-crop-chip">{activeField.crop}</span>
                </div>
                <p className="tracker-detail-sub">
                  <Calendar size={14} aria-hidden="true" />
                  <span>
                    {t.plantedLabel} {activeField.plantingDate}
                    {monitoring.cropAgeDays !== null
                      ? ` (${t.cropAgeLabel(monitoring.cropAgeDays)})`
                      : ''}
                    {activeField.location ? ` · ${t.locationPrefix} ${activeField.location}` : ''}
                  </span>
                </p>
              </div>

              <div className="tracker-detail-actions">
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => onRunPlantScanForField?.(activeField)}
                >
                  <Camera size={16} aria-hidden="true" />
                  {t.runPlantScanBtn}
                </button>
                <button
                  type="button"
                  className="btn btn-ghost tracker-delete-btn"
                  onClick={() => onDeleteField?.(activeField.id)}
                >
                  <Trash2 size={15} aria-hidden="true" />
                  {t.deleteFieldBtn}
                </button>
              </div>
            </div>

            <div className="tracker-reminders-card" role="note" aria-label={t.remindersTitle}>
              <div className="tracker-reminders-head">
                <Bell size={18} aria-hidden="true" />
                <h3>{t.remindersTitle}</h3>
              </div>
              <ul className="tracker-reminders-list">
                {monitoring.reminders.map((rem) => (
                  <li key={rem.id} className={`tracker-rem-item tone-${rem.tone}`}>
                    {rem.text}
                  </li>
                ))}
              </ul>
              <p className="tracker-reminders-disclaimer">{monitoring.disclaimer}</p>
            </div>

            <div className="tracker-two-col">
              <div className="tracker-panel">
                <h3 className="tracker-panel-title">
                  <ClipboardCheck size={18} aria-hidden="true" />
                  <span>{t.recordsTitle}</span>
                </h3>

                {!activeField.records || activeField.records.length === 0 ? (
                  <p className="tracker-empty-copy">{t.emptyRecordsBody}</p>
                ) : (
                  <div className="tracker-records-list">
                    {activeField.records.map((rec) => (
                      <article key={rec.id} className="tracker-record-card">
                        <div className="tracker-record-top">
                          <span
                            className={`tracker-record-badge ${
                              rec.entryType === 'soil_check' ? 'is-soil' : 'is-plant'
                            }`}
                          >
                            {rec.entryType === 'soil_check' ? t.soilCheckTag : t.plantScanTag}
                          </span>
                          <span className="tracker-record-date">
                            {formatRecordDate(rec.recordedAt, language)}
                          </span>
                        </div>

                        {rec.entryType === 'plant_scan' ? (
                          <div className="tracker-record-plant-row">
                            {rec.thumbnailDataUrl && (
                              <img
                                src={rec.thumbnailDataUrl}
                                alt={rec.fileName}
                                className="tracker-record-thumb"
                              />
                            )}
                            <div>
                              <h4 className="tracker-record-heading">
                                {rec.possibleDisease || rec.fileName}
                              </h4>
                              <p className="tracker-record-summary">
                                {rec.plantName ? `${rec.plantName} · ` : ''}
                                {rec.confidence !== null && rec.confidence !== undefined
                                  ? `${rec.confidence}%`
                                  : ''}
                              </p>
                              {rec.summary && <p className="tracker-record-note">{rec.summary}</p>}
                            </div>
                          </div>
                        ) : (
                          <div>
                            <h4 className="tracker-record-heading">{rec.title}</h4>
                            <p className="tracker-record-note">{rec.summary}</p>
                            {Array.isArray(rec.parameters) && rec.parameters.length > 0 && (
                              <div className="tracker-soil-chips">
                                {rec.parameters.slice(0, 4).map((p) => (
                                  <span key={p.id} className="tracker-soil-chip">
                                    {p.label}: {p.valueText}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        )}

                        <button
                          type="button"
                          className="tracker-remove-entry-btn"
                          onClick={() => onDeleteRecord?.(activeField.id, rec.id)}
                        >
                          <Trash2 size={13} aria-hidden="true" />
                          {t.deleteRecordBtn}
                        </button>
                      </article>
                    ))}
                  </div>
                )}
              </div>

              <div className="tracker-panel">
                <h3 className="tracker-panel-title">
                  <Sprout size={18} aria-hidden="true" />
                  <span>{t.observationsTitle}</span>
                </h3>

                <form className="tracker-obs-form" onSubmit={handleObservationSubmit}>
                  <div className="tracker-field">
                    <label htmlFor="obs-first-appeared" className="tracker-label">
                      {t.firstAppearedLabel}
                    </label>
                    <input
                      id="obs-first-appeared"
                      type="text"
                      className="tracker-input"
                      placeholder={t.firstAppearedPlaceholder}
                      value={firstAppearedInput}
                      onChange={(e) => setFirstAppearedInput(e.target.value)}
                    />
                  </div>

                  <div className="tracker-field">
                    <label htmlFor="obs-spread-select" className="tracker-label">
                      {t.spreadStatusLabel}
                    </label>
                    <select
                      id="obs-spread-select"
                      className="tracker-input"
                      value={spreadStatusInput}
                      onChange={(e) => setSpreadStatusInput(e.target.value)}
                    >
                      {Object.entries(t.spreadOptions).map(([key, label]) => (
                        <option key={key} value={key}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="tracker-field">
                    <label htmlFor="obs-note-textarea" className="tracker-label">
                      {t.noteLabel}
                    </label>
                    <textarea
                      id="obs-note-textarea"
                      rows={2}
                      className="tracker-input"
                      placeholder={t.notePlaceholder}
                      value={noteInput}
                      onChange={(e) => setNoteInput(e.target.value)}
                    />
                  </div>

                  <button type="submit" className="btn btn-primary tracker-obs-btn">
                    <Plus size={16} aria-hidden="true" />
                    {t.addObservationBtn}
                  </button>
                </form>

                {!activeField.observations || activeField.observations.length === 0 ? (
                  <p className="tracker-empty-copy">{t.emptyObservationsBody}</p>
                ) : (
                  <ul className="tracker-obs-list">
                    {activeField.observations.map((obs) => (
                      <li key={obs.id} className="tracker-obs-item">
                        <div className="tracker-obs-top">
                          <span className={`tracker-spread-pill status-${obs.spreadStatus}`}>
                            {t.spreadOptions[obs.spreadStatus] || obs.spreadStatus}
                          </span>
                          <span className="tracker-record-date">
                            {formatRecordDate(obs.recordedAt, language)}
                          </span>
                        </div>
                        {obs.firstAppeared && (
                          <p className="tracker-obs-first">
                            <strong>{t.firstAppearedPrefix}</strong> {obs.firstAppeared}
                          </p>
                        )}
                        {obs.note && <p className="tracker-obs-note">{obs.note}</p>}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
