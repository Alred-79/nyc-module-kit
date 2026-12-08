import React, { useRef, useState } from 'react';
import { Pressable, View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  BookOpen,
  CalendarDays,
  Columns2,
  MessageCircle,
} from 'lucide-react-native';
import {
  Button,
  Field,
  Label,
  Notice,
  Panel,
  T,
  Title,
  card,
  dateLabel,
  errorText,
  heading,
  row,
  theme,
  windowLabel,
} from '../../components/ui';
import { Choices } from '../../components/OperatorForm';
import {
  Citation as SourceCitation,
  EvidenceList,
} from '../../components/EvidenceList';
import { SourceLine } from '../../components/PlannerReading';
import { runJob } from '../../lib/client';
import type {
  Plan,
  PlannerSource,
  Report,
  Shift,
  Summary,
} from '../../lib/types';
import { useWorkspace } from '../../lib/workspace';

type Citation = { report_id: string; evidence_id: string };
type ShiftFacts = {
  report_id: string;
  area: string;
  date: string;
  start_time: string;
  end_time: string;
  ranked: number;
  total: number;
  blocked: number;
};
type Comparison = {
  answer: string;
  planner: PlannerSource;
  citations: Citation[];
  shifts: ShiftFacts[];
  score_note?: string;
  findings: { id: string; text: string; citations: Citation[] }[];
};

function ComparisonResults({
  result,
  first,
  second,
  change,
}: {
  result: Comparison;
  first: Plan;
  second: Plan;
  change: () => void;
}) {
  const [sources, setSources] = useState('');
  const reports = [first, second];
  const cited = [
    ...result.citations,
    ...result.findings.flatMap((f) => f.citations),
  ];
  const activeReport = reports.find((r) => r.id === sources);
  const evidence =
    activeReport?.evidence.filter((e) =>
      cited.some(
        (c) => c.report_id === activeReport.id && c.evidence_id === e.id
      )
    ) || [];
  return (
    <View style={{ gap: 14 }}>
      <View style={{ ...row, alignItems: 'stretch', gap: 9 }}>
        {reports.map((report, i) => {
          const shift = result.shifts.find((s) => s.report_id === report.id);
          if (!shift) return null;
          return (
            <View
              key={report.id}
              style={{
                ...card,
                flex: 1,
                minWidth: 0,
                padding: 13,
                gap: 8,
                backgroundColor: i ? theme.paper : theme.pale,
              }}
            >
              <Label>{i ? 'SHIFT B' : 'SHIFT A'}</Label>
              <T style={heading(26)}>{shift.area}</T>
              <T style={{ fontFamily: 'DMBold', fontSize: 13 }}>
                {dateLabel(shift.date, true)}
              </T>
              <T style={{ fontSize: 13 }}>
                {shift.start_time}–{shift.end_time} ET
              </T>
              <View style={{ height: 1, backgroundColor: theme.line }} />
              <T>
                <T style={{ fontFamily: 'DMBold' }}>
                  {shift.ranked} / {shift.total}
                </T>{' '}
                ranked
              </T>
              <T>{shift.blocked} blocked</T>
            </View>
          );
        })}
      </View>
      <Panel title="Planner comparison" icon={MessageCircle}>
        <SourceLine source={result.planner} />
        <T>{result.answer}</T>
        {!!result.score_note && (
          <T style={{ fontSize: 12, color: theme.secondary }}>
            {result.score_note}
          </T>
        )}
      </Panel>
      <View style={{ ...row, flexWrap: 'wrap' }}>
        {reports.map((r, i) => (
          <Button
            small
            key={r.id}
            icon={BookOpen}
            onPress={() => setSources(sources === r.id ? '' : r.id)}
          >
            {'Shift ' + (i ? 'B' : 'A') + ' sources'}
          </Button>
        ))}
      </View>
      {activeReport && (
        <EvidenceList
          title={
            'Sources for shift ' + (activeReport.id === first.id ? 'A' : 'B')
          }
          items={evidence}
        />
      )}
      {result.findings.length > 0 && (
        <Panel title="Comparison facts" icon={Columns2}>
          {result.findings.map((f) => (
            <View
              key={f.id}
              style={{
                gap: 3,
                paddingBottom: 8,
                borderBottomWidth: 1,
                borderColor: theme.line,
              }}
            >
              <T>{f.text}</T>
              {f.citations.map((c) => {
                const report = reports.find((r) => r.id === c.report_id);
                const evidence = report?.evidence.find(
                  (e) => e.id === c.evidence_id
                );
                return (
                  <View key={c.report_id + c.evidence_id} style={{ gap: 1 }}>
                    <Label>
                      {c.report_id === first.id ? 'SHIFT A' : 'SHIFT B'}
                    </Label>
                    <SourceCitation item={evidence} />
                  </View>
                );
              })}
            </View>
          ))}
        </Panel>
      )}
      <Button onPress={change}>Change comparison</Button>
    </View>
  );
}

