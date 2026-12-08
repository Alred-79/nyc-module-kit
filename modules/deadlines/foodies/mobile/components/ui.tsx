import React from 'react';
import {
  Pressable,
  Text,
  TextInput,
  View,
  type TextStyle,
  type ViewStyle,
  Platform,
  useWindowDimensions,
} from 'react-native';
import { ChevronRight, type LucideIcon } from 'lucide-react-native';
import type { Shift } from '../lib/types';

export const theme = {
  bg: '#f8f6f0',
  paper: '#fffdfa',
  ink: '#211f1c',
  secondary: '#565851',
  muted: '#686961',
  line: '#dad7cc',
  red: '#c53a2a',
  blush: '#fbefe9',
  lime: '#fce9e0',
  green: '#255b40',
  pale: '#e9eee2',
  amber: '#f5edd4',
  amberInk: '#765b17',
};
export const row: ViewStyle = {
  flexDirection: 'row',
  alignItems: 'center',
  gap: 10,
};
export const card: ViewStyle = {
  backgroundColor: theme.paper,
  borderWidth: 1,
  borderColor: theme.line,
  borderRadius: 14,
  overflow: 'hidden',
};
export const mono: TextStyle = {
  fontFamily: Platform.OS === 'ios' ? 'Menlo' : 'monospace',
  letterSpacing: 1,
};
export const heading = (size: number): TextStyle => ({
  fontFamily: 'Display',
  letterSpacing: -1.4,
  fontSize: size,
  color: theme.ink,
  lineHeight: size * 1.05,
});
export function T({
  children,
  style,
  numberOfLines,
  ...rest
}: {
  children?: React.ReactNode;
  style?: TextStyle | TextStyle[];
  numberOfLines?: number;
  accessibilityRole?: 'header' | 'alert' | 'link';
}) {
  return (
    <Text
      {...rest}
      numberOfLines={numberOfLines}
      style={[
        {
          fontFamily: 'DMSans',
          fontSize: 14,
          lineHeight: 21,
          color: theme.ink,
        },
        style,
      ]}
    >
      {children}
    </Text>
  );
}
export function Label({
  children,
  color,
}: {
  children: React.ReactNode;
  color?: string;
}) {
  return (
    <T
      style={{
        ...mono,
        fontSize: 10.5,
        lineHeight: 15,
        fontWeight: '600',
        color: color || theme.muted,
      }}
    >
      {children}
    </T>
  );
}
export function Button({
  children,
  onPress,
  icon: Icon,
  variant = 'plain',
  disabled,
  small,
  style,
}: {
  children: React.ReactNode;
  onPress: () => void;
  icon?: LucideIcon;
  variant?: 'primary' | 'plain' | 'dark' | 'link';
  disabled?: boolean;
  small?: boolean;
  style?: ViewStyle;
}) {
  const fg =
    variant === 'dark' || variant === 'primary' ? theme.paper : theme.ink;
  return (
    <Pressable
      accessibilityRole="button"
      disabled={disabled}
      onPress={onPress}
      style={({ pressed }) => [
        {
          ...row,
          alignSelf: 'flex-start',
          justifyContent: 'center',
          minHeight: small ? 37 : 44,
          paddingHorizontal: variant === 'link' ? 0 : small ? 12 : 16,
          borderWidth: variant === 'plain' || variant === 'primary' ? 1 : 0,
          borderColor: variant === 'primary' ? theme.red : theme.line,
          borderRadius: 9,
          backgroundColor:
            variant === 'primary'
              ? theme.red
              : variant === 'dark'
                ? theme.ink
                : variant === 'plain'
                  ? theme.paper
                  : 'transparent',
          opacity: disabled ? 0.5 : pressed ? 0.75 : 1,
          gap: 7,
        },
        style,
      ]}
    >
      {Icon && <Icon size={small ? 15 : 17} color={fg} strokeWidth={1.8} />}
      <T style={{ color: fg, fontFamily: 'DMBold', fontSize: small ? 12 : 14 }}>
        {children}
      </T>
    </Pressable>
  );
}
export function Pill({
  children,
  tone = 'neutral',
}: {
  children: React.ReactNode;
  tone?: 'neutral' | 'green' | 'amber' | 'dark';
}) {
  return (
    <View
      style={{
        alignSelf: 'flex-start',
        borderRadius: 5,
        paddingHorizontal: 8,
        paddingVertical: 3,
        backgroundColor:
          tone === 'amber'
            ? theme.amber
            : tone === 'green'
              ? theme.pale
              : tone === 'dark'
                ? theme.ink
                : '#efefe7',
      }}
    >
      <T
        style={{
          fontFamily: 'DMBold',
          fontSize: 11,
          lineHeight: 16,
          color:
            tone === 'dark'
              ? theme.paper
              : tone === 'amber'
                ? theme.amberInk
                : theme.green,
        }}
      >
        {children}
      </T>
    </View>
  );
}
export function Field({
  label,
  value,
  onChange,
  placeholder,
  multiline,
  secure,
  keyboardType,
  autoComplete,
  onSubmit,
  help,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  multiline?: boolean;
  secure?: boolean;
  keyboardType?: 'numeric' | 'default' | 'email-address';
  help?: string;
  autoComplete?: 'username' | 'current-password' | 'new-password';
  onSubmit?: () => void;
}) {
  return (
    <View style={{ gap: 5, flexGrow: 1, minWidth: 120 }}>
      <T style={{ fontSize: 13, fontFamily: 'DMBold' }}>{label}</T>
      <TextInput
        accessibilityLabel={label}
        value={value}
        onChangeText={onChange}
        placeholder={placeholder}
        placeholderTextColor="#798170"
        multiline={multiline}
        secureTextEntry={secure}
        keyboardType={keyboardType}
        autoComplete={autoComplete}
        autoCorrect={autoComplete ? false : undefined}
        returnKeyType={onSubmit ? 'go' : undefined}
        onSubmitEditing={onSubmit}
        autoCapitalize={
          secure || keyboardType === 'email-address' ? 'none' : 'sentences'
        }
        style={{
          borderColor: '#bfc7b5',
          borderWidth: 1,
          borderRadius: 8,
          backgroundColor: theme.paper,
          paddingHorizontal: 12,
          paddingVertical: 10,
          minHeight: multiline ? 76 : 44,
          color: theme.ink,
          fontFamily: 'DMSans',
          fontSize: 16,
          textAlignVertical: multiline ? 'top' : 'center',
        }}
      />
      {!!help && <T style={{ color: theme.muted, fontSize: 12 }}>{help}</T>}
    </View>
  );
}
export function Title({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  const { width } = useWindowDimensions();
  return (
    <View
      style={{
        ...row,
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        marginBottom: 3,
      }}
    >
      <View style={{ gap: 7, flexGrow: 1, flexShrink: 1, minWidth: 180 }}>
        <T accessibilityRole="header" style={heading(width >= 850 ? 57 : 43)}>
          {title}
        </T>
        {!!description && (
          <T style={{ fontSize: 15, color: theme.secondary }}>{description}</T>
        )}
      </View>
      {action}
    </View>
  );
}
export function Panel({
  title,
  icon: Icon,
  children,
  action,
}: {
  title: string;
  icon?: LucideIcon;
  children: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <View style={card}>
      <View
        style={{
          ...row,
          paddingHorizontal: 18,
          paddingVertical: 14,
          borderBottomWidth: 1,
          borderColor: theme.line,
          justifyContent: 'space-between',
        }}
      >
        <View style={{ ...row, flexShrink: 1 }}>
          {Icon && <Icon size={19} color={theme.green} />}
          <T style={{ fontFamily: 'DMBold', fontSize: 17 }}>{title}</T>
        </View>
        {action}
      </View>
      <View style={{ padding: 18, gap: 14 }}>{children}</View>
    </View>
  );
}
export function Notice({ children }: { children: React.ReactNode }) {
  return (
    <View
      style={{
        borderRadius: 8,
        backgroundColor: theme.amber,
        paddingHorizontal: 12,
        paddingVertical: 9,
      }}
    >
      <T
        accessibilityRole="alert"
        style={{ color: theme.amberInk, fontSize: 13 }}
      >
        {children}
      </T>
    </View>
  );
}
export function TapRow({
  title,
  sub,
  onPress,
}: {
  title: string;
  sub?: string;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      style={({ pressed }) => [
        {
          ...row,
          padding: 14,
          justifyContent: 'space-between',
          borderBottomWidth: 1,
          borderColor: theme.line,
          opacity: pressed ? 0.7 : 1,
        },
      ]}
    >
      <View style={{ flex: 1, gap: 3 }}>
        <T style={{ fontFamily: 'DMBold' }}>{title}</T>
        {!!sub && <T style={{ fontSize: 12, color: theme.muted }}>{sub}</T>}
      </View>
      <ChevronRight size={16} color={theme.green} />
    </Pressable>
  );
}
export function dateLabel(value: string, long = false) {
  if (!value) return 'Date unknown';
  const d = new Date(value.length === 10 ? value + 'T12:00:00-05:00' : value);
  return Number.isNaN(+d)
    ? value
    : d.toLocaleDateString('en-US', {
        weekday: long ? 'long' : undefined,
        month: long ? 'long' : 'short',
        day: 'numeric',
        year: long ? 'numeric' : undefined,
        timeZone: 'America/New_York',
      });
}
export function scanTime(value?: string | null) {
  if (!value) return 'Time unavailable';
  const time = new Date(value);
  if (Number.isNaN(+time)) return 'Time unavailable';
  return time.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZone: 'America/New_York',
    timeZoneName: 'short',
  });
}
export function windowLabel(shift: Shift) {
  return (
    dateLabel(shift.date, true) +
    ' · ' +
    shift.start_time +
    '–' +
    shift.end_time +
    ' ET'
  );
}
export function errorText(error: unknown) {
  return error instanceof Error
    ? error.message
    : 'Something went wrong. Try again.';
}
