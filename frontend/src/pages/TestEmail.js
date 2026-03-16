import React, { useState, useEffect, useRef } from 'react';
import API from '../api';
import ReplayCompare from './ReplayCompare';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Badge } from '../components/ui/badge';
import { toast } from 'sonner';
import {
  Send, CheckCircle2, AlertCircle, Mail, Target, Users, Calendar,
  MessageSquare, Clock, X, Info, Trash2, RefreshCw, ChevronDown,
  ChevronRight, Play, DollarSign, HelpCircle, Heart, Clipboard,
  ThumbsUp, ArrowRight, Zap, Shield, FileText, Bot, User,
  Video, ExternalLink, AlertTriangle, Loader2
} from 'lucide-react';

/* ─── Scenario icon resolver ─── */
const ScenarioIcon = ({ name, className }) => {
  const icons = {
    dollar: DollarSign, play: Play, calendar: Calendar, clock: Clock,
    help: HelpCircle, info: Info, heart: Heart, check: CheckCircle2,
  };
  const Icon = icons[name] || Info;
  return <Icon className={className} />;
};

/* ─── Reply suggestion icon resolver ─── */
const SuggestionIcon = ({ name, className }) => {
  const icons = {
    clipboard: Clipboard, calendar: Calendar, clock: Clock,
    'thumbs-up': ThumbsUp, help: HelpCircle, x: X,
  };
  const Icon = icons[name] || ArrowRight;
  return <Icon className={className} />;
};

/* ─── Pipeline Step Component ─── */
const PipelineStep = ({ step, index, total }) => {
  const colorMap = {
    receive: 'bg-blue-500', classify: 'bg-indigo-500', lead: 'bg-purple-500',
    cancel_followups: 'bg-red-500', meeting: 'bg-emerald-500', draft: 'bg-pink-500',
    validate: 'bg-teal-500', followups: 'bg-amber-500', calendar: 'bg-green-500',
  };
  const iconMap = {
    receive: Mail, classify: Target, lead: Users, cancel_followups: X,
    meeting: Calendar, draft: FileText, validate: Shield, followups: Clock,
    calendar: Calendar,
  };
  const Icon = iconMap[step.step_id] || Zap;
  const bg = colorMap[step.step_id] || 'bg-gray-500';

  return (
    <div className="flex items-center gap-2" data-testid={`pipeline-step-${step.step_id}`}>
      <div className={`w-8 h-8 rounded-full ${bg} flex items-center justify-center flex-shrink-0`}>
        <Icon className="w-4 h-4 text-white" />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs font-semibold text-gray-800 truncate">{step.label}</p>
        <p className="text-[10px] text-gray-500 truncate">{step.detail}</p>
      </div>
      {index < total - 1 && <ChevronRight className="w-3 h-3 text-gray-300 flex-shrink-0" />}
    </div>
  );
};

