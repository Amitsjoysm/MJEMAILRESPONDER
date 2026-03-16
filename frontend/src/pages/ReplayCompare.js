import React, { useState, useEffect } from 'react';
import API from '../api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Textarea } from '../components/ui/textarea';
import { toast } from 'sonner';
import {
  GitCompare, ChevronDown, ChevronRight, CheckCircle2, X,
  Target, Calendar, FileText, Shield, Loader2, Sparkles,
  BookOpen, Sliders, User, Zap, Check
} from 'lucide-react';

/* ─── Persona Chip ─── */
const PersonaChip = ({ preset, selected, onSelect }) => (
  <button
    onClick={() => onSelect(preset)}
    className={`px-3 py-2 rounded-lg border text-xs text-left transition-all ${
      selected
        ? 'border-purple-400 bg-purple-50 ring-2 ring-purple-200'
        : 'border-gray-200 bg-white hover:border-purple-200 hover:bg-purple-50/50'
    }`}
    data-testid={`persona-chip-${preset.id}`}
  >
    <span className="font-semibold text-gray-800">{preset.label}</span>
    <p className="text-[10px] text-gray-500 mt-0.5 line-clamp-1">{preset.text}</p>
  </button>
);

/* ─── KB Entry Toggle ─── */
const KBToggle = ({ entry, checked, onToggle }) => (
  <label className="flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-200 bg-white cursor-pointer hover:bg-blue-50/50 transition-colors">
    <input
      type="checkbox"
      checked={checked}
      onChange={onToggle}
      className="rounded border-gray-300 text-purple-600 focus:ring-purple-500"
      data-testid={`kb-toggle-${entry.id?.slice(0, 8)}`}
    />
    <div className="flex-1 min-w-0">
      <p className="text-xs font-semibold text-gray-800 truncate">{entry.title}</p>
      <p className="text-[10px] text-gray-400">{entry.category}</p>
    </div>
  </label>
);

/* ─── Intent Selector ─── */
const IntentBtn = ({ intent, selected, onSelect }) => (
  <button
    onClick={() => onSelect(intent.id)}
    className={`px-3 py-2 rounded-lg border text-xs text-left transition-all ${
      selected
        ? 'border-indigo-400 bg-indigo-50 ring-2 ring-indigo-200'
        : 'border-gray-200 bg-white hover:border-indigo-200 hover:bg-indigo-50/50'
    }`}
    data-testid={`intent-btn-${intent.id?.slice(0, 8)}`}
  >
    <span className="font-semibold text-gray-800">{intent.name}</span>
    {intent.is_inbound_lead && <Badge className="ml-1 text-[8px] bg-purple-500">Lead</Badge>}
  </button>
);

