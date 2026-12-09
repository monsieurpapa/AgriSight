import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, act } from '@testing-library/react';
import { AuthProvider, useAuth } from './AuthContext';
import { authAPI } from '../lib/authAPI';

// Regression: register() set the global isLoading flag, so PublicRoute
// replaced /register with a full-page spinner mid-request. That unmounted the
// form and discarded its "Registration successful" state; users saw the empty
// form again. Report: docs/qa/qa-report-2026-10-26.md (P1 #12)

vi.mock('../lib/authAPI', () => ({
  authAPI: { getConfig: vi.fn(), getCurrentUser: vi.fn(), register: vi.fn() },
}));

let api;
const Probe = () => {
  api = useAuth();
  return <span>{`loading=${api.isLoading} submitting=${api.isSubmitting}`}</span>;
};

describe('AuthContext register', () => {
  beforeEach(() => {
    authAPI.getConfig.mockResolvedValue({ data: { rbac: {} } });
    authAPI.getCurrentUser.mockRejectedValue({ status: 403 });
  });

  it('does not flip the route-guard loading flag while registering', async () => {
    let resolveRegister;
    authAPI.register.mockReturnValue(new Promise((r) => { resolveRegister = r; }));
    render(<AuthProvider><Probe /></AuthProvider>);
    expect(await screen.findByText('loading=false submitting=false')).toBeTruthy();

    let pending;
    act(() => { pending = api.register({ email: 'a@b.org' }); });
    expect(await screen.findByText('loading=false submitting=true')).toBeTruthy();

    await act(async () => { resolveRegister({ data: { detail: 'Verification e-mail sent.' } }); await pending; });
    expect(screen.getByText('loading=false submitting=false')).toBeTruthy();
  });
});
