import { expoClient } from "@better-auth/expo/client";
import { emailOTPClient } from "better-auth/client/plugins";
import { createAuthClient } from "better-auth/react";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

export const apiBaseUrl =
  process.env.EXPO_PUBLIC_API_URL?.replace(/\/$/, "") ||
  (Platform.OS === "web" &&
  typeof window !== "undefined" &&
  process.env.EXPO_PUBLIC_BOROUGH_BUDDY_SAME_ORIGIN === "true"
    ? window.location.origin
    : "http://localhost:4000");

export const authClient = createAuthClient({
  baseURL: apiBaseUrl,
  fetchOptions: {
    credentials: "include",
  },
  plugins: [
    expoClient({
      storage: SecureStore,
      scheme: "boroughbuddy",
    }),
    emailOTPClient(),
  ],
});
