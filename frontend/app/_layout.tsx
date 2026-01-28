import { Stack } from 'expo-router';
import { AuthProvider } from '../lib/auth';
import React from 'react';

export default function RootLayout() {
  return (
    <AuthProvider>
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="index" />
        <Stack.Screen name="auth" />
        <Stack.Screen name="customer" />
        <Stack.Screen name="courier" />
        <Stack.Screen name="merchant" />
        <Stack.Screen name="admin" />
      </Stack>
    </AuthProvider>
  );
}