/* ─── Variant Config Card ─── */
const VariantConfig = ({ index, variant, onChange, options, onRemove, canRemove }) => {
  const [showKB, setShowKB] = useState(false);
  const presets = options?.preset_personas || [];
  const kbEntries = options?.knowledge_base || [];
  const intents = options?.intents || [];

  const selectedPreset = presets.find(p => p.text === variant.persona_override);

  const handlePersonaSelect = (preset) => {
    onChange({
      ...variant,
      persona_override: variant.persona_override === preset.text ? null : preset.text,
      _selectedPresetId: variant.persona_override === preset.text ? null : preset.id
    });
  };

  const toggleKBEntry = (entryId) => {
    if (!variant.kb_ids) {
      // Currently using all → switch to all-minus-one
      const allIds = kbEntries.map(e => e.id);
      onChange({ ...variant, kb_ids: allIds.filter(id => id !== entryId) });
    } else {
      const has = variant.kb_ids.includes(entryId);
      onChange({
        ...variant,
        kb_ids: has ? variant.kb_ids.filter(id => id !== entryId) : [...variant.kb_ids, entryId]
      });
    }
  };

  const selectAllKB = () => onChange({ ...variant, kb_ids: null });

  const handleIntentSelect = (intentId) => {
    onChange({
      ...variant,
      intent_override_id: variant.intent_override_id === intentId ? null : intentId
    });
  };

  const varColors = ['border-purple-300 bg-purple-50/30', 'border-blue-300 bg-blue-50/30', 'border-emerald-300 bg-emerald-50/30', 'border-amber-300 bg-amber-50/30'];

  return (
    <div className={`rounded-xl border-2 ${varColors[index] || varColors[0]} p-4 space-y-4`}
         data-testid={`variant-config-${index}`}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Badge className="bg-gray-900 text-white">{index + 1}</Badge>
          <input
            className="text-sm font-semibold bg-transparent border-none outline-none text-gray-800 w-40"
            value={variant.label}
            onChange={e => onChange({ ...variant, label: e.target.value })}
            placeholder="Variant name..."
            data-testid={`variant-label-${index}`}
          />
        </div>
        {canRemove && (
          <button onClick={onRemove} className="text-gray-400 hover:text-red-500 transition-colors" data-testid={`remove-variant-${index}`}>
            <X className="w-4 h-4" />
          </button>
        )}
      </div>

      {/* Persona */}
      <div>
        <div className="flex items-center gap-1.5 mb-2">
          <User className="w-3.5 h-3.5 text-purple-600" />
          <span className="text-xs font-semibold text-gray-700">Persona</span>
          {variant.persona_override === null && <Badge variant="outline" className="text-[9px]">Default</Badge>}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2 mb-2">
          {presets.map(p => (
            <PersonaChip
              key={p.id}
              preset={p}
              selected={variant._selectedPresetId === p.id}
              onSelect={handlePersonaSelect}
            />
          ))}
        </div>
        <Textarea
          className="text-xs"
          rows={2}
          placeholder="Or write a custom persona..."
          value={variant.persona_override || ''}
          onChange={e => onChange({
            ...variant,
            persona_override: e.target.value || null,
            _selectedPresetId: null
          })}
          data-testid={`variant-persona-${index}`}
        />
      </div>

      {/* Knowledge Base */}
      <div>
        <button
          className="flex items-center gap-1.5 mb-2 w-full text-left"
          onClick={() => setShowKB(!showKB)}
        >
          <BookOpen className="w-3.5 h-3.5 text-blue-600" />
          <span className="text-xs font-semibold text-gray-700 flex-1">
            Knowledge Base
            {variant.kb_ids === null
              ? <Badge variant="outline" className="ml-2 text-[9px]">All ({kbEntries.length})</Badge>
              : <Badge className="ml-2 text-[9px] bg-blue-500">{variant.kb_ids.length}/{kbEntries.length}</Badge>
            }
          </span>
          {showKB ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
        </button>
        {showKB && (
          <div className="space-y-2">
            <button onClick={selectAllKB} className="text-[10px] text-purple-600 font-semibold hover:underline" data-testid={`kb-select-all-${index}`}>
              Select All
            </button>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
              {kbEntries.map(e => (
                <KBToggle
                  key={e.id}
                  entry={e}
                  checked={variant.kb_ids === null || variant.kb_ids.includes(e.id)}
                  onToggle={() => toggleKBEntry(e.id)}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Intent Override */}
      <div>
        <div className="flex items-center gap-1.5 mb-2">
          <Target className="w-3.5 h-3.5 text-indigo-600" />
          <span className="text-xs font-semibold text-gray-700">Intent</span>
          {!variant.intent_override_id && <Badge variant="outline" className="text-[9px]">Auto-Classify</Badge>}
        </div>
        <div className="flex flex-wrap gap-2">
          {intents.map(i => (
            <IntentBtn
              key={i.id}
              intent={i}
              selected={variant.intent_override_id === i.id}
              onSelect={handleIntentSelect}
            />
          ))}
        </div>
      </div>
    </div>
  );
};

/* ─── Result Card ─── */
const ResultCard = ({ result, index }) => {
  const [showFull, setShowFull] = useState(false);
  const varColors = ['border-purple-400', 'border-blue-400', 'border-emerald-400', 'border-amber-400'];
  const bgColors = ['bg-purple-50', 'bg-blue-50', 'bg-emerald-50', 'bg-amber-50'];

  return (
    <div className={`rounded-xl border-2 ${varColors[index] || varColors[0]} overflow-hidden`}
         data-testid={`replay-result-${index}`}>
      {/* Header */}
      <div className={`px-4 py-3 ${bgColors[index] || bgColors[0]}`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Badge className="bg-gray-900 text-white">{index + 1}</Badge>
            <span className="text-sm font-bold text-gray-800">{result.label}</span>
          </div>
          <div className="flex gap-2">
            <Badge variant="outline" className="text-[10px]">
              <Target className="w-3 h-3 mr-1" />{result.intent_name}
            </Badge>
            {result.is_valid
              ? <Badge className="bg-emerald-500 text-white text-[10px]"><Check className="w-3 h-3 mr-1" />Valid</Badge>
              : <Badge className="bg-red-500 text-white text-[10px]"><X className="w-3 h-3 mr-1" />Issues</Badge>
            }
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-px bg-gray-100">
        {[
          { label: 'KB Used', val: result.kb_count },
          { label: 'Length', val: `${result.draft_length}c` },
          { label: 'Meeting', val: result.is_meeting ? 'Yes' : 'No' },
          { label: 'Tokens', val: result.tokens_used },
        ].map(s => (
          <div key={s.label} className="bg-white px-3 py-2 text-center">
            <p className="text-[9px] text-gray-400 uppercase">{s.label}</p>
            <p className="text-sm font-bold text-gray-800">{s.val}</p>
          </div>
        ))}
      </div>

      {/* Pipeline */}
      <div className="px-4 py-2 bg-gray-50 border-t flex items-center gap-2 overflow-x-auto">
        {result.processing_steps?.map((step, i) => (
          <React.Fragment key={i}>
            <span className={`inline-flex items-center gap-1 text-[10px] font-medium whitespace-nowrap ${
              step.success ? 'text-emerald-700' : 'text-red-600'
            }`}>
              {step.success ? <CheckCircle2 className="w-3 h-3" /> : <X className="w-3 h-3" />}
              {step.detail}
            </span>
            {i < result.processing_steps.length - 1 && (
              <ChevronRight className="w-3 h-3 text-gray-300 flex-shrink-0" />
            )}
          </React.Fragment>
        ))}
      </div>

      {/* Draft */}
      <div className="px-4 py-3 border-t">
        <div className="flex items-center justify-between mb-2">
          <p className="text-xs font-semibold text-gray-600 flex items-center gap-1.5">
            <FileText className="w-3.5 h-3.5" /> Generated Response
          </p>
          {result.persona_used && result.persona_used !== '(default)' && (
            <Badge variant="outline" className="text-[9px]">
              <User className="w-3 h-3 mr-1" />Custom Persona
            </Badge>
          )}
        </div>
        <div className={`bg-gray-50 rounded-lg p-3 text-sm text-gray-800 leading-relaxed whitespace-pre-wrap ${
          !showFull && result.draft_length > 300 ? 'max-h-36 overflow-hidden relative' : ''
        }`}>
          {result.draft}
          {!showFull && result.draft_length > 300 && (
            <div className="absolute bottom-0 left-0 right-0 h-12 bg-gradient-to-t from-gray-50 to-transparent" />
          )}
        </div>
        {result.draft_length > 300 && (
          <button
            onClick={() => setShowFull(!showFull)}
            className="mt-1.5 text-xs text-purple-600 font-medium hover:underline"
            data-testid={`toggle-draft-${index}`}
          >
            {showFull ? 'Show less' : 'Show full response'}
          </button>
        )}
      </div>

      {/* Validation Issues */}
      {result.validation_issues?.length > 0 && (
        <div className="px-4 py-2 border-t bg-red-50">
          <p className="text-xs font-semibold text-red-700 mb-1">Validation Issues:</p>
          {result.validation_issues.map((issue, i) => (
            <p key={i} className="text-xs text-red-600">- {issue}</p>
          ))}
        </div>
      )}
    </div>
  );
};


/* ─── Main ReplayCompare Component ─── */
const ReplayCompare = ({ email }) => {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [options, setOptions] = useState(null);
  const [results, setResults] = useState(null);
  const [variants, setVariants] = useState([
    { label: 'Friendly', persona_override: null, kb_ids: null, intent_override_id: null, _selectedPresetId: null },
    { label: 'Formal', persona_override: null, kb_ids: null, intent_override_id: null, _selectedPresetId: null },
  ]);

  useEffect(() => {
    if (open && !options) fetchOptions();
  }, [open]);

  const fetchOptions = async () => {
    try {
      const data = await API.getCompareOptions();
      setOptions(data);
      // Auto-apply presets to initial variants
      const presets = data.preset_personas || [];
      if (presets.length >= 2) {
        setVariants(v => [
          { ...v[0], label: presets[0].label, persona_override: presets[0].text, _selectedPresetId: presets[0].id },
          { ...v[1], label: presets[1].label, persona_override: presets[1].text, _selectedPresetId: presets[1].id },
        ]);
      }
    } catch (e) {
      toast.error('Failed to load compare options');
    }
  };

  const addVariant = () => {
    if (variants.length >= 4) return;
    const presets = options?.preset_personas || [];
    const usedIds = variants.map(v => v._selectedPresetId).filter(Boolean);
    const next = presets.find(p => !usedIds.includes(p.id));
    setVariants([...variants, {
      label: next?.label || `Variant ${variants.length + 1}`,
      persona_override: next?.text || null,
      kb_ids: null,
      intent_override_id: null,
      _selectedPresetId: next?.id || null
    }]);
  };

  const removeVariant = (i) => {
    if (variants.length <= 2) return;
    setVariants(variants.filter((_, idx) => idx !== i));
  };

  const updateVariant = (i, v) => {
    const copy = [...variants];
    copy[i] = v;
    setVariants(copy);
  };

  const runCompare = async () => {
    setLoading(true);
    setResults(null);
    try {
      const data = await API.replayAndCompare({
        from_email: email.from_email,
        subject: email.subject,
        body: email.body,
        variants: variants.map(({ label, persona_override, kb_ids, intent_override_id }) => ({
          label,
          persona_override,
          kb_ids,
          intent_override_id
        }))
      });
      setResults(data);
      toast.success('Comparison complete!');
    } catch (e) {
      const detail = e.response?.data?.detail || e.message;
      if (e.response?.status === 429) {
        toast.error('AI API rate limit reached. Please wait a few minutes and try again.');
      } else {
        toast.error('Comparison failed: ' + detail);
      }
    } finally {
      setLoading(false);
    }
  };

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border-2 border-dashed border-purple-300
                   bg-purple-50/50 text-purple-700 text-sm font-semibold
                   hover:bg-purple-100 hover:border-purple-400 transition-all"
        data-testid="open-replay-compare-btn"
      >
        <GitCompare className="w-4 h-4" />
        Replay &amp; Compare
        <Sparkles className="w-3.5 h-3.5 text-pink-500" />
      </button>
    );
  }

  return (
    <Card className="border-2 border-purple-200 shadow-lg" data-testid="replay-compare-panel">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="flex items-center gap-2 text-base">
            <GitCompare className="w-5 h-5 text-purple-600" />
            Replay &amp; Compare
            <Sparkles className="w-4 h-4 text-pink-500" />
          </CardTitle>
          <button
            onClick={() => { setOpen(false); setResults(null); }}
            className="text-gray-400 hover:text-gray-600 transition-colors"
            data-testid="close-replay-compare"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <CardDescription>
          Replay "<strong>{email.subject}</strong>" from <strong>{email.from_email}</strong> with different personas, KB entries, or intents to see how responses change
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Variant Configs */}
        {!results && (
          <>
            <div className="space-y-4" data-testid="variant-configs">
              {variants.map((v, i) => (
                <VariantConfig
                  key={i}
                  index={i}
                  variant={v}
                  onChange={updated => updateVariant(i, updated)}
                  options={options}
                  onRemove={() => removeVariant(i)}
                  canRemove={variants.length > 2}
                />
              ))}
            </div>

            <div className="flex items-center gap-3">
              {variants.length < 4 && (
                <Button variant="outline" size="sm" onClick={addVariant} data-testid="add-variant-btn">
                  + Add Variant
                </Button>
              )}
              <Button
                onClick={runCompare}
                disabled={loading}
                className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                data-testid="run-compare-btn"
              >
                {loading
                  ? <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Comparing {variants.length} variants...</>
                  : <><Zap className="w-4 h-4 mr-2" /> Compare {variants.length} Variants</>
                }
              </Button>
            </div>
          </>
        )}

        {/* Results */}
        {results && (
          <div className="space-y-4" data-testid="compare-results">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-gray-800 flex items-center gap-2">
                <Sliders className="w-4 h-4 text-purple-600" /> Comparison Results
              </h3>
              <Button variant="outline" size="sm" onClick={() => setResults(null)} data-testid="reconfigure-btn">
                <Sliders className="w-3.5 h-3.5 mr-1.5" /> Reconfigure
              </Button>
            </div>

            {/* Side-by-side or stacked results */}
            <div className={`grid gap-4 ${results.results.length === 2 ? 'grid-cols-1 lg:grid-cols-2' : 'grid-cols-1'}`}>
              {results.results.map((r, i) => (
                <ResultCard key={i} result={r} index={i} />
              ))}
            </div>

            {/* Quick Comparison Table */}
            <div className="overflow-x-auto" data-testid="comparison-table">
              <table className="w-full text-xs border rounded-lg overflow-hidden">
                <thead>
                  <tr className="bg-gray-100">
                    <th className="px-3 py-2 text-left text-gray-500 font-semibold">Metric</th>
                    {results.results.map((r, i) => (
                      <th key={i} className="px-3 py-2 text-center font-semibold text-gray-700">{r.label}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {[
                    { label: 'Intent', key: 'intent_name' },
                    { label: 'Confidence', key: 'intent_confidence', fmt: v => `${(v * 100).toFixed(0)}%` },
                    { label: 'Draft Length', key: 'draft_length', fmt: v => `${v} chars` },
                    { label: 'KB Entries Used', key: 'kb_count' },
                    { label: 'Meeting Detected', key: 'is_meeting', fmt: v => v ? 'Yes' : 'No' },
                    { label: 'Valid', key: 'is_valid', fmt: v => v ? 'Pass' : 'Fail' },
                    { label: 'Tokens Used', key: 'tokens_used' },
                  ].map(row => (
                    <tr key={row.label} className="hover:bg-gray-50">
                      <td className="px-3 py-2 font-medium text-gray-600">{row.label}</td>
                      {results.results.map((r, i) => {
                        const val = r[row.key];
                        const display = row.fmt ? row.fmt(val) : String(val);
                        return (
                          <td key={i} className="px-3 py-2 text-center text-gray-800 font-medium">{display}</td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default ReplayCompare;