/* ─── Chat Bubble Component ─── */
const ChatBubble = ({ msg }) => {
  const isInbound = msg.direction === 'inbound';
  return (
    <div className={`flex ${isInbound ? 'justify-start' : 'justify-end'} mb-4`}
         data-testid={`chat-bubble-${msg.direction}`}>
      <div className={`flex gap-3 max-w-[80%] ${isInbound ? '' : 'flex-row-reverse'}`}>
        <div className={`w-9 h-9 rounded-full flex items-center justify-center flex-shrink-0 ${
          isInbound ? 'bg-blue-100 text-blue-600' : 'bg-purple-100 text-purple-600'
        }`}>
          {isInbound ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
        </div>
        <div>
          <div className={`flex items-center gap-2 mb-1 ${isInbound ? '' : 'justify-end'}`}>
            <span className="text-xs font-semibold text-gray-700">
              {isInbound ? msg.from : 'AI Assistant'}
            </span>
            <span className="text-[10px] text-gray-400">
              {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          </div>
          {msg.subject && (
            <p className={`text-[11px] font-medium mb-1 ${isInbound ? 'text-blue-700' : 'text-purple-700'}`}>
              {msg.subject}
            </p>
          )}
          <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
            isInbound
              ? 'bg-gray-100 text-gray-800 rounded-tl-md'
              : 'bg-gradient-to-br from-purple-600 to-pink-600 text-white rounded-tr-md'
          }`}>
            {msg.body}
          </div>
        </div>
      </div>
    </div>
  );
};

/* ─── Collapsible Section ─── */
const CollapsibleSection = ({ title, icon: Icon, badge, color, children, defaultOpen = false, testId }) => {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className={`border rounded-xl overflow-hidden ${color}`} data-testid={testId}>
      <button
        className="w-full flex items-center justify-between px-4 py-3 text-left hover:bg-black/5 transition-colors"
        onClick={() => setOpen(!open)}
      >
        <div className="flex items-center gap-2">
          <Icon className="w-4 h-4" />
          <span className="text-sm font-semibold">{title}</span>
          {badge && <Badge className="text-[10px] px-1.5 py-0 h-5">{badge}</Badge>}
        </div>
        {open ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
      </button>
      {open && <div className="px-4 pb-4">{children}</div>}
    </div>
  );
};

/* ─── Main TestEmail Component ─── */
const TestEmail = () => {
  const [loading, setLoading] = useState(false);
  const [scenarios, setScenarios] = useState([]);
  const [systemStatus, setSystemStatus] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [sessionData, setSessionData] = useState(null);
  const [isReply, setIsReply] = useState(false);
  const chatEndRef = useRef(null);

  const [formData, setFormData] = useState({
    from_email: '',
    subject: '',
    body: ''
  });

  useEffect(() => {
    fetchSystemStatus();
    fetchScenarios();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [sessionData?.conversation_history]);

  const fetchSystemStatus = async () => {
    try { setSystemStatus(await API.getSystemStatus()); } catch (e) { console.error(e); }
  };

  const fetchScenarios = async () => {
    try { setScenarios(await API.getTestScenarios()); } catch (e) { console.error(e); }
  };

  const loadScenario = (s) => {
    handleNewSession();
    setFormData({ from_email: s.from_email, subject: s.subject, body: s.body });
    toast.success(`Loaded: ${s.title}`);
  };

  const handleSendMessage = async () => {
    if (!formData.body.trim()) return;
    setLoading(true);
    try {
      const response = await API.sendTestMessage({
        session_id: sessionId,
        from_email: formData.from_email,
        subject: formData.subject,
        body: formData.body,
        is_reply: isReply
      });
      setSessionId(response.session_id);
      setSessionData(response);
      setIsReply(true);
      setFormData(f => ({ ...f, body: '' }));
      toast.success('Message processed!');
    } catch (error) {
      toast.error('Processing failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleNewSession = () => {
    setSessionId(null);
    setSessionData(null);
    setIsReply(false);
    setFormData({ from_email: '', subject: '', body: '' });
  };

  const handleDeleteSession = async () => {
    if (!sessionId) return;
    try {
      await API.deleteTestSession(sessionId);
      handleNewSession();
      toast.success('Session deleted');
    } catch (e) { toast.error('Delete failed'); }
  };

  const applySuggestion = (suggestion) => {
    setFormData(f => ({ ...f, body: suggestion.body }));
  };

  const sd = sessionData;
  const pipeline = sd?.processing_pipeline || [];
  const conv = sd?.conversation_history || [];
  const followUps = sd?.follow_ups || [];
  const calendarEvents = sd?.calendar_events || [];
  const lead = sd?.lead_info;
  const actions = sd?.agent_actions || [];
  const suggestions = sd?.reply_suggestions || [];

  /* Category colors for scenario cards */
  const catColor = { lead: 'border-purple-300 bg-purple-50', meeting: 'border-emerald-300 bg-emerald-50', support: 'border-amber-300 bg-amber-50', general: 'border-blue-300 bg-blue-50' };

  return (
    <div className="space-y-5 pb-10" data-testid="test-email-page">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900" data-testid="test-email-title">
            Email Sandbox
          </h1>
          <p className="text-sm text-gray-500 mt-0.5">
            Simulate real email conversations and see exactly how your AI assistant responds
          </p>
        </div>
        {sessionId && (
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={handleNewSession} data-testid="new-session-btn">
              <RefreshCw className="w-3.5 h-3.5 mr-1.5" /> New
            </Button>
            <Button variant="outline" size="sm" onClick={handleDeleteSession} className="text-red-600 hover:bg-red-50" data-testid="delete-session-btn">
              <Trash2 className="w-3.5 h-3.5 mr-1.5" /> Delete
            </Button>
          </div>
        )}
      </div>

      {/* System Status Bar */}
      {systemStatus && (
        <div className={`flex items-center gap-4 px-4 py-2.5 rounded-lg text-sm ${
          systemStatus.ready ? 'bg-emerald-50 border border-emerald-200' : 'bg-amber-50 border border-amber-200'
        }`} data-testid="system-status-bar">
          {systemStatus.ready
            ? <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            : <AlertTriangle className="w-4 h-4 text-amber-600" />
          }
          <span className="font-medium text-gray-700">
            {systemStatus.ready ? 'System Ready' : 'Configuration Needed'}
          </span>
          <span className="text-gray-400">|</span>
          <span className="text-gray-600">{systemStatus.configuration?.intents || 0} intents</span>
          <span className="text-gray-400">|</span>
          <span className="text-gray-600">{systemStatus.configuration?.knowledge_base || 0} KB entries</span>
          <span className="text-gray-400">|</span>
          <span className="text-gray-600">
            Qualification {systemStatus.configuration?.global_qualification_enabled ? <span className="text-emerald-600 font-semibold">ON</span> : <span className="text-gray-400">OFF</span>}
          </span>
          <span className="text-gray-400">|</span>
          <span className="text-gray-600">
            Nurturing {systemStatus.configuration?.global_nurturing_enabled ? <span className="text-emerald-600 font-semibold">ON</span> : <span className="text-gray-400">OFF</span>}
          </span>
        </div>
      )}

      {/* ─── NO SESSION: Show Scenarios ─── */}
      {!sessionId && (
        <>
          {/* Scenario Presets */}
          {scenarios.length > 0 && (
            <div data-testid="scenario-presets">
              <h2 className="text-sm font-semibold text-gray-700 mb-3">Quick Start Scenarios</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
                {scenarios.map((s) => (
                  <button
                    key={s.id}
                    onClick={() => loadScenario(s)}
                    className={`text-left border rounded-xl p-3.5 hover:shadow-md transition-all duration-200 ${catColor[s.category] || catColor.general}`}
                    data-testid={`scenario-${s.id}`}
                  >
                    <div className="flex items-center gap-2 mb-1.5">
                      <ScenarioIcon name={s.icon} className="w-4 h-4" />
                      <span className="text-sm font-semibold text-gray-800">{s.title}</span>
                    </div>
                    <p className="text-xs text-gray-500 line-clamp-2">{s.description}</p>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Compose First Email */}
          <Card className="border-2 border-dashed border-purple-200" data-testid="compose-card">
            <CardHeader className="pb-3">
              <CardTitle className="flex items-center gap-2 text-base">
                <Mail className="w-5 h-5 text-purple-600" />
                Compose Test Email
              </CardTitle>
              <CardDescription>
                Pick a scenario above or write a custom email to see how your AI assistant handles it
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <Label className="text-xs">From Email</Label>
                  <Input
                    value={formData.from_email}
                    onChange={e => setFormData(f => ({ ...f, from_email: e.target.value }))}
                    placeholder="sender@company.com"
                    data-testid="compose-from-email"
                  />
                </div>
                <div>
                  <Label className="text-xs">Subject</Label>
                  <Input
                    value={formData.subject}
                    onChange={e => setFormData(f => ({ ...f, subject: e.target.value }))}
                    placeholder="Email subject line"
                    data-testid="compose-subject"
                  />
                </div>
              </div>
              <div>
                <Label className="text-xs">Email Body</Label>
                <Textarea
                  value={formData.body}
                  onChange={e => setFormData(f => ({ ...f, body: e.target.value }))}
                  placeholder="Write the email content here..."
                  rows={8}
                  data-testid="compose-body"
                />
              </div>
              <Button
                onClick={handleSendMessage}
                disabled={loading || !systemStatus?.ready || !formData.body || !formData.from_email}
                className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                data-testid="send-email-btn"
              >
                {loading
                  ? <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Processing...</>
                  : <><Send className="w-4 h-4 mr-2" /> Send &amp; See AI Response</>
                }
              </Button>
            </CardContent>
          </Card>
        </>
      )}

      {/* ─── ACTIVE SESSION ─── */}
      {sessionId && (
        <>
          {/* Processing Pipeline */}
          {pipeline.length > 0 && (
            <div className="bg-gradient-to-r from-gray-50 to-white border rounded-xl p-4" data-testid="processing-pipeline">
              <p className="text-xs font-semibold text-gray-500 mb-3 uppercase tracking-wider">Processing Pipeline</p>
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-3">
                {pipeline.map((step, i) => (
                  <PipelineStep key={step.step_id} step={step} index={i} total={pipeline.length} />
                ))}
              </div>
            </div>
          )}

          {/* Session Stats */}
          {sd?.summary && (
            <div className="grid grid-cols-3 md:grid-cols-6 gap-3" data-testid="session-stats">
              {[
                { label: 'Messages', val: sd.summary.total_messages, color: 'text-gray-800' },
                { label: 'Follow-ups', val: sd.summary.active_followups, color: 'text-emerald-600' },
                { label: 'Cancelled', val: sd.summary.cancelled_followups, color: 'text-red-500' },
                { label: 'Events', val: sd.summary.calendar_events, color: 'text-blue-600' },
                { label: 'Lead Stage', val: sd.summary.lead_stage || 'N/A', color: 'text-purple-600', text: true },
                { label: 'Lead Score', val: sd.summary.lead_score != null ? `${sd.summary.lead_score}/100` : '--', color: 'text-pink-600', text: true },
              ].map(s => (
                <div key={s.label} className="bg-white border rounded-lg px-3 py-2 text-center">
                  <p className="text-[10px] text-gray-500 uppercase">{s.label}</p>
                  <p className={`text-lg font-bold ${s.color}`}>{s.val}</p>
                </div>
              ))}
            </div>
          )}

          {/* Conversation Thread */}
          <Card data-testid="conversation-thread">
            <CardHeader className="pb-2">
              <CardTitle className="flex items-center gap-2 text-base">
                <MessageSquare className="w-5 h-5 text-blue-600" />
                Conversation Thread
                <Badge variant="outline" className="ml-auto text-xs">{conv.length} messages</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="max-h-[500px] overflow-y-auto pr-2 space-y-1">
                {conv.map((msg, i) => <ChatBubble key={i} msg={msg} />)}
                <div ref={chatEndRef} />
              </div>

              {/* Reply Suggestions */}
              {suggestions.length > 0 && (
                <div className="mt-4 pt-4 border-t" data-testid="reply-suggestions">
                  <p className="text-xs font-semibold text-gray-500 mb-2 uppercase tracking-wider">Quick Reply Suggestions</p>
                  <div className="flex flex-wrap gap-2">
                    {suggestions.map(s => (
                      <button
                        key={s.id}
                        onClick={() => applySuggestion(s)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-gray-200 bg-white text-xs font-medium text-gray-700 hover:bg-purple-50 hover:border-purple-300 hover:text-purple-700 transition-colors"
                        data-testid={`suggestion-${s.id}`}
                      >
                        <SuggestionIcon name={s.icon} className="w-3 h-3" />
                        {s.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Replay & Compare */}
              {conv.length > 0 && conv[0] && (
                <div className="mt-4 pt-4 border-t" data-testid="replay-compare-area">
                  <ReplayCompare email={{
                    from_email: conv[0].from || formData.from_email,
                    subject: conv[0].subject || formData.subject,
                    body: conv[0].body || formData.body
                  }} />
                </div>
              )}

              {/* Reply Input */}
              <div className="mt-4 pt-4 border-t space-y-3" data-testid="reply-input">
                <Textarea
                  value={formData.body}
                  onChange={e => setFormData(f => ({ ...f, body: e.target.value }))}
                  placeholder="Type your reply..."
                  rows={4}
                  data-testid="reply-body"
                />
                <Button
                  onClick={handleSendMessage}
                  disabled={loading || !formData.body.trim()}
                  className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                  data-testid="send-reply-btn"
                >
                  {loading
                    ? <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Processing Reply...</>
                    : <><Send className="w-4 h-4 mr-2" /> Send Reply &amp; Continue Flow</>
                  }
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Detail Sections */}
          <div className="space-y-3">
            {/* Calendar Events */}
            {calendarEvents.length > 0 && (
              <CollapsibleSection
                title="Calendar Events"
                icon={Calendar}
                badge={`${calendarEvents.length}`}
                color="border-green-200 bg-green-50"
                defaultOpen={true}
                testId="calendar-events-section"
              >
                <div className="space-y-3">
                  {calendarEvents.map((ev, i) => (
                    <div key={i} className="bg-white rounded-lg p-4 border border-green-200 space-y-2">
                      <div className="flex items-center justify-between">
                        <h4 className="font-semibold text-gray-900 flex items-center gap-2">
                          <Calendar className="w-4 h-4 text-green-600" />
                          {ev.title}
                        </h4>
                        <Badge className="bg-green-500 text-white text-[10px]">Created</Badge>
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-sm text-gray-700">
                        <div className="flex items-center gap-1.5"><Clock className="w-3.5 h-3.5 text-gray-400" /> {ev.start_time}</div>
                        <div className="flex items-center gap-1.5"><Clock className="w-3.5 h-3.5 text-gray-400" /> {ev.duration} min</div>
                        <div className="flex items-center gap-1.5"><Users className="w-3.5 h-3.5 text-gray-400" /> {ev.attendees?.join(', ')}</div>
                        <div className="flex items-center gap-1.5"><AlertCircle className="w-3.5 h-3.5 text-gray-400" /> Reminder: {ev.reminder_time}</div>
                      </div>
                      {ev.meet_link && (
                        <a href={ev.meet_link} target="_blank" rel="noopener noreferrer"
                           className="inline-flex items-center gap-1.5 text-sm text-blue-600 hover:underline">
                          <Video className="w-3.5 h-3.5" /> Join Google Meet <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              </CollapsibleSection>
            )}

            {/* Lead Qualification */}
            {lead && (
              <CollapsibleSection
                title="Lead Qualification"
                icon={Users}
                badge={lead.stage}
                color="border-purple-200 bg-purple-50"
                defaultOpen={true}
                testId="lead-qualification-section"
              >
                <div className="space-y-3">
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <div className="bg-white rounded-lg p-3 border text-center">
                      <p className="text-[10px] text-gray-500 uppercase">Stage</p>
                      <Badge className={`mt-1 ${
                        lead.stage === 'qualified' ? 'bg-green-500' :
                        lead.stage === 'unqualified' ? 'bg-red-500' :
                        lead.stage === 'awaiting_info' ? 'bg-amber-500' : 'bg-blue-500'
                      }`}>{lead.stage}</Badge>
                    </div>
                    <div className="bg-white rounded-lg p-3 border text-center">
                      <p className="text-[10px] text-gray-500 uppercase">Score</p>
                      <p className="text-xl font-bold text-purple-600">{lead.score}/100</p>
                    </div>
                    <div className="bg-white rounded-lg p-3 border text-center">
                      <p className="text-[10px] text-gray-500 uppercase">Attempt</p>
                      <p className="text-xl font-bold">{lead.attempt}/3</p>
                    </div>
                    <div className="bg-white rounded-lg p-3 border text-center">
                      <p className="text-[10px] text-gray-500 uppercase">Exchanges</p>
                      <p className="text-xl font-bold">{lead.nurturing_exchanges}</p>
                    </div>
                  </div>
                  {/* Score Bar */}
                  <div className="bg-white rounded-lg p-3 border">
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="text-gray-500">Qualification Score</span>
                      <span className="font-semibold">{lead.score}%</span>
                    </div>
                    <div className="h-2.5 bg-gray-100 rounded-full overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          lead.score >= 70 ? 'bg-green-500' : lead.score >= 40 ? 'bg-amber-500' : 'bg-red-400'
                        }`}
                        style={{ width: `${Math.min(lead.score, 100)}%` }}
                      />
                    </div>
                  </div>
                  {lead.qualification_reasons?.length > 0 && (
                    <div className="bg-white rounded-lg p-3 border">
                      <p className="text-xs font-semibold text-gray-700 mb-1.5">Analysis</p>
                      {lead.qualification_reasons.map((r, i) => (
                        <p key={i} className="text-xs text-gray-600 flex items-start gap-1.5 mb-1">
                          <CheckCircle2 className="w-3 h-3 text-purple-500 mt-0.5 flex-shrink-0" /> {r}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              </CollapsibleSection>
            )}

            {/* Follow-ups */}
            {followUps.length > 0 && (
              <CollapsibleSection
                title="Follow-up Tasks"
                icon={Clock}
                badge={`${followUps.length}`}
                color="border-amber-200 bg-amber-50"
                defaultOpen={false}
                testId="follow-ups-section"
              >
                <div className="space-y-2">
                  {followUps.map((fu, i) => (
                    <div key={i} className={`flex items-center justify-between p-3 rounded-lg border ${
                      fu.status === 'cancelled' ? 'bg-red-50 border-red-200' : 'bg-white border-green-200'
                    }`}>
                      <div className="flex items-center gap-2.5">
                        {fu.status === 'cancelled'
                          ? <X className="w-4 h-4 text-red-500" />
                          : <Clock className="w-4 h-4 text-green-600" />
                        }
                        <div>
                          <code className="text-[10px] bg-gray-100 px-1.5 py-0.5 rounded">{fu.followup_id?.slice(0, 8)}</code>
                          <p className="text-xs text-gray-600 mt-0.5">
                            {fu.status === 'cancelled'
                              ? <span className="text-red-600">{fu.reason}</span>
                              : <span>{fu.scheduled_date} ({fu.days_from_now}d away)</span>
                            }
                          </p>
                        </div>
                      </div>
                      <Badge className={fu.status === 'cancelled' ? 'bg-red-500 text-white text-[10px]' : 'bg-green-500 text-white text-[10px]'}>
                        {fu.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CollapsibleSection>
            )}

            {/* Agent Actions */}
            {actions.length > 0 && (
              <CollapsibleSection
                title="Agent Decision Log"
                icon={Zap}
                badge={`${actions.length}`}
                color="border-gray-200 bg-gray-50"
                defaultOpen={false}
                testId="agent-actions-section"
              >
                <div className="space-y-2">
                  {actions.map((action, i) => {
                    const actionColors = {
                      intent_classified: 'border-l-blue-500 bg-blue-50',
                      lead_processed: 'border-l-purple-500 bg-purple-50',
                      followups_cancelled: 'border-l-red-500 bg-red-50',
                      meeting_detected: 'border-l-green-500 bg-green-50',
                      draft_generated: 'border-l-pink-500 bg-pink-50',
                      draft_validated: 'border-l-teal-500 bg-teal-50',
                      followups_created: 'border-l-amber-500 bg-amber-50',
                    };
                    return (
                      <div key={i} className={`border-l-4 rounded-r-lg p-3 ${actionColors[action.action] || 'border-l-gray-400 bg-gray-50'}`}>
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-xs font-bold uppercase tracking-wide">
                            {action.action.replace(/_/g, ' ')}
                          </span>
                          <span className="text-[10px] text-gray-400">
                            {new Date(action.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                          </span>
                        </div>
                        <div className="text-xs text-gray-700 space-y-0.5">
                          {Object.entries(action.details).map(([key, val]) => {
                            if (key === 'draft' || key === 'questions') return null;
                            const display = Array.isArray(val) ? val.join(', ')
                              : typeof val === 'boolean' ? (val ? 'Yes' : 'No')
                              : typeof val === 'object' ? JSON.stringify(val) : String(val);
                            return (
                              <p key={key}>
                                <span className="text-gray-400">{key.replace(/_/g, ' ')}:</span>{' '}
                                <span className="font-medium">{display}</span>
                              </p>
                            );
                          })}
                          {action.details.draft && (
                            <details className="mt-1.5">
                              <summary className="cursor-pointer text-purple-600 font-medium hover:underline">
                                View Generated Draft ({action.details.length} chars)
                              </summary>
                              <div className="mt-1.5 p-2.5 bg-white rounded border text-xs whitespace-pre-wrap">
                                {action.details.draft}
                              </div>
                            </details>
                          )}
                          {action.details.questions?.length > 0 && (
                            <div className="mt-1.5 p-2 bg-white rounded border">
                              <p className="font-medium mb-1">Questions Asked:</p>
                              {action.details.questions.map((q, qi) => <p key={qi}>- {q}</p>)}
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </CollapsibleSection>
            )}
          </div>
        </>
      )}

      {/* How It Works */}
      <Card className="border-gray-200 bg-gray-50" data-testid="how-it-works">
        <CardHeader className="pb-2">
          <CardTitle className="text-sm text-gray-700">How the Email Sandbox Works</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-x-8 gap-y-1.5 text-xs text-gray-600">
            <p className="flex items-start gap-1.5"><Send className="w-3 h-3 mt-0.5 text-purple-500 flex-shrink-0" /> <strong>Send Email</strong> - AI classifies intent, generates response &amp; creates follow-ups</p>
            <p className="flex items-start gap-1.5"><MessageSquare className="w-3 h-3 mt-0.5 text-blue-500 flex-shrink-0" /> <strong>Reply</strong> - Previous follow-ups auto-cancelled, new response generated</p>
            <p className="flex items-start gap-1.5"><Target className="w-3 h-3 mt-0.5 text-pink-500 flex-shrink-0" /> <strong>Lead Intent</strong> - Qualification questions woven into response naturally</p>
            <p className="flex items-start gap-1.5"><Calendar className="w-3 h-3 mt-0.5 text-green-500 flex-shrink-0" /> <strong>Meeting Request</strong> - Calendar event created with Meet link &amp; reminders</p>
            <p className="flex items-start gap-1.5"><Users className="w-3 h-3 mt-0.5 text-purple-500 flex-shrink-0" /> <strong>Answer Questions</strong> - Lead scored 0-100, qualified or disqualified</p>
            <p className="flex items-start gap-1.5"><Shield className="w-3 h-3 mt-0.5 text-teal-500 flex-shrink-0" /> <strong>Validated</strong> - Every draft validated for quality before sending</p>
          </div>
          <p className="text-xs text-gray-500 mt-3 font-medium">No actual emails are sent. All data stays in your sandbox session.</p>
        </CardContent>
      </Card>
    </div>
  );
};

export default TestEmail;