function Editor({ first }: { first: Plan }) {
  const w = useWorkspace(),
    firstShift = first.request;
  const [mode, setMode] = useState('New window'),
    [date, setDate] = useState(firstShift.date);
  const dinner =
    firstShift.start_time !== '17:00' || firstShift.end_time !== '19:00';
  const [start, setStart] = useState(dinner ? '17:00' : '12:00'),
    [end, setEnd] = useState(dinner ? '19:00' : '14:00');
  const [question, setQuestion] = useState(''),
    [choice, setChoice] = useState('');
  const [second, setSecond] = useState<{ key: string; report: Plan } | null>(
    null
  );
  const [result, setResult] = useState<Comparison | null>(null),
    [stage, setStage] = useState(''),
    [err, setErr] = useState('');
  const pending = useRef(false);
  const remote = w.list.data?.reports || [];
  const choices: Summary[] = [
    ...remote,
    ...w.saved.filter((r) => !remote.some((s) => s.id === r.id)),
  ].filter((r) => r.kind === 'recommendation' && r.id !== first.id);
  const id = choice || choices[0]?.id;
  async function compare() {
    if (pending.current) return;
    pending.current = true;
    setErr('');
    setStage('Preparing the second shift…');
    try {
      if (!w.session) throw Error('Connect to your workspace first.');
      if (question.trim().length > 500)
        throw Error('Keep the comparison question within 500 characters.');
      let b: Plan;
      const key = mode === 'New window' ? [date, start, end].join('|') : id;
      if (!key) throw Error('Select a saved shift or enter a new window.');
      if (second?.key === key) b = second.report;
      else {
        let report: Report;
        if (mode === 'Saved report')
          report = await w.request<Report>('/v1/reports/' + id);
        else {
          if (
            !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
            ![start, end].every((t) => /^([01]\d|2[0-3]):[0-5]\d$/.test(t))
          )
            throw Error('Enter a YYYY-MM-DD date and two 24-hour times.');
          if (
            date === firstShift.date &&
            start === firstShift.start_time &&
            end === firstShift.end_time
          )
            throw Error(
              'Choose a different service window for the second shift.'
            );
          report = await runJob(
            w.request,
            'recommendation',
            { ...firstShift, date, start_time: start, end_time: end },
            setStage
          );
        }
        if (report.kind !== 'recommendation')
          throw Error('Select a shift recommendation.');
        b = report;
        setSecond({ key, report: b });
      }
      setStage('Comparing evidence from both reports…');
      setResult(
        await w.request<Comparison>('/v1/shift-comparisons', 'POST', {
          first_report_id: first.id,
          second_report_id: b.id,
          ...(question.trim() ? { question: question.trim() } : {}),
        })
      );
    } catch (e) {
      setErr(errorText(e));
    } finally {
      pending.current = false;
      setStage('');
    }
  }
  if (result && second)
    return (
      <ComparisonResults
        result={result}
        first={first}
        second={second.report}
        change={() => setResult(null)}
      />
    );
  return (
    <View style={{ gap: 15 }}>
      <Panel title="Shift A · Current report" icon={CalendarDays}>
        <T style={{ fontFamily: 'DMBold' }}>{firstShift.area}</T>
        <T>
          {windowLabel(firstShift)} · {firstShift.cuisine}
        </T>
      </Panel>
      <Panel title="Shift B · Comparison report" icon={Columns2}>
        <Choices
          label="How would you like to choose the second shift?"
          value={mode}
          onChange={setMode}
          options={['New window', 'Saved report']}
        />
        {mode === 'New window' ? (
          <>
            <T style={{ color: theme.muted, fontSize: 13 }}>
              Use the same area, radius, menu and permit with a different
              service window.
            </T>
            <Field
              label="Second shift date (YYYY-MM-DD)"
              value={date}
              onChange={setDate}
            />
            <View
              style={{ ...row, flexWrap: 'wrap', alignItems: 'flex-start' }}
            >
              <Field
                label="Second start time (24-hour)"
                value={start}
                onChange={setStart}
              />
              <Field
                label="Second end time (24-hour)"
                value={end}
                onChange={setEnd}
              />
            </View>
            <T style={{ fontSize: 12, color: theme.muted }}>
              Service times use America/New_York.
            </T>
          </>
        ) : choices.length ? (
          choices.map((c) => {
            const shift = c.request as Shift;
            return (
              <Pressable
                key={c.id}
                accessibilityRole="radio"
                accessibilityState={{ checked: id === c.id }}
                onPress={() => setChoice(c.id)}
                style={{
                  ...card,
                  padding: 12,
                  backgroundColor: id === c.id ? theme.pale : theme.paper,
                }}
              >
                <T style={{ fontFamily: 'DMBold' }}>
                  {shift.area} · {shift.cuisine}
                </T>
                <T style={{ fontSize: 12 }}>{windowLabel(shift)}</T>
                <T style={{ fontSize: 11, color: theme.muted }}>
                  Report {c.created_at}
                </T>
              </Pressable>
            );
          })
        ) : (
          <Notice>
            No other saved shift reports yet. Choose New window to make the
            second report.
          </Notice>
        )}
        <Field
          label="What should the planner compare? (optional)"
          multiline
          value={question}
          onChange={setQuestion}
          placeholder="Which window has stronger traffic evidence and fewer restrictions?"
        />
        <Button
          icon={Columns2}
          variant="primary"
          disabled={!!stage || (mode === 'Saved report' && !id)}
          onPress={() => void compare()}
        >
          {stage || 'Compare these shifts'}
        </Button>
        {!!err && <Notice>{err}</Notice>}
      </Panel>
    </View>
  );
}

