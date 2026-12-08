import React, { useState } from 'react';
import { View } from 'react-native';
import { router } from 'expo-router';
import { Bookmark, RefreshCw } from 'lucide-react-native';
import {
  Button,
  Notice,
  Panel,
  T,
  TapRow,
  Title,
  dateLabel,
  errorText,
  windowLabel,
} from '../../components/ui';
import { useWorkspace } from '../../lib/workspace';
import { HttpError } from '../../lib/client';
import type { Report, Summary, Shift, Finding } from '../../lib/types';
export default function Saved() {
  const w = useWorkspace(),
    [err, setErr] = useState(''),
    [busy, setBusy] = useState(false);
  const server = w.list.data?.reports || [],
    records = [
      ...server,
      ...w.saved.filter((r) => !server.some((s) => s.id === r.id)),
    ];
  async function open(summary: Summary) {
    if (busy) return;
    setBusy(true);
    setErr('');
    let report: Report | undefined,
      offline = false;
    try {
      try {
        report = await w.request<Report>('/v1/reports/' + summary.id);
      } catch (error) {
        if (error instanceof HttpError && error.status < 500) throw error;
        report = w.saved.find((r) => r.id === summary.id);
        if (!report) throw error;
        offline = true;
      }
      await w.open(report, offline);
      router.push(report.kind === 'recommendation' ? '/' : '/compliance');
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <View style={{ gap: 16, maxWidth: 850 }}>
      <Title
        title="Saved reports"
        description="Reopen shift comparisons and inspection checklists with their original evidence."
        action={
          <Button small icon={RefreshCw} onPress={() => void w.list.refetch()}>
            Refresh library
          </Button>
        }
      />
      {w.list.isError && <Notice>Showing reports saved on this device.</Notice>}
      <Panel icon={Bookmark} title="Your library">
        {records.length ? (
          records.map((r) => (
            <TapRow
              key={r.id}
              title={
                r.kind === 'recommendation'
                  ? (r.request as Shift).area + ' shift comparison'
                  : 'Inspection checklist · ' +
                    ((r.request as Finding).code || 'Finding')
              }
              sub={
                r.kind === 'recommendation'
                  ? windowLabel(r.request as Shift) + ' · ' + (r.request as Shift).cuisine
                  : dateLabel(r.created_at, true) + ' · Corrective actions'
              }
              onPress={() => void open(r)}
            />
          ))
        ) : (
          <>
            <T>Saved reports will appear here.</T>
            <Button small onPress={() => router.replace('/')}>
              Open shift planner
            </Button>
          </>
        )}
      </Panel>
      {busy && <T>Opening report…</T>}
      {!!err && <Notice>{err}</Notice>}
    </View>
  );
}
