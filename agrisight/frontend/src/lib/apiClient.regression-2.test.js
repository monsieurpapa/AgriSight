import { describe, it, expect } from 'vitest';
import { formatFieldErrors } from './apiClient';

// Regression: DRF validation errors ({ field: ["msg"] }) surfaced as
// "Server error: 400 Bad Request", so forms (sign-up, API keys, users,
// organizations, reports) couldn't say what was wrong.
// Report: docs/qa/qa-report-2026-10-26.md (P1 #11)
describe('formatFieldErrors', () => {
  it('formats field and non-field errors', () => {
    expect(formatFieldErrors({ email: ['A user is already registered with this e-mail address.'] }))
      .toBe('Email: A user is already registered with this e-mail address.');
    expect(formatFieldErrors({ non_field_errors: ['E-mail is not verified.'] })).toBe('E-mail is not verified.');
    expect(formatFieldErrors({ key_name: ['This field may not be blank.'], organization: 'Required.' }))
      .toBe('Key name: This field may not be blank. Organization: Required.');
  });
  it('ignores non-field payloads', () => {
    expect(formatFieldErrors(null)).toBeNull();
    expect(formatFieldErrors(['x'])).toBeNull();
    expect(formatFieldErrors({ count: 3 })).toBeNull();
  });
});
