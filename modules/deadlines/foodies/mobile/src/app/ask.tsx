import React, { useState } from 'react';
import { View } from 'react-native';
import { router, useLocalSearchParams } from 'expo-router';
import { ArrowLeft, ArrowUpRight, MessageCircle } from 'lucide-react-native';
import {
  Button,
  Field,
  Notice,
  Panel,
  T,
  Title,
  errorText,
} from '../../components/ui';
import { SourceLine } from '../../components/PlannerReading';
import type { PlannerSource } from '../../lib/types';
import { EvidenceList } from '../../components/EvidenceList';
import { useWorkspace } from '../../lib/workspace';
export default function Ask() {
  const params = useLocalSearchParams<{ question?: string }>();
  const w = useWorkspace(),
    r = w.plan,
    [question, setQuestion] = useState(
      typeof params.question === 'string' ? params.question.slice(0, 500) : ''
    ),
    [reading, setReading] = useState<{
      answer: string;
      planner?: PlannerSource;
    } | null>(null),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState('');
  async function ask() {
    if (!r) return;
    setBusy(true);
    setErr('');
    setReading(null);
    try {
      const result = await w.request<{
        answer: string;
        planner?: PlannerSource;
      }>('/v1/reports/' + r.id + '/ask', 'POST', { question: question.trim() });
      setReading(result);
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <View style={{ gap: 16, maxWidth: 800 }}>
      <Button
        small
        variant="link"
        icon={ArrowLeft}
        onPress={() => router.replace('/')}
      >
        Shift planner
      </Button>
      <Title
        title="Ask the planner"
        description={
          r
            ? 'Explore your ' +
              r.shift.area +
              ' report with a follow-up question.'
            : 'Create a shift comparison to ask about its evidence.'
        }
      />
      {r && (
        <Panel icon={MessageCircle} title="Question about this shift">
          <Field
            label="What would you like to compare?"
            value={question}
            onChange={setQuestion}
            multiline
            placeholder="Compare the traffic evidence for the top two stops."
          />
          <Button
            small
            variant="link"
            onPress={() =>
              setQuestion('Which areas still need a permit or signage check?')
            }
          >
            Which stops need an on-site check?
          </Button>
          <Button
            icon={ArrowUpRight}
            variant="primary"
            disabled={busy || !question.trim()}
            onPress={() => void ask()}
          >
            {busy ? 'Reviewing report evidence…' : 'Ask planner'}
          </Button>
          {!!err && <Notice>{err}</Notice>}
        </Panel>
      )}
      {reading && (
        <>
          <Panel title="Planner response">
            <T>{reading.answer}</T>
            <SourceLine source={reading.planner} />
          </Panel>
          <EvidenceList items={r?.evidence || []} />
        </>
      )}
    </View>
  );
}
