import React, { useRef, useState } from 'react';
import { Platform, Pressable, View } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import {
  ArrowRight,
  Bookmark,
  Check,
  CheckSquare,
  ClipboardCheck,
  FileSearch,
  FileText,
  Square,
  Trash2,
  Upload,
} from 'lucide-react-native';
import {
  Button,
  Field,
  Notice,
  Panel,
  Pill,
  T,
  Title,
  errorText,
  row,
  theme,
} from '../../components/ui';
import { Choices } from '../../components/OperatorForm';
import { PlannerReading } from '../../components/PlannerReading';
import { Citation, EvidenceList } from '../../components/EvidenceList';
import { useWorkspace } from '../../lib/workspace';
import type { Checklist, Finding } from '../../lib/types';

type Ticket = { id: string; url?: string; fields?: Record<string, string> };
type Extract = { code: string; text: string; date: string };
function nextStep(report?: Checklist | null): 'entry' | 'questions' | 'result' {
  if (!report || report.status === 'needs_confirmation') return 'entry';
  return report.status === 'needs_answers' ? 'questions' : 'result';
}
function normalDate(value: string) {
  const m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(value);
  return m
    ? m[3] + '-' + m[1].padStart(2, '0') + '-' + m[2].padStart(2, '0')
    : value;
}
export default function Compliance() {
  const w = useWorkspace(),
    demo = w.dataMode === 'fixture';
  const [phase, setPhase] = useState(() => nextStep(w.checklist));
  const draft = w.checklist?.request;
  const [code, setCode] = useState(draft?.code || ''),
    [text, setText] = useState(draft?.text || ''),
    [date, setDate] = useState(draft?.date || ''),
    [uploadId, setUploadId] = useState(draft?.upload_id || '');
  const [extracted, setExtracted] = useState(!!draft?.upload_id);
  const [showUpload, setShowUpload] = useState(false);
  const waiting = useRef(false);
  const [consent, setConsent] = useState(false),
    [confirmed, setConfirmed] = useState(draft?.confirmed || false),
    [answers, setAnswers] = useState<Record<string, string>>(
      draft?.answers || {}
    );
  const [working, setWorking] = useState(''),
    [err, setErr] = useState('');
  const report = w.checklist;
  const locked = !!working || !!w.stage;
  const body: Finding & { upload_id?: string } = {
    code: code.trim(),
    text: text.trim(),
    confirmed: !extracted || confirmed,
    answers,
    ...(date.trim() ? { date: date.trim() } : {}),
    ...(extracted && uploadId ? { upload_id: uploadId } : {}),
  };
  async function doWork(label: string, fn: () => Promise<void>) {
    if (waiting.current) return;
    waiting.current = true;
    setWorking(label);
    setErr('');
    w.setError('');
    w.setNote('');
    try {
      await fn();
    } catch (e) {
      setErr(errorText(e));
    } finally {
      waiting.current = false;
      setWorking('');
    }
  }
  async function readNotice() {
    if (!consent) throw Error('Confirm upload consent.');
    let file: DocumentPicker.DocumentPickerAsset | undefined;
    if (!demo) {
      const doc = await DocumentPicker.getDocumentAsync({
        type: ['image/png', 'image/jpeg'],
        multiple: false,
        copyToCacheDirectory: true,
      });
      if (doc.canceled) return;
      file = doc.assets[0];
      if (
        !file?.size ||
        file.size > 5000000 ||
        !['image/png', 'image/jpeg'].includes(file.mimeType || '')
      )
        throw Error('Choose a JPEG or PNG up to 5 MB.');
    }
    const ticket = await w.request<Ticket>('/v1/uploads', 'POST', {
      consent: true,
      content_type: demo ? 'application/x-scout-fixture' : file!.mimeType,
      size_bytes: demo ? 1 : file!.size,
    });
    setUploadId(ticket.id);
    setExtracted(false);
    if (file) {
      if (!ticket.url || !ticket.fields || !/^https:\/\//.test(ticket.url))
        throw Error('A secure upload address was unavailable.');
      const endpoint = new URL(ticket.url);
      // Older API tasks may return S3's global hostname during deployment.
      endpoint.hostname = endpoint.hostname.replace(
        /\.s3\.amazonaws\.com$/,
        '.s3.' + (process.env.EXPO_PUBLIC_AWS_REGION || 'us-east-2') + '.amazonaws.com'
      );
      const form = new FormData();
      for (const [k, v] of Object.entries(ticket.fields)) form.append(k, v);
      if (Platform.OS === 'web') {
        const blob = file.file || (await (await fetch(file.uri)).blob());
        form.append('file', blob, 'notice');
      } else
        form.append('file', {
          uri: file.uri,
          name: 'notice',
          type: file.mimeType,
        } as unknown as Blob);
      const sent = await fetch(endpoint.toString(), { method: 'POST', body: form });
      if (!sent.ok)
        throw Error('The image upload failed. Delete it or try again.');
    }
    const fields = await w.request<Extract>(
      '/v1/uploads/' + ticket.id + '/extract',
      'POST',
      {}
    );
    setExtracted(true);
    setAnswers({});
    setShowUpload(false);
    setCode(fields.code);
    setText(fields.text);
    setDate(normalDate(fields.date));
    setConfirmed(false);
    setConsent(false);
  }
  async function submit(nextAnswers = answers) {
    if (!body.code && !body.text)
      throw Error('Enter a violation code or the finding from your notice.');
    if (extracted && !confirmed)
      throw Error(
        'Check the extracted fields against your notice before continuing.'
      );
    if (
      body.date &&
      (!/^\d{4}-\d{2}-\d{2}$/.test(body.date) ||
        !Number.isFinite(Date.parse(body.date)) ||
        new Date(body.date).toISOString().slice(0, 10) !== body.date)
    ) {
      throw Error('Enter the inspection date as YYYY-MM-DD or leave it blank.');
    }
    const result = (await w.job('compliance', {
      ...body,
      answers: nextAnswers,
    })) as Checklist;
    setPhase(nextStep(result));
  }
  function answerQuestion(id: string, value: string) {
    if (locked || waiting.current || !report) return;
    const next = { ...answers, [id]: value };
    setAnswers(next);
    setErr('');
    if (
      report.status === 'needs_answers' &&
      report.questions.every((q) => next[q.id])
    ) {
      void doWork('Preparing checklist…', () => submit(next));
    }
  }
  function editFinding() {
    setPhase('entry');
    setErr('');
    w.setNote('');
  }
  function changed(setValue: (v: string) => void, v: string) {
    setValue(v);
    setConfirmed(false);
    setAnswers({});
    setErr('');
  }
  async function discard() {
    if (uploadId) await w.request('/v1/uploads/' + uploadId, 'DELETE');
    setUploadId('');
    setExtracted(false);
    setConsent(false);
    setConfirmed(false);
    if (extracted && phase === 'entry') {
      setCode('');
      setDate('');
      setText('');
      setAnswers({});
    }
  }
  function start() {
    setPhase('entry');
    setExtracted(false);
    setShowUpload(false);
    setCode('');
    setText('');
    setDate('');
    setUploadId('');
    setAnswers({});
    setConfirmed(false);
    setConsent(false);
    setErr('');
    w.setChecklist(null);
    w.setNote('');
    w.setCached(false);
  }
  const feedback = (
    <>
      {!!(working || w.stage) && (
        <T
          accessibilityRole="alert"
          style={{ fontSize: 13, color: theme.green }}
        >
          {working || w.stage}
        </T>
      )}
      {!!err && <Notice>{err}</Notice>}
    </>
  );
  return (
    <View style={{ gap: 16, maxWidth: 850 }}>
      <Title
        title="Inspection helper"
        description="Enter the code or wording from your notice to get the next steps for your truck."
        action={
          phase === 'result' ? (
            <Button small icon={FileText} onPress={start}>
              New finding
            </Button>
          ) : undefined
        }
      />
      {w.cached && phase === 'result' && (
        <Notice>Cached checklist · Original evidence dates shown.</Notice>
      )}
      {phase === 'entry' && (
        <>
          <Panel title="Inspection finding" icon={FileSearch}>
            <Field
              label="What violation code appears on the notice?"
              value={code}
              onChange={(v) => changed(setCode, v)}
              placeholder="e.g. 5D+ (handwashing facilities)"
            />
            <Field
              label="What did the inspector report?"
              value={text}
              onChange={(v) => changed(setText, v)}
              multiline
              placeholder="Enter the finding without names, IDs or addresses."
            />
            <Field
              label="Inspection date, if known (YYYY-MM-DD)"
              value={date}
              onChange={(v) => changed(setDate, v)}
            />
            {extracted ? (
              <Pressable
                accessibilityRole="checkbox"
                accessibilityState={{ checked: confirmed }}
                onPress={() => setConfirmed(!confirmed)}
                style={{ ...row, minHeight: 40 }}
              >
                {confirmed ? (
                  <CheckSquare size={20} color={theme.green} />
                ) : (
                  <Square size={20} color={theme.muted} />
                )}
                <T style={{ flexShrink: 1 }}>
                  I checked these fields against the notice.
                </T>
              </Pressable>
            ) : (
              <T style={{ color: theme.secondary, fontSize: 12 }}>
                Choose Review finding to confirm the code or wording you
                entered.
              </T>
            )}
            {feedback}
            <Button
              icon={ArrowRight}
              variant="primary"
              disabled={locked || !w.session || (extracted && !confirmed)}
              onPress={() =>
                void doWork('Retrieving official guidance…', () => submit({}))
              }
            >
              {working === 'Retrieving official guidance…'
                ? 'Reviewing…'
                : 'Review finding'}
            </Button>
            {w.session && (demo || !w.localLive) && (
              <Button
                small
                variant="link"
                icon={Upload}
                disabled={locked}
                onPress={() => setShowUpload(!showUpload)}
              >
                {showUpload
                  ? 'Close image upload'
                  : uploadId
                    ? 'Manage uploaded notice'
                    : demo
                      ? 'Use a sample notice'
                      : 'Use an inspection image'}
              </Button>
            )}
          </Panel>
          {showUpload && (
            <Panel
              title={
                demo
                  ? 'Synthetic inspection notice'
                  : 'Upload an inspection image'
              }
              icon={Upload}
            >
              <T>
                {demo
                  ? 'Try this workflow with a synthetic 5D notice.'
                  : 'Choose your own JPEG or PNG, up to 5 MB. Processing extracts possible codes and dates. The service deletes the raw image after processing.'}
              </T>
              <Pressable
                accessibilityRole="checkbox"
                accessibilityState={{ checked: consent }}
                onPress={() => setConsent(!consent)}
                style={{ ...row, minHeight: 40 }}
              >
                {consent ? (
                  <CheckSquare size={20} color={theme.green} />
                ) : (
                  <Square size={20} color={theme.muted} />
                )}
                <T style={{ flexShrink: 1 }}>
                  {demo
                    ? 'I consent to processing the synthetic notice.'
                    : 'I consent to uploading this image for private OCR processing.'}
                </T>
              </Pressable>
              <Button
                icon={Upload}
                small
                disabled={!w.session || !consent || locked || !!uploadId}
                onPress={() => void doWork('Reading notice…', readNotice)}
              >
                {demo ? 'Read sample notice' : 'Choose and read image'}
              </Button>
              {!!uploadId && (
                <Button
                  small
                  icon={Trash2}
                  disabled={locked}
                  onPress={() => void doWork('Deleting…', discard)}
                >
                  Delete uploaded notice
                </Button>
              )}
            </Panel>
          )}
        </>
      )}
      {phase === 'questions' && report && (
        <Panel title="Operator follow-up" icon={ClipboardCheck}>
          <T>{report.issue}</T>
          <T style={{ fontSize: 13, color: theme.secondary }}>
            Answer each question from what you have checked. Choose Unknown when
            you are unsure.
          </T>
          {report.questions.map((q) => (
            <Choices
              key={q.id}
              label={q.text}
              options={['Yes', 'No', 'Unknown']}
              value={answers[q.id] || ''}
              onChange={(v) => answerQuestion(q.id, v)}
            />
          ))}
          {feedback}
          {(report.status !== 'needs_answers' ||
            report.questions.every((q) => answers[q.id])) && (
            <Button
              icon={Check}
              variant="primary"
              disabled={locked || !report.questions.every((q) => answers[q.id])}
              onPress={() =>
                void doWork('Preparing checklist…', () => submit())
              }
            >
              {working ? 'Preparing…' : 'Build checklist'}
            </Button>
          )}
          <Button variant="link" small disabled={locked} onPress={editFinding}>
            Edit finding
          </Button>
        </Panel>
      )}
      {phase === 'result' && report && (
        <>
          <Panel
            title={
              report.status === 'unknown'
                ? 'Finding needs clarification'
                : 'Corrective-action checklist'
            }
            icon={ClipboardCheck}
            action={
              <Button
                small
                variant="link"
                disabled={locked}
                onPress={editFinding}
              >
                Edit finding
              </Button>
            }
          >
            {feedback}
            <Pill tone={report.status === 'checklist' ? 'green' : 'amber'}>
              {report.code || 'Reported finding'} ·{' '}
              {report.status.replaceAll('_', ' ')}
            </Pill>
            <T>{report.issue}</T>
            <Citation
              item={report.evidence.find((e) => e.id === 'operator-finding')}
            />
            {!!report.questions.length && (
              <Button
                small
                variant="link"
                disabled={locked}
                onPress={() => {
                  setPhase('questions');
                  setErr('');
                }}
              >
                Review follow-up answers
              </Button>
            )}
            {report.items.map((item) => (
              <Pressable
                key={item.id}
                accessibilityRole="checkbox"
                accessibilityState={{ checked: item.complete }}
                disabled={locked}
                onPress={() =>
                  void doWork('Updating…', () =>
                    w.toggle(report, item.id, !item.complete)
                  )
                }
                style={{
                  ...row,
                  alignItems: 'flex-start',
                  paddingVertical: 10,
                  borderBottomWidth: 1,
                  borderColor: theme.line,
                }}
              >
                {item.complete ? (
                  <CheckSquare size={20} color={theme.green} />
                ) : (
                  <Square size={20} color={theme.muted} />
                )}
                <View style={{ gap: 3, flex: 1 }}>
                  <T
                    style={{
                      textDecorationLine: item.complete
                        ? 'line-through'
                        : 'none',
                    }}
                  >
                    {item.text}
                  </T>
                  {item.complete && (
                    <T style={{ fontSize: 11, color: theme.green }}>
                      Operator marked complete
                    </T>
                  )}
                  <T style={{ fontSize: 11, color: theme.muted }}>
                    Sources {item.evidence_ids.join(' · ')}
                  </T>
                </View>
              </Pressable>
            ))}
            {!report.items.length && (
              <T>Use the official source below to clarify this finding.</T>
            )}
            <T style={{ fontSize: 12, color: theme.muted }}>
              Completion reflects the operator’s record. An inspector verifies
              compliance.
            </T>
          </Panel>
          {!!report.possible_causes?.length && (
            <Panel title="Possible contributing causes">
              {report.possible_causes.map((s) => (
                <T key={s}>• {s}</T>
              ))}
            </Panel>
          )}
          {report.gaps?.length > 0 && (
            <Panel title="Open questions">
              {report.gaps.map((s, i) => (
                <T key={i}>• {s}</T>
              ))}
            </Panel>
          )}
          <PlannerReading text={report.narrative} source={report.planner} />
          <EvidenceList items={report.evidence} />
          <View style={{ ...row, flexWrap: 'wrap' }}>
            <Button
              small
              icon={Bookmark}
              disabled={locked}
              onPress={() => void doWork('Saving…', () => w.save(report))}
            >
              Save checklist
            </Button>
            {!!uploadId && (
              <Button
                small
                icon={Trash2}
                disabled={locked}
                onPress={() => void doWork('Deleting…', discard)}
              >
                Delete uploaded notice
              </Button>
            )}
          </View>
        </>
      )}
    </View>
  );
}
