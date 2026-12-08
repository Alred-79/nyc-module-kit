import React, { useState } from 'react';
import { View } from 'react-native';
import { router } from 'expo-router';
import { LogOut, Route, Save, Truck } from 'lucide-react-native';
import {
  Button,
  Panel,
  Title,
  Notice,
  T,
  errorText,
  row,
  theme,
} from '../../components/ui';
import { OperatorFields, initialProfile } from '../../components/OperatorForm';
import { useWorkspace } from '../../lib/workspace';
import { quickStartShift, type Profile } from '../../lib/types';

export default function TruckSetup() {
  const w = useWorkspace();
  const [draft, setDraft] = useState<Profile | null>(null);
  const [busy, setBusy] = useState(''),
    [message, setMessage] = useState(''),
    [err, setErr] = useState('');
  const data =
    draft ||
    initialProfile(w.dataMode === 'fixture', w.profile || w.plan?.request);
  async function save(andPlan: boolean) {
    setBusy(andPlan ? 'plan' : 'save');
    setErr('');
    setMessage('');
    w.setError('');
    w.setNote('');
    let persisted = false;
    try {
      if (!data.cuisine.trim())
        throw Error('Enter the cuisine you sell before saving your truck.');
      const saved = await w.saveProfile(data);
      persisted = true;
      setDraft(null);
      if (andPlan) {
        const shift = w.plan?.request || quickStartShift(w.dataMode === 'live');
        await w.job('recommendation', { ...shift, ...saved });
        router.replace('/');
      } else
        setMessage(
          'Truck profile saved. Your next shift will use these details.'
        );
    } catch (e) {
      setErr(
        (persisted
          ? 'Your truck was saved. The shift could not be updated. '
          : '') + errorText(e)
      );
    } finally {
      setBusy('');
    }
  }
  const disabled = !w.session || !!busy || !!w.stage || w.profileLoading;
  return (
    <View style={{ gap: 20, maxWidth: 760 }}>
      <Title
        title="Truck setup"
        description="Save your menu, service hours and permit details for future shifts."
      />
      <Panel icon={Truck} title="Operator profile">
        <OperatorFields
          data={data}
          onChange={(value) => {
            setDraft(value);
            setMessage('');
            setErr('');
          }}
        />
        {!!err && <Notice>{err}</Notice>}
        {!!message && (
          <T style={{ color: theme.green, fontFamily: 'DMBold' }}>{message}</T>
        )}
        <View style={{ ...row, flexWrap: 'wrap' }}>
          <Button
            variant="primary"
            icon={Route}
            disabled={disabled}
            onPress={() => void save(true)}
          >
            {busy === 'plan' ? w.stage || 'Saving…' : 'Save and plan shift'}
          </Button>
          <Button
            icon={Save}
            disabled={disabled}
            onPress={() => void save(false)}
          >
            {busy === 'save' ? 'Saving…' : 'Save truck profile'}
          </Button>
        </View>
      </Panel>
      {w.session &&
        ((w.session.mode === 'live' && !w.localLive) ||
          w.error.includes('session expired')) && (
          <Button icon={LogOut} onPress={() => void w.signOut()}>
            {w.session.mode === 'live' && !w.localLive
              ? 'Sign out'
              : 'Reconnect local workspace'}
          </Button>
        )}
    </View>
  );
}
