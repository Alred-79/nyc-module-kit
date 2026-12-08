import React, { useEffect, useRef, useState } from 'react';
import {
  Pressable,
  ScrollView,
  View,
  useWindowDimensions,
  ActivityIndicator,
} from 'react-native';
import { Navigator, Slot, router, usePathname } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useFonts } from 'expo-font';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import {
  Bookmark,
  ClipboardCheck,
  Utensils,
  Map,
  Truck,
  RotateCw,
} from 'lucide-react-native';
import { WorkspaceProvider, useWorkspace } from '../../lib/workspace';
import AreaMap from '../../components/AreaMap';
import { catalog } from '../../lib/types';
import { clientId, signIn } from '../../lib/client';
import {
  Button,
  Field,
  card,
  Notice,
  T,
  heading,
  theme,
  row,
  errorText,
} from '../../components/ui';
const paths = [
  { path: '/', label: 'Shift planner', short: 'Planner', icon: Map },
  {
    path: '/compliance',
    label: 'Inspection helper',
    short: 'Inspection',
    icon: ClipboardCheck,
  },
  { path: '/saved', label: 'Saved reports', short: 'Saved', icon: Bookmark },
  { path: '/truck', label: 'Truck setup', short: 'Truck', icon: Truck },
] as const;
const queries = new QueryClient({
  defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
});
function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <View style={{ ...row, gap: 9 }}>
      <View
        style={{
          width: compact ? 31 : 38,
          height: compact ? 31 : 38,
          borderRadius: 10,
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: theme.red,
        }}
      >
        <Utensils size={compact ? 20 : 25} color="white" strokeWidth={2.4} />
      </View>
      <T
        style={{
          fontFamily: 'Display',
          fontSize: compact ? 29 : 37,
          lineHeight: compact ? 34 : 43,
          letterSpacing: -2.1,
          color: theme.ink,
        }}
      >
        Foodies
      </T>
    </View>
  );
}
function Login() {
  const w = useWorkspace();
  const [user, setUser] = useState(''),
    [pass, setPass] = useState(''),
    [challenge, setChallenge] = useState(''),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState('');
  async function submit() {
    setBusy(true);
    setErr('');
    try {
      const result = await signIn(user.trim(), pass, challenge);
      setPass('');
      if ('challenge' in result) {
        setChallenge(result.challenge);
        setUser(result.username);
      } else await w.accept(result);
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  const { width } = useWindowDimensions();
  const [pin, setPin] = useState(catalog[0].id);
  return (
    <View
      style={{
        ...card,
        flexDirection: width >= 840 ? 'row' : 'column',
        marginTop: width >= 840 ? 32 : 8,
        alignSelf: 'center',
        maxWidth: 1100,
        width: '100%',
      }}
    >
      <View
        style={{
          flex: 1,
          padding: width >= 840 ? 40 : 22,
          gap: 18,
          justifyContent: 'center',
        }}
      >
        <T accessibilityRole="header" style={heading(width >= 840 ? 49 : 35)}>
          Operator sign-in
        </T>
        <T style={{ fontSize: 16, color: theme.secondary }}>
          Sign in to plan your next service and reopen your saved shifts.
        </T>
        <Field
          label="Email or username"
          keyboardType="email-address"
          autoComplete="username"
          value={user}
          onChange={setUser}
        />
        <Field
          label={challenge ? 'Choose a new password' : 'Password'}
          value={pass}
          onChange={setPass}
          secure
          autoComplete={challenge ? 'new-password' : 'current-password'}
          onSubmit={() => {
            if (!busy && user && pass) void submit();
          }}
        />
        {!!err && <Notice>{err}</Notice>}
        <Button
          variant="primary"
          disabled={busy || !user || !pass}
          onPress={() => void submit()}
        >
          {busy ? 'Signing in…' : 'Sign in'}
        </Button>
      </View>
      <View
        style={{
          flex: width >= 840 ? 1.1 : undefined,
          minHeight: width >= 840 ? 420 : 220,
          backgroundColor: theme.pale,
        }}
      >
        <AreaMap points={catalog} selectedId={pin} onSelect={setPin} />
      </View>
    </View>
  );
}
function Shell() {
  const w = useWorkspace(),
    path = usePathname(),
    { width } = useWindowDimensions(),
    wide = width >= 1040;
  const page = paths.find((p) => p.path === path) || paths[0];
  const demo = w.dataMode === 'fixture';
  const needsLogin = Boolean(clientId && !w.session);
  const needsClient =
    w.health.data?.mode === 'live' && !w.localLive && !clientId;
  const canNavigate = !needsLogin && !needsClient;
  const scroll = useRef<React.ComponentRef<typeof ScrollView>>(null);
  useEffect(() => {
    scroll.current?.scrollTo({ y: 0, animated: false });
  }, [path]);
  function nav(compact: boolean) {
    return paths.map(({ path: to, label, short, icon: Icon }) => {
      const active = page.path === to;
      return (
        <Pressable
          key={to}
          accessibilityRole="button"
          accessibilityLabel={label}
          accessibilityState={{ selected: active }}
          onPress={() => router.navigate(to)}
          style={({ pressed }) => [
            {
              ...row,
              flexDirection: compact ? 'column' : 'row',
              alignItems: 'center',
              justifyContent: 'center',
              flex: compact ? 1 : undefined,
              gap: compact ? 1 : 6,
              paddingHorizontal: compact ? 3 : 12,
              paddingVertical: compact ? 6 : 16,
              minHeight: compact ? 47 : 56,
              borderBottomWidth: compact ? 0 : 3,
              borderColor: active ? theme.red : 'transparent',
              opacity: pressed ? 0.7 : 1,
            },
          ]}
        >
          {compact && (
            <Icon size={18} color={active ? theme.red : theme.secondary} />
          )}
          <T
            style={{
              fontSize: compact ? 11 : 14,
              fontFamily: active ? 'DMBold' : 'DMSans',
              color: active ? theme.ink : theme.secondary,
            }}
          >
            {compact ? short : label}
          </T>
        </Pressable>
      );
    });
  }
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: theme.bg }}>
      <StatusBar style="dark" />
      <View
        style={{
          ...row,
          justifyContent: 'space-between',
          backgroundColor: theme.paper,
          borderBottomWidth: 1,
          borderColor: '#c7c5bc',
          paddingHorizontal: wide ? 36 : 18,
          minHeight: wide ? 71 : 55,
        }}
      >
        <Brand compact={!wide} />
        {wide && canNavigate && (
          <View style={{ ...row, gap: 9 }}>{nav(false)}</View>
        )}
        <View
          style={{
            ...row,
            gap: 7,
            borderWidth: 1,
            borderColor: theme.line,
            borderRadius: 20,
            paddingHorizontal: 10,
            paddingVertical: 4,
          }}
        >
          <View
            style={{
              width: 7,
              height: 7,
              borderRadius: 4,
              backgroundColor: demo ? '#a76c20' : theme.green,
            }}
          />
          <T style={{ fontSize: 11, fontFamily: 'DMBold' }}>
            {demo
              ? 'Fixture demo'
              : w.localLive
                ? 'Live public data'
                : 'Live workspace'}
          </T>
        </View>
      </View>
      <ScrollView
        ref={scroll}
        keyboardShouldPersistTaps="handled"
        contentContainerStyle={{
          width: '100%',
          maxWidth: 1620,
          alignSelf: 'center',
          paddingHorizontal: width >= 1240 ? 36 : width >= 760 ? 24 : 16,
          paddingTop: wide ? 24 : 15,
          paddingBottom: 36,
          gap: 14,
        }}
      >
        {w.health.isError && !w.cached && (
          <Notice>
            API unavailable. Saved reports can be reopened from this device.
          </Notice>
        )}
        {w.health.isError && (
          <Button small icon={RotateCw} onPress={() => void w.health.refetch()}>
            Reconnect
          </Button>
        )}
        {!!w.error && <Notice>{w.error}</Notice>}
        {!!w.note && (
          <T style={{ color: theme.green, fontSize: 13, fontFamily: 'DMBold' }}>
            {w.note}
          </T>
        )}
        {canNavigate && <Slot key={w.session?.owner || 'preview'} />}
        {needsLogin && w.booted && <Login />}
        {needsClient && (
          <Notice>
            Set the public Cognito client ID to sign in to this workspace.
          </Notice>
        )}
      </ScrollView>
      {!wide && canNavigate && (
        <View
          style={{
            flexDirection: 'row',
            borderTopWidth: 1,
            borderColor: theme.line,
            backgroundColor: theme.paper,
          }}
        >
          {nav(true)}
        </View>
      )}
    </SafeAreaView>
  );
}
export default function Layout() {
  const [fonts, error] = useFonts({
    Display: require('@expo-google-fonts/bricolage-grotesque/800ExtraBold/BricolageGrotesque_800ExtraBold.ttf'),
    DMSans: require('@expo-google-fonts/dm-sans/400Regular/DMSans_400Regular.ttf'),
    DMBold: require('@expo-google-fonts/dm-sans/700Bold/DMSans_700Bold.ttf'),
  });
  if (!fonts && !error)
    return (
      <View
        style={{
          flex: 1,
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: theme.bg,
        }}
      >
        <ActivityIndicator color={theme.green} />
      </View>
    );
  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queries}>
        <WorkspaceProvider>
          <Navigator>
            <Shell />
          </Navigator>
        </WorkspaceProvider>
      </QueryClientProvider>
    </SafeAreaProvider>
  );
}
