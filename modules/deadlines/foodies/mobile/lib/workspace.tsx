import React, {
  createContext,
  useContext,
  useEffect,
  useState,
  useRef,
  useCallback,
} from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  api,
  cacheReport,
  clientId,
  demoSession,
  loadSession,
  renew,
  runJob,
  savedLocal,
  writeSession,
  type Session,
  HttpError,
} from './client';
import {
  quickStartShift,
  type Checklist,
  type Finding,
  type Plan,
  type Profile,
  type Report,
  type Shift,
  type Summary,
} from './types';
import { errorText } from '../components/ui';

function useWorkspaceState() {
  const query = useQueryClient();
  const [session, setSession] = useState<Session | null>(null),
    [booted, setBooted] = useState(false);
  const [stage, setStage] = useState(''),
    [error, setError] = useState(''),
    [note, setNote] = useState('');
  const [plan, setPlan] = useState<Plan | null>(null),
    [checklist, setChecklist] = useState<Checklist | null>(null);
  const [cached, setCached] = useState(false);
  const [saved, setSaved] = useState<Report[]>([]),
    [selected, setSelected] = useState('');
  const started = useRef<string>(''),
    initialPlan = useRef<string>(''),
    busy = useRef(false),
    activeOwner = useRef('');
  activeOwner.current = session?.owner || '';
  const sessionRef = useRef(session),
    refreshing = useRef<Promise<Session> | null>(null);
  sessionRef.current = session;
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () =>
      api<{
        mode: 'live' | 'fixture';
        status: string;
        auth?: 'local' | 'cognito';
      }>('/health', null),
    retry: false,
    staleTime: 30000,
  });
  const accept = useCallback(async (s: Session | null) => {
    if (sessionRef.current?.owner !== s?.owner) {
      setSaved([]);
      setPlan(null);
      setChecklist(null);
      setSelected('');
      setCached(false);
      setNote('');
    }
    await writeSession(s, sessionRef.current?.mode);
    setSession(s);
    setError('');
  }, []);
  useEffect(() => {
    loadSession()
      .then((s) => {
        setSession(s);
        setBooted(true);
      })
      .catch((e) => {
        setError(errorText(e));
        setBooted(true);
      });
  }, []);
  useEffect(() => {
    const mode = health.data?.mode;
    const local = mode === 'fixture' || health.data?.auth === 'local';
    if (
      !booted ||
      clientId ||
      !local ||
      !mode ||
      (session?.mode === mode &&
        (mode === 'fixture' || session.auth === 'local'))
    )
      return;
    let cancelled = false;
    async function connect() {
      const previous = await loadSession(mode);
      const next = previous?.mode === mode ? previous : await demoSession(mode);
      if (!cancelled) await accept(next);
    }
    void connect().catch((e) => {
      if (!cancelled) setError(errorText(e));
    });
    return () => {
      cancelled = true;
    };
  }, [booted, health.data, session, accept]);
  const dataMode =
    health.data?.mode ||
    plan?.mode ||
    session?.mode ||
    (clientId ? 'live' : 'fixture');
  const localLive =
    dataMode === 'live' &&
    (health.data
      ? health.data.auth === 'local'
      : session?.mode === 'live' && session.auth === 'local');
  const request = useCallback(
    async <T,>(
      path: string,
      method = 'GET',
      body?: unknown,
      extra?: Record<string, string>
    ): Promise<T> => {
      const active = sessionRef.current;
      if (!active) throw Error('Connect to the API to continue.');
      try {
        return await api<T>(path, active, method, body, extra);
      } catch (e) {
        if (!(e instanceof HttpError) || e.status !== 401) throw e;
        if (active.mode === 'live' && active.refresh) {
          const pending = refreshing.current || renew(active);
          refreshing.current = pending;
          try {
            const next = await pending;
            if (sessionRef.current?.owner !== active.owner)
              throw Error('Your session changed.');
            sessionRef.current = next;
            await accept(next);
            return await api<T>(path, next, method, body, extra);
          } finally {
            if (refreshing.current === pending) refreshing.current = null;
          }
        }
        throw new HttpError(
          401,
          active.mode === 'fixture' || active.auth === 'local'
            ? 'Local session expired. Open Truck setup to reconnect.'
            : 'Your session expired. Sign out from Truck setup and sign in again.'
        );
      }
    },
    [accept]
  );
  const job = useCallback(
    async (kind: 'recommendation' | 'compliance', body: Shift | Finding) => {
      if (!session) throw Error('Connect to your workspace first.');
      if (busy.current) throw Error('A request is already running.');
      const owner = session.owner;
      busy.current = true;
      setError('');
      setNote('');
      try {
        const report = await runJob(request, kind, body, setStage);
        if (activeOwner.current !== owner) throw Error('Your session changed.');
        setCached(false);
        if (report.kind === 'recommendation') {
          setPlan(report);
          setSelected(report.candidates[0]?.id || '');
        } else setChecklist(report);
        return report;
      } finally {
        busy.current = false;
        setStage('');
      }
    },
    [session, request]
  );
  useEffect(() => {
    if (!session || started.current === session.owner) return;
    started.current = session.owner;
    const owner = session.owner;
    void savedLocal(session)
      .then((records) => {
        if (activeOwner.current === owner) setSaved(records);
      })
      .catch((e) => setError(errorText(e)));
  }, [session]);
  const profileQuery = useQuery({
    queryKey: ['profile', session?.owner],
    enabled: !!session,
    queryFn: () => request<Partial<Profile>>('/v1/profile'),
    retry: false,
    staleTime: 30_000,
  });
  const profile = profileQuery.data?.cuisine
    ? (profileQuery.data as Profile)
    : null;
  async function saveProfile(value: Profile) {
    if (!session) throw Error('Connect to your workspace before saving.');
    const key = ['profile', session.owner];
    await query.cancelQueries({ queryKey: key });
    const saved = await request<Profile>('/v1/profile', 'PUT', value);
    query.setQueryData(key, saved);
    return saved;
  }
  useEffect(() => {
    if (
      !session ||
      initialPlan.current === session.owner ||
      !profileQuery.isFetched ||
      session.mode !== 'fixture' ||
      health.data?.mode !== 'fixture'
    )
      return;
    initialPlan.current = session.owner;
    void job('recommendation', quickStartShift(false, profile)).catch((e) =>
      setError(errorText(e))
    );
  }, [session, health.data, job, profile, profileQuery.isFetched]);
  const open = async (report: Report, fromCache = false) => {
    setCached(fromCache);
    setError('');
    setNote('');
    if (report.kind === 'recommendation') {
      setPlan(report);
      setSelected(report.candidates[0]?.id || '');
    } else setChecklist(report);
  };
  const save = async (report: Report) => {
    if (!session) throw Error('Connect to your workspace first.');
    await request('/v1/reports/' + report.id + '/save', 'POST', {});
    await cacheReport(session, report);
    setSaved(await savedLocal(session));
    setNote('Saved for offline access.');
    await query.invalidateQueries({ queryKey: ['library', session.owner] });
  };
  const toggle = async (report: Checklist, id: string, completed: boolean) => {
    const updated = await request<Checklist>(
      '/v1/checklists/' + report.id + '/items/' + id,
      'PATCH',
      { completed }
    );
    setChecklist(updated);
    setCached(false);
    if (session && saved.some((r) => r.id === updated.id)) {
      await cacheReport(session, updated);
      setSaved(await savedLocal(session));
    }
  };
  const list = useQuery({
    queryKey: ['library', session?.owner],
    enabled: !!session,
    queryFn: () => request<{ reports: Summary[] }>('/v1/reports'),
    retry: false,
  });
  const recent = list.data?.reports.find((r) => r.kind === 'recommendation');
  useEffect(() => {
    if (
      !session ||
      session.mode !== 'live' ||
      plan ||
      !recent ||
      initialPlan.current === session.owner
    )
      return;
    let active = true;
    const owner = session.owner;
    void query
      .fetchQuery({
        queryKey: ['last-plan', owner, recent.id],
        queryFn: () => request<Report>('/v1/reports/' + recent.id),
        staleTime: 30000,
      })
      .then((report) => {
        if (
          active &&
          activeOwner.current === owner &&
          report.kind === 'recommendation'
        ) {
          initialPlan.current = owner;
          setPlan(report);
          setSelected(report.candidates[0]?.id || '');
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [plan, recent, request, query, session]);
  useEffect(() => {
    if (
      !localLive ||
      !session ||
      session.mode !== 'live' ||
      session.auth !== 'local' ||
      !list.isSuccess ||
      !profileQuery.isFetched ||
      recent ||
      plan ||
      initialPlan.current === session.owner
    )
      return;
    initialPlan.current = session.owner;
    void job('recommendation', quickStartShift(true, profile)).catch((e) =>
      setError(errorText(e))
    );
  }, [
    localLive,
    session,
    list.isSuccess,
    recent,
    plan,
    job,
    profile,
    profileQuery.isFetched,
  ]);
  const signOut = async () => {
    started.current = '';
    initialPlan.current = '';
    setPlan(null);
    setChecklist(null);
    setSaved([]);
    setSelected('');
    setCached(false);
    setNote('');
    setStage('');
    await accept(null);
    query.removeQueries({ queryKey: ['library'] });
  };
  return {
    session,
    dataMode,
    localLive,
    stage,
    error,
    setError,
    note,
    setNote,
    profile,
    saveProfile,
    profileLoading: profileQuery.isFetching && !profileQuery.data,
    plan,
    checklist,
    setChecklist,
    selected,
    setSelected,
    saved,
    cached,
    setCached,
    open,
    save,
    toggle,
    job,
    request,
    health,
    list,
    accept,
    signOut,
    booted,
  };
}
const Context = createContext<ReturnType<typeof useWorkspaceState> | null>(
  null
);
export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  return (
    <Context.Provider value={useWorkspaceState()}>{children}</Context.Provider>
  );
}
export function useWorkspace() {
  const state = useContext(Context);
  if (!state) throw Error('Workspace unavailable.');
  return state;
}
