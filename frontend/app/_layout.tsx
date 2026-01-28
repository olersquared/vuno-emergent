import { Stack } from 'expo-router';
import { AuthProvider } from '../lib/auth';
import React from 'react';

export default function RootLayout() {
  return (
    <AuthProvider>
      <Stack screenOptions={{ headerShown: false }}>
        <Stack.Screen name="index" />
        <Stack.Screen name="auth/welcome" />
        <Stack.Screen name="auth/role-selection" />
        <Stack.Screen name="auth/login" />
        <Stack.Screen name="auth/register" />
        <Stack.Screen name="customer/index" />
        <Stack.Screen name="courier/index" />
        <Stack.Screen name="merchant/index" />
        <Stack.Screen name="admin/index" />
      </Stack>
    </AuthProvider>
  );
}