export default function CompareShifts() {
  const w = useWorkspace(),
    params = useLocalSearchParams<{ first?: string }>();
  const id = params.first || w.plan?.id;
  const validId = typeof id === 'string' && /^[a-f0-9]{32}$/.test(id);
  const first = useQuery({
    queryKey: ['comparison-first', w.session?.owner, id],
    enabled: !!w.session && validId,
    initialData: w.plan?.id === id ? w.plan : undefined,
    queryFn: () => w.request<Report>('/v1/reports/' + id),
    staleTime: 60000,
    retry: false,
  });
  return (
    <View style={{ gap: 16, maxWidth: 850 }}>
      <Button
        small
        variant="link"
        icon={ArrowLeft}
        onPress={() => router.replace('/')}
      >
        Shift planner
      </Button>
      <Title
        title="Compare shifts"
        description="Compare the evidence for two service windows."
      />
      {id && !validId ? (
        <Notice>This shift report link is invalid.</Notice>
      ) : first.data?.kind === 'recommendation' ? (
        <Editor key={first.data.id} first={first.data} />
      ) : first.isError ? (
        <Notice>{errorText(first.error)}</Notice>
      ) : (
        <T>
          {id
            ? 'Opening shift report…'
            : 'Open a shift report to start a comparison.'}
        </T>
      )}
    </View>
  );
}
