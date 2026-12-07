import { Redirect } from 'expo-router';

import { useAuth } from '@/auth/AuthContext';
import { LoadingState, Screen } from '@/components';

export default function AuthCallbackScreen() {
  const { status } = useAuth();
  if (status === 'signedIn') return <Redirect href="/(tabs)" />;
  return (
    <Screen>
      <LoadingState message="Finishing sign-in…" />
    </Screen>
  );
}
